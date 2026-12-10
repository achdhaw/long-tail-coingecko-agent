"""Deterministic, source-grounded token due-diligence memo agent.

The agent deliberately does not trade, sign transactions, connect a wallet, or
move funds. It reads CoinGecko market/metadata, GeckoTerminal Solana DEX data,
and Solana JSON-RPC account state, then applies transparent review rules.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

USER_AGENT = "long-tail-coingecko-agent/0.1.0 (+https://www.coingecko.com/en/api)"
COINGECKO_KEYLESS_BASE = "https://api.coingecko.com/api/v3"
COINGECKO_PRO_BASE = "https://pro-api.coingecko.com/api/v3"
GECKOTERMINAL_BASE = "https://api.geckoterminal.com/api/v2"
DEFAULT_SOLANA_RPC = "https://api.mainnet-beta.solana.com"


class DataSourceError(RuntimeError):
    """Raised when a required upstream data source cannot be read."""


@dataclass
class SourceRef:
    name: str
    url: str
    retrieved_at: str
    note: str = ""


@dataclass
class Finding:
    severity: str  # info | watch | caution
    title: str
    detail: str
    source: str


@dataclass
class Memo:
    generated_at: str
    coin_id: str
    name: str
    symbol: str
    verdict: str
    caution_score: int
    market: dict[str, Any]
    categories: list[str]
    solana_mint: str | None
    solana: dict[str, Any] | None
    geckoterminal: dict[str, Any] | None
    findings: list[Finding] = field(default_factory=list)
    sources: list[SourceRef] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    input_query: str = ""
    resolved_via: str = "CoinGecko coin ID"
    data_completeness_percent: int = 0
    evidence_ledger: list[dict[str, Any]] = field(default_factory=list)
    reviewer_queue: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def redact_url(url: str) -> str:
    """Return a display-safe URL without credentials, query, or token-like path."""
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError:
        return "[redacted-url]"
    if not parsed.scheme or not parsed.netloc:
        return "[redacted-url]"
    host = parsed.hostname or "host"
    if parsed.port:
        host = f"{host}:{parsed.port}"
    path = parsed.path or ""
    # Public API paths are useful evidence; RPC provider paths often embed keys.
    sensitive_path = bool(re.search(r"(api[-_]?key|token|secret|auth)", path, re.I)) or bool(
        re.search(r"/[A-Za-z0-9_-]{24,}(?:/|$)", path)
    )
    safe_path = "/[redacted]" if sensitive_path else path
    query = "?[redacted]" if parsed.query else ""
    return urllib.parse.urlunsplit((parsed.scheme, host, safe_path, query[1:] if query else "", ""))


def load_dotenv(path: str | Path | None = None) -> None:
    """Load simple KEY=VALUE pairs from .env without overriding the shell."""
    env_path = Path(path or os.getenv("LONGTAIL_ENV_FILE", ".env"))
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            os.environ.setdefault(key, value)


def _cache_paths(url: str, body: dict[str, Any] | None) -> tuple[Path, int]:
    ttl = int(os.getenv("LONGTAIL_CACHE_TTL_SECONDS", "300") or "0")
    cache_dir = Path(os.getenv("LONGTAIL_CACHE_DIR", "~/.cache/long-tail-coingecko-agent")).expanduser()
    digest = hashlib.sha256(json.dumps({"url": url, "body": body}, sort_keys=True).encode()).hexdigest()
    return cache_dir / f"{digest}.json", ttl


def _request_json_meta(
    url: str, *, headers: dict[str, str] | None = None, body: dict[str, Any] | None = None
) -> tuple[Any, str, bool]:
    """GET/POST JSON with bounded retry/backoff and a short local cache.

    Cache keys exclude headers, so API keys are neither stored nor needed to
    read a cached public response. Cached retrieval time is preserved.
    """
    cache_path, ttl = _cache_paths(url, body)
    if ttl > 0:
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if time.time() - float(cached["cached_at_epoch"]) <= ttl:
                return cached["data"], str(cached["retrieved_at"]), True
        except (OSError, ValueError, KeyError, TypeError):
            pass

    merged = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if headers:
        merged.update(headers)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        merged["Content-Type"] = "application/json"
    max_retries = max(0, int(os.getenv("LONGTAIL_MAX_RETRIES", "3") or "0"))
    base_delay = max(0.0, float(os.getenv("LONGTAIL_RETRY_BASE_SECONDS", "0.5") or "0"))
    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        request = urllib.request.Request(url, data=data, headers=merged)
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                payload = json.loads(response.read().decode("utf-8"))
            retrieved_at = _now()
            if ttl > 0:
                try:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    tmp = cache_path.with_suffix(".tmp")
                    tmp.write_text(json.dumps({"cached_at_epoch": time.time(), "retrieved_at": retrieved_at, "data": payload}), encoding="utf-8")
                    tmp.replace(cache_path)
                except OSError:
                    pass
            return payload, retrieved_at, False
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            last_error = DataSourceError(f"HTTP {exc.code} from {redact_url(url)}: {detail}")
            retryable = exc.code == 429 or 500 <= exc.code < 600
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            delay = min(float(retry_after), 30.0) if retry_after and retry_after.isdigit() else min(base_delay * (2**attempt), 8.0)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = DataSourceError(f"Could not read {redact_url(url)}: {exc}")
            retryable = True
            delay = min(base_delay * (2**attempt), 8.0)
        if not retryable or attempt >= max_retries:
            break
        if delay:
            time.sleep(delay)
    raise last_error or DataSourceError(f"Could not read {redact_url(url)}")


def _request_json(url: str, *, headers: dict[str, str] | None = None, body: dict[str, Any] | None = None) -> Any:
    return _request_json_meta(url, headers=headers, body=body)[0]

class CoinGeckoClient:
    """CoinGecko REST client.

    Keyless mode is the default for a judge-runnable prototype. If the builder
    claims the hackathon Analyst key, set COINGECKO_PRO_API_KEY locally; the
    key is sent as a header and is never printed or written to output.
    """

    def __init__(self) -> None:
        self.pro_key = os.getenv("COINGECKO_PRO_API_KEY", "").strip()
        self.demo_key = os.getenv("COINGECKO_DEMO_API_KEY", "").strip()
        self.base = COINGECKO_PRO_BASE if self.pro_key else COINGECKO_KEYLESS_BASE
        self.mode = "pro-key" if self.pro_key else ("demo-key" if self.demo_key else "keyless")

    def _headers(self) -> dict[str, str]:
        if self.pro_key:
            return {"x-cg-pro-api-key": self.pro_key}
        if self.demo_key:
            return {"x-cg-demo-api-key": self.demo_key}
        return {}

    def get(self, path: str, params: dict[str, str] | None = None) -> tuple[Any, str, str, bool]:
        url = f"{self.base}{path}"
        if params:
            url += f"?{urllib.parse.urlencode(params)}"
        data, retrieved_at, cached = _request_json_meta(url, headers=self._headers())
        return data, url, retrieved_at, cached

    def search(self, query: str) -> tuple[list[dict[str, Any]], str, str, bool]:
        data, url, retrieved_at, cached = self.get("/search", {"query": query})
        coins = data.get("coins") if isinstance(data, dict) else None
        if not isinstance(coins, list):
            raise DataSourceError("CoinGecko search returned an unexpected payload")
        return [c for c in coins if isinstance(c, dict)], url, retrieved_at, cached

    def contract(self, mint: str) -> tuple[dict[str, Any], str, str, bool]:
        safe_mint = urllib.parse.quote(mint, safe="")
        data, url, retrieved_at, cached = self.get(f"/coins/solana/contract/{safe_mint}")
        if not isinstance(data, dict) or not data.get("id"):
            raise DataSourceError("CoinGecko contract lookup returned no coin ID")
        return data, url, retrieved_at, cached

    def market(self, coin_id: str) -> tuple[dict[str, Any], str, str, bool]:
        data, url, retrieved_at, cached = self.get(
            "/coins/markets",
            {
                "vs_currency": "usd",
                "ids": coin_id,
                "price_change_percentage": "24h,7d,30d",
            },
        )
        if not isinstance(data, list) or not data:
            raise DataSourceError(f"CoinGecko returned no market row for coin id {coin_id!r}")
        return data[0], url, retrieved_at, cached

    def coin(self, coin_id: str) -> tuple[dict[str, Any], str, str, bool]:
        safe_id = urllib.parse.quote(coin_id, safe="")
        data, url, retrieved_at, cached = self.get(
            f"/coins/{safe_id}",
            {
                "localization": "false",
                "tickers": "false",
                "market_data": "false",
                "community_data": "false",
                "developer_data": "false",
                "sparkline": "false",
            },
        )
        if not isinstance(data, dict):
            raise DataSourceError(f"CoinGecko returned unexpected coin payload for {coin_id!r}")
        return data, url, retrieved_at, cached


def fetch_geckoterminal_solana(mint: str) -> tuple[dict[str, Any], str, str, bool]:
    safe_mint = urllib.parse.quote(mint, safe="")
    url = f"{GECKOTERMINAL_BASE}/networks/solana/tokens/{safe_mint}?include=top_pools"
    data, retrieved_at, cached = _request_json_meta(url)
    if not isinstance(data, dict) or "data" not in data:
        raise DataSourceError("GeckoTerminal returned an unexpected token payload")
    return data, url, retrieved_at, cached


def solana_rpc(method: str, params: list[Any], rpc_url: str) -> tuple[dict[str, Any], str, str, bool]:
    payload, retrieved_at, cached = _request_json_meta(
        rpc_url,
        body={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
    )
    if not isinstance(payload, dict) or "result" not in payload:
        raise DataSourceError(f"Solana RPC {method} returned no result: {str(payload)[:300]}")
    return payload["result"], redact_url(rpc_url), retrieved_at, cached


def fetch_solana_mint(mint: str, rpc_url: str) -> dict[str, Any]:
    account, _, account_retrieved_at, account_cached = solana_rpc(
        "getAccountInfo",
        [mint, {"encoding": "jsonParsed", "commitment": "finalized"}],
        rpc_url,
    )
    supply, _, supply_retrieved_at, supply_cached = solana_rpc(
        "getTokenSupply",
        [mint, {"commitment": "finalized"}],
        rpc_url,
    )
    value = account.get("value")
    if not value:
        raise DataSourceError(f"Solana account not found for mint {mint}")
    parsed = value.get("data", {}).get("parsed", {})
    info = parsed.get("info", {}) if isinstance(parsed, dict) else {}
    supply_value = supply.get("value", {})
    return {
        "mint": mint,
        "account_slot": account.get("context", {}).get("slot"),
        "supply_slot": supply.get("context", {}).get("slot"),
        "owner_program": value.get("owner"),
        "parsed_program": value.get("data", {}).get("program"),
        "parsed_type": parsed.get("type") if isinstance(parsed, dict) else None,
        "decimals": info.get("decimals", supply_value.get("decimals")),
        "mint_authority": info.get("mintAuthority"),
        "freeze_authority": info.get("freezeAuthority"),
        "is_initialized": info.get("isInitialized"),
        "supply_raw": supply_value.get("amount"),
        "supply_ui": supply_value.get("uiAmountString") or supply_value.get("uiAmount"),
        "lamports": value.get("lamports"),
        "executable": value.get("executable"),
        "_retrieved_at": max(account_retrieved_at, supply_retrieved_at),
        "_cached": account_cached or supply_cached,
    }


def _num(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _pct_change_label(value: float | None) -> str:
    return "not reported" if value is None else f"{value:+.2f}%"


def assess(
    market: dict[str, Any],
    solana: dict[str, Any] | None,
    geckoterminal: dict[str, Any] | None,
) -> tuple[int, str, list[Finding]]:
    """Return a transparent caution score. Higher means more review needed."""
    score = 0
    findings: list[Finding] = []

    mcap = _num(market.get("market_cap"))
    fdv = _num(market.get("fully_diluted_valuation"))
    volume = _num(market.get("total_volume"))
    change_24h = _num(market.get("price_change_percentage_24h_in_currency"))
    if change_24h is None:
        change_24h = _num(market.get("price_change_percentage_24h"))
    change_7d = _num(market.get("price_change_percentage_7d_in_currency"))
    ath_change = _num(market.get("ath_change_percentage"))
    circulating = _num(market.get("circulating_supply"))
    total = _num(market.get("total_supply"))

    if mcap and volume is not None:
        ratio = volume / mcap
        if ratio < 0.005:
            score += 25
            findings.append(Finding("caution", "Thin reported turnover", f"24h volume / market cap is {ratio:.2%}.", "CoinGecko /coins/markets"))
        elif ratio < 0.02:
            score += 12
            findings.append(Finding("watch", "Modest reported turnover", f"24h volume / market cap is {ratio:.2%}.", "CoinGecko /coins/markets"))
        else:
            findings.append(Finding("info", "Reported turnover is not thin by this rule", f"24h volume / market cap is {ratio:.2%}.", "CoinGecko /coins/markets"))
    else:
        score += 15
        findings.append(Finding("watch", "Missing market-cap or volume field", "The turnover rule could not be evaluated from the returned fields.", "CoinGecko /coins/markets"))

    if mcap and fdv:
        multiple = fdv / mcap
        if multiple > 3:
            score += 20
            findings.append(Finding("caution", "Large FDV gap", f"FDV / market cap is {multiple:.2f}x.", "CoinGecko /coins/markets"))
        elif multiple > 1.5:
            score += 10
            findings.append(Finding("watch", "Material FDV gap", f"FDV / market cap is {multiple:.2f}x.", "CoinGecko /coins/markets"))
        else:
            findings.append(Finding("info", "FDV gap is contained by this rule", f"FDV / market cap is {multiple:.2f}x.", "CoinGecko /coins/markets"))

    if circulating is not None and total:
        share = circulating / total
        if share < 0.5:
            score += 15
            findings.append(Finding("watch", "Less than half of total supply is circulating", f"Circulating / total supply is {share:.2%}.", "CoinGecko /coins/markets"))
        else:
            findings.append(Finding("info", "Most reported total supply is circulating", f"Circulating / total supply is {share:.2%}.", "CoinGecko /coins/markets"))

    for label, change in (("24h", change_24h), ("7d", change_7d)):
        if change is not None and abs(change) >= 20:
            score += 15
            findings.append(Finding("caution", f"Large {label} move", f"Reported {label} change is {_pct_change_label(change)}; verify the cause before acting.", "CoinGecko /coins/markets"))
        elif change is not None and abs(change) >= 10:
            score += 8
            findings.append(Finding("watch", f"Material {label} move", f"Reported {label} change is {_pct_change_label(change)}.", "CoinGecko /coins/markets"))

    if not fdv:
        score += 8
        findings.append(Finding("watch", "Missing FDV field", "FDV was not reported, so dilution gap could not be checked.", "CoinGecko /coins/markets"))
    if circulating is None or not total:
        score += 8
        findings.append(Finding("watch", "Missing supply field", "Circulating or total supply was not reported, so circulating share could not be checked.", "CoinGecko /coins/markets"))
    for label, change in (("24h", change_24h), ("7d", change_7d)):
        if change is None:
            score += 6
            findings.append(Finding("watch", f"Missing {label} change", f"CoinGecko did not report a {label} percentage change.", "CoinGecko /coins/markets"))

    if ath_change is not None:
        findings.append(Finding("info", "Distance from reported ATH", f"CoinGecko reports {_pct_change_label(ath_change)} versus ATH; this is context, not a valuation.", "CoinGecko /coins/markets"))

    if solana is None:
        score += 15
        findings.append(Finding("watch", "No Solana mint verified in this run", "CoinGecko metadata did not provide a Solana platform address, or the user did not supply one.", "CoinGecko /coins/{id}; Solana RPC"))
    else:
        if solana.get("mint_authority"):
            score += 15
            findings.append(Finding("watch", "Mint authority is still set", f"Mint authority: {solana['mint_authority']}. Confirm who controls it and under what policy.", "Solana RPC getAccountInfo"))
        else:
            findings.append(Finding("info", "Mint authority is not set", "The parsed mint account returned no mint authority.", "Solana RPC getAccountInfo"))
        if solana.get("freeze_authority"):
            score += 10
            findings.append(Finding("watch", "Freeze authority is still set", f"Freeze authority: {solana['freeze_authority']}. Confirm the freeze policy.", "Solana RPC getAccountInfo"))
        else:
            findings.append(Finding("info", "Freeze authority is not set", "The parsed mint account returned no freeze authority.", "Solana RPC getAccountInfo"))

    if geckoterminal is None:
        score += 12 if solana is not None else 8
        findings.append(Finding("watch", "GeckoTerminal DEX data unavailable", "DEX reserve, pool concentration, and cross-source price/supply checks could not be completed.", "GeckoTerminal Solana token"))
    else:
        attrs = geckoterminal.get("data", {}).get("attributes", {})
        reserve = _num(attrs.get("total_reserve_in_usd"))
        dex_volume = _num((attrs.get("volume_usd") or {}).get("h24"))
        pools = [pool for pool in (geckoterminal.get("included") or []) if isinstance(pool, dict)]
        pool_reserves = [_num((pool.get("attributes") or {}).get("reserve_in_usd")) for pool in pools]
        pool_reserves = [value for value in pool_reserves if value is not None]
        pool_sum = sum(pool_reserves)
        reserve_contradiction = bool(reserve is not None and pool_reserves and (max(pool_reserves) > reserve * 1.05 or pool_sum > reserve * 1.25))
        if reserve_contradiction:
            score += 20
            findings.append(Finding(
                "caution",
                "Contradictory pool reserve data",
                f"Top-pool reserves sum to ${pool_sum:,.2f} USD and the largest pool reports ${max(pool_reserves):,.2f} USD, versus token total reserve ${reserve:,.2f} USD. Treat reserve figures as unreliable until the pool identities/indexing are rechecked.",
                "GeckoTerminal Solana token + top pools",
            ))
        elif reserve is None:
            score += 12
            findings.append(Finding("watch", "Missing DEX reserve field", "GeckoTerminal did not report total reserve in USD.", "GeckoTerminal Solana token"))
        elif reserve < 100_000:
            score += 20
            findings.append(Finding("caution", "Low reported Solana DEX reserve", f"GeckoTerminal reports ${reserve:,.2f} USD total reserve.", "GeckoTerminal Solana token"))
        elif reserve < 1_000_000:
            score += 10
            findings.append(Finding("watch", "Limited reported Solana DEX reserve", f"GeckoTerminal reports ${reserve:,.2f} USD total reserve.", "GeckoTerminal Solana token"))
        else:
            findings.append(Finding("info", "Solana DEX reserve reported", f"GeckoTerminal reports ${reserve:,.2f} USD total reserve" + (f" and ${dex_volume:,.2f} USD 24h DEX volume." if dex_volume is not None else "."), "GeckoTerminal Solana token"))

        if dex_volume is None:
            score += 5
            findings.append(Finding("watch", "Missing DEX volume field", "GeckoTerminal did not report 24h DEX volume in USD.", "GeckoTerminal Solana token"))
        elif reserve and not reserve_contradiction and dex_volume > 0 and reserve / dex_volume > 100:
            score += 10
            findings.append(Finding("watch", "Reserve is very large versus DEX turnover", f"Reported reserve / 24h DEX volume is {reserve / dex_volume:.1f}x; verify pool identity and whether reserve is economically usable.", "GeckoTerminal Solana token"))
        if reserve and pool_reserves and not reserve_contradiction:
            concentration = max(pool_reserves) / reserve
            if concentration > 0.8:
                score += 8
                findings.append(Finding("watch", "DEX reserve concentrated in one pool", f"Largest returned pool is {concentration:.1%} of reported token reserve.", "GeckoTerminal top pools"))

        cg_price = _num(market.get("current_price"))
        dex_price = _num(attrs.get("price_usd"))
        if cg_price and dex_price:
            deviation = abs(dex_price - cg_price) / cg_price
            if deviation > 0.02:
                score += 12
                findings.append(Finding("caution", "Cross-source price deviation", f"GeckoTerminal DEX price differs from CoinGecko price by {deviation:.2%}; recheck timing, pool identity, and liquidity.", "CoinGecko vs GeckoTerminal"))
            elif deviation > 0.005:
                score += 6
                findings.append(Finding("watch", "Material cross-source price deviation", f"GeckoTerminal DEX price differs from CoinGecko price by {deviation:.2%}.", "CoinGecko vs GeckoTerminal"))
        elif dex_price is None:
            score += 5
            findings.append(Finding("watch", "Missing DEX price field", "GeckoTerminal did not report token price in USD.", "GeckoTerminal Solana token"))

        gt_supply = _num(attrs.get("normalized_total_supply"))
        rpc_supply = _num((solana or {}).get("supply_ui"))
        if gt_supply is None:
            score += 5
            findings.append(Finding("watch", "Missing normalized supply field", "GeckoTerminal did not report normalized total supply.", "GeckoTerminal Solana token"))
        elif rpc_supply:
            diff = abs(gt_supply - rpc_supply) / rpc_supply
            if diff > 0.001:
                score += 8
                findings.append(Finding("watch", "Cross-source supply mismatch", f"GeckoTerminal normalized supply differs from Solana RPC supply by {diff:.2%}; treat the RPC finalized slot as the onchain reference and re-check timing/indexing.", "GeckoTerminal vs Solana RPC getTokenSupply"))
            else:
                findings.append(Finding("info", "Cross-source supply check passed", f"GeckoTerminal and Solana RPC supply differ by {diff:.4%}.", "GeckoTerminal vs Solana RPC getTokenSupply"))

    score = min(score, 100)
    if score >= 55:
        verdict = "HIGH REVIEW PRIORITY — do not act until the flagged items are resolved"
    elif score >= 30:
        verdict = "REVIEW BEFORE ACTION — material questions remain"
    else:
        verdict = "NO MAJOR FLAG FROM THESE RULES — still not an investment recommendation"
    return score, verdict, findings


_SOLANA_ADDRESS_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


def _source_note(base: str, cached: bool) -> str:
    return base + (" Served from local cache; retrieval time is the original fetch time." if cached else "")


def _resolve_input(
    query: str, client: CoinGeckoClient, mint_override: str | None, sources: list[SourceRef], limitations: list[str]
) -> tuple[str, str | None, str]:
    """Resolve a CoinGecko ID, ticker, or Solana mint using public APIs."""
    raw = query.strip().lstrip("$")
    if _SOLANA_ADDRESS_RE.fullmatch(raw):
        mint = mint_override or raw
        try:
            coin, url, retrieved_at, cached = client.contract(mint)
            sources.append(SourceRef("CoinGecko Solana contract lookup", url, retrieved_at, _source_note("Resolved mint to CoinGecko coin ID.", cached)))
            return str(coin["id"]), mint, "Solana mint via CoinGecko contract lookup"
        except DataSourceError as exc:
            limitations.append(f"CoinGecko contract lookup unavailable: {exc}")
        try:
            gt, url, retrieved_at, cached = fetch_geckoterminal_solana(mint)
            attrs = gt.get("data", {}).get("attributes", {})
            coin_id = attrs.get("coingecko_coin_id")
            sources.append(SourceRef("GeckoTerminal mint resolver", url, retrieved_at, _source_note("Used to resolve mint metadata.", cached)))
            if coin_id:
                return str(coin_id), mint, "Solana mint via GeckoTerminal coingecko_coin_id"
        except DataSourceError as exc:
            limitations.append(f"GeckoTerminal mint resolver unavailable: {exc}")
        return "", mint, "Solana mint only (CoinGecko ID unresolved)"

    # Hyphenated/lowercase IDs are the documented primary input; avoid an
    # extra search call. Tickers and single ambiguous words use /search.
    if "-" in raw:
        return raw.lower(), mint_override, "CoinGecko coin ID"
    try:
        coins, url, retrieved_at, cached = client.search(raw)
    except DataSourceError as exc:
        limitations.append(f"CoinGecko search unavailable; treating input as a coin ID: {exc}")
        return raw.lower(), mint_override, "CoinGecko coin ID (search unavailable)"
    sources.append(SourceRef("CoinGecko search resolver", url, retrieved_at, _source_note(f"Resolved input {raw!r}.", cached)))
    exact_id = [c for c in coins if str(c.get("id", "")).lower() == raw.lower()]
    if exact_id:
        return str(exact_id[0]["id"]), mint_override, "CoinGecko coin ID via search"
    exact_symbol = [c for c in coins if str(c.get("symbol", "")).lower() == raw.lower()]
    if exact_symbol:
        ranked = sorted(exact_symbol, key=lambda c: c.get("market_cap_rank") if isinstance(c.get("market_cap_rank"), int) else 10**9)
        chosen = ranked[0]
        if len(ranked) > 1:
            alternatives = ", ".join(str(c.get("id")) for c in ranked[1:4])
            limitations.append(
                f"Ticker {raw.upper()} is ambiguous across {len(ranked)} CoinGecko assets; chose highest-ranked {chosen.get('id')}. Alternatives include {alternatives}. Re-run with an explicit coin ID to disambiguate."
            )
        return str(chosen["id"]), mint_override, f"Ticker {raw.upper()} via CoinGecko search"
    return raw.lower(), mint_override, "CoinGecko coin ID (no exact search match)"


def _completeness(market: dict[str, Any], coin: dict[str, Any], solana: dict[str, Any] | None, gt: dict[str, Any] | None) -> int:
    score = 0
    if market:
        score += 20
        for key in ("current_price", "market_cap", "fully_diluted_valuation", "total_volume", "circulating_supply", "total_supply"):
            if _num(market.get(key)) is not None:
                score += 2
        for key in ("price_change_percentage_24h_in_currency", "price_change_percentage_7d_in_currency", "price_change_percentage_30d_in_currency", "ath_change_percentage", "last_updated"):
            if market.get(key) is not None:
                score += 2
    if coin:
        score += 10
        if coin.get("categories"):
            score += 3
        if coin.get("platforms"):
            score += 5
    if solana:
        score += 20
    if gt:
        score += 15
        attrs = gt.get("data", {}).get("attributes", {})
        if _num(attrs.get("total_reserve_in_usd")) is not None:
            score += 3
        if gt.get("included"):
            score += 2
    return min(score, 100)


def _evidence_ledger(memo_parts: dict[str, Any], sources: list[SourceRef]) -> list[dict[str, Any]]:
    market = memo_parts["market"]
    gt = memo_parts["geckoterminal"] or {}
    attrs = gt.get("data", {}).get("attributes", {}) if isinstance(gt, dict) else {}
    source_time = {source.name: source.retrieved_at for source in sources}
    rows = [
        ("Price", market.get("current_price"), "USD/token", "CoinGecko market data"),
        ("Market cap", market.get("market_cap"), "USD", "CoinGecko market data"),
        ("Fully diluted valuation", market.get("fully_diluted_valuation"), "USD", "CoinGecko market data"),
        ("24h volume", market.get("total_volume"), "USD/24h", "CoinGecko market data"),
        ("DEX reserve", attrs.get("total_reserve_in_usd"), "USD", "GeckoTerminal Solana token + top pools"),
        ("DEX volume", (attrs.get("volume_usd") or {}).get("h24"), "USD/24h", "GeckoTerminal Solana token + top pools"),
        ("Solana supply", (memo_parts["solana"] or {}).get("supply_ui"), "tokens", "Solana JSON-RPC getAccountInfo + getTokenSupply"),
    ]
    ledger = []
    for metric, value, unit, source in rows:
        number = _num(value)
        ledger.append({
            "metric": metric,
            "value": number,
            "unit": unit,
            "source": source,
            "retrieved_at": source_time.get(source),
            "status": "reported" if number is not None else "missing",
        })
    return ledger


def build_memo(coin_id: str, mint_override: str | None = None, rpc_url: str | None = None) -> Memo:
    """Build a full or explicitly partial memo; one source failure is not fatal."""
    load_dotenv()
    generated_at = _now()
    client = CoinGeckoClient()
    sources: list[SourceRef] = []
    limitations = [
        "This memo is research support, not financial advice and not a buy/sell recommendation.",
        "The caution score is a transparent triage rule set, not a probability of loss or fraud.",
        "Holder concentration, contract audit status, team identity, unlock schedule, and offchain liabilities are not verified by this prototype.",
        "CoinGecko keyless access is rate-limited and intended for prototyping; use the hackathon Analyst key locally for submission-grade runs.",
        "Solana integration is read-only JSON-RPC. No wallet is connected and no transaction is signed or sent.",
    ]
    resolved_id, mint, resolved_via = _resolve_input(coin_id, client, mint_override, sources, limitations)
    rpc = rpc_url or os.getenv("SOLANA_RPC_URL", DEFAULT_SOLANA_RPC)
    market: dict[str, Any] = {}
    coin: dict[str, Any] = {}
    solana = None
    geckoterminal = None

    if resolved_id:
        try:
            market, url, retrieved_at, cached = client.market(resolved_id)
            sources.append(SourceRef("CoinGecko market data", url, retrieved_at, _source_note(f"Access mode: {client.mode}; attribution required.", cached)))
        except DataSourceError as exc:
            limitations.append(f"PARTIAL MEMO: CoinGecko market data unavailable: {exc}")
        try:
            coin, url, retrieved_at, cached = client.coin(resolved_id)
            sources.append(SourceRef("CoinGecko coin metadata", url, retrieved_at, _source_note("Used for categories and Solana platform address.", cached)))
        except DataSourceError as exc:
            limitations.append(f"PARTIAL MEMO: CoinGecko coin metadata unavailable: {exc}")
    else:
        limitations.append("PARTIAL MEMO: no CoinGecko coin ID could be resolved from the supplied mint.")

    mint = mint or (coin.get("platforms") or {}).get("solana") or None
    if mint:
        try:
            solana = fetch_solana_mint(mint, rpc)
            sources.append(SourceRef(
                "Solana JSON-RPC getAccountInfo + getTokenSupply",
                redact_url(rpc),
                str(solana.pop("_retrieved_at", generated_at)),
                _source_note(f"Finalized commitment; mint {mint}.", bool(solana.pop("_cached", False))),
            ))
        except DataSourceError as exc:
            limitations.append(f"PARTIAL MEMO: Solana RPC unavailable: {exc}")
        # Reuse resolver payload when it is already the same GT response.
        try:
            geckoterminal, gt_url, retrieved_at, cached = fetch_geckoterminal_solana(mint)
            if not any(source.url == gt_url for source in sources):
                sources.append(SourceRef("GeckoTerminal Solana token + top pools", gt_url, retrieved_at, _source_note("CoinGecko onchain DEX data; attribution required.", cached)))
        except DataSourceError as exc:
            limitations.append(f"PARTIAL MEMO: GeckoTerminal data unavailable: {exc}")
    else:
        limitations.append("No Solana mint was available from CoinGecko metadata and none was supplied with --mint.")

    if not market and not coin and not solana and not geckoterminal:
        raise DataSourceError("All data sources failed; no memo could be built. " + " ".join(limitations[-3:]))

    score, verdict, findings = assess(market, solana, geckoterminal)
    gt_attrs = (geckoterminal or {}).get("data", {}).get("attributes", {})
    name = str(market.get("name") or coin.get("name") or gt_attrs.get("name") or resolved_id or coin_id)
    symbol = str(market.get("symbol") or coin.get("symbol") or gt_attrs.get("symbol") or "").upper()
    parts = {"market": market, "solana": solana, "geckoterminal": geckoterminal}
    reviewer_queue = [
        f"Resolve [{finding.severity}] {finding.title}: {finding.detail}"
        for finding in findings if finding.severity in {"caution", "watch"}
    ][:8]
    if not reviewer_queue:
        reviewer_queue = ["Verify holder concentration, audit status, unlocks, and team/issuer policy from primary sources before any action."]
    return Memo(
        generated_at=generated_at,
        coin_id=resolved_id or "unresolved",
        name=name,
        symbol=symbol,
        verdict=verdict,
        caution_score=score,
        market=market,
        categories=list(coin.get("categories") or []),
        solana_mint=mint,
        solana=solana,
        geckoterminal=geckoterminal,
        findings=findings,
        sources=sources,
        limitations=limitations,
        input_query=coin_id,
        resolved_via=resolved_via,
        data_completeness_percent=_completeness(market, coin, solana, geckoterminal),
        evidence_ledger=_evidence_ledger(parts, sources),
        reviewer_queue=reviewer_queue,
    )

def _fmt_usd(value: Any) -> str:
    number = _num(value)
    if number is None:
        return "not reported"
    if abs(number) >= 10:
        return f"${number:,.2f}"
    return f"${number:,.6f}".rstrip("0").rstrip(".")


def _fmt_number(value: Any) -> str:
    number = _num(value)
    return "not reported" if number is None else f"{number:,.2f}"


def render_markdown(memo: Memo) -> str:
    m = memo.market
    lines = [
        f"# Token due-diligence memo — {memo.name} ({memo.symbol})",
        "",
        f"Generated: `{memo.generated_at}`  ",
        f"Input: `{memo.input_query or memo.coin_id}` → CoinGecko ID: `{memo.coin_id}` ({memo.resolved_via})  ",
        f"Verdict: **{memo.verdict}**  ",
        f"Caution score: **{memo.caution_score}/100** (higher = more review needed)  ",
        f"Data completeness: **{memo.data_completeness_percent}%** (weighted source/field coverage; missing data adds caution)",
        "",
        "> Data by CoinGecko / GeckoTerminal. Solana state read via public JSON-RPC. This is not financial advice.",
        "",
        "## Market snapshot (CoinGecko)",
        "",
        f"- Price: {_fmt_usd(m.get('current_price'))}",
        f"- Market cap: {_fmt_usd(m.get('market_cap'))} (rank {m.get('market_cap_rank') or 'not reported'})",
        f"- Fully diluted valuation: {_fmt_usd(m.get('fully_diluted_valuation'))}",
        f"- 24h volume: {_fmt_usd(m.get('total_volume'))}",
        f"- 24h change: {_pct_change_label(_num(m.get('price_change_percentage_24h_in_currency')))}",
        f"- 7d change: {_pct_change_label(_num(m.get('price_change_percentage_7d_in_currency')))}",
        f"- 30d change: {_pct_change_label(_num(m.get('price_change_percentage_30d_in_currency')))}",
        f"- Circulating / total supply: {_fmt_number(m.get('circulating_supply'))} / {_fmt_number(m.get('total_supply'))}",
        f"- CoinGecko last updated: `{m.get('last_updated') or 'not reported'}`",
        "",
        "## Categories (CoinGecko metadata)",
        "",
        ", ".join(memo.categories[:12]) if memo.categories else "Not reported.",
        "",
        "## Solana read-only check",
        "",
    ]
    if memo.solana:
        s = memo.solana
        lines += [
            f"- Mint: `{s.get('mint')}`",
            f"- Parsed type / program: `{s.get('parsed_type')}` / `{s.get('parsed_program')}`",
            f"- Owner program: `{s.get('owner_program')}`",
            f"- Decimals: {s.get('decimals')}",
            f"- Supply (RPC): {s.get('supply_ui')} (raw `{s.get('supply_raw')}`)",
            f"- Mint authority: `{s.get('mint_authority') or 'not set'}`",
            f"- Freeze authority: `{s.get('freeze_authority') or 'not set'}`",
            f"- Finalized slots: account `{s.get('account_slot')}`, supply `{s.get('supply_slot')}`",
        ]
    else:
        lines.append("No Solana mint was verified in this run.")

    lines += ["", "## GeckoTerminal Solana DEX snapshot", ""]
    if memo.geckoterminal:
        attrs = memo.geckoterminal.get("data", {}).get("attributes", {})
        pools = memo.geckoterminal.get("included") or []
        lines += [
            f"- Token price (DEX): {_fmt_usd(attrs.get('price_usd'))}",
            f"- Total reserve: {_fmt_usd(attrs.get('total_reserve_in_usd'))}",
            f"- 24h DEX volume: {_fmt_usd((attrs.get('volume_usd') or {}).get('h24'))}",
            f"- Normalized total supply: {attrs.get('normalized_total_supply') or 'not reported'}",
            f"- Top pools returned: {len(pools)}",
        ]
        for pool in pools[:3]:
            p = pool.get("attributes", {})
            lines.append(
                f"  - {p.get('name') or 'Unnamed pool'} — reserve {_fmt_usd(p.get('reserve_in_usd'))}, "
                f"24h volume {_fmt_usd((p.get('volume_usd') or {}).get('h24'))}, address `{p.get('address')}`"
            )
    else:
        lines.append("Unavailable or not applicable in this run; see limitations.")

    lines += ["", "## Evidence ledger (value · unit · source · time · status)", ""]
    if memo.evidence_ledger:
        lines += ["| Metric | Value | Unit | Source | Retrieved | Status |", "|---|---:|---|---|---|---|"]
        for row in memo.evidence_ledger:
            value = "not reported" if row.get("value") is None else f"{row['value']:,.6f}".rstrip("0").rstrip(".")
            lines.append(f"| {row['metric']} | {value} | {row['unit']} | {row['source']} | {row.get('retrieved_at') or 'not available'} | {row['status']} |")
    else:
        lines.append("No evidence ledger was generated.")

    lines += ["", "## Reviewer action queue", ""]
    lines += [f"{index}. {item}" for index, item in enumerate(memo.reviewer_queue, 1)] or ["No reviewer actions generated."]
    lines += ["", "## Agent findings", ""]
    for finding in memo.findings:
        lines.append(f"- **[{finding.severity.upper()}] {finding.title}.** {finding.detail} _Source: {finding.source}._")

    lines += ["", "## Sources", ""]
    for source in memo.sources:
        lines.append(f"- [{source.name}]({source.url}) — retrieved `{source.retrieved_at}`. {source.note}")

    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in memo.limitations]
    lines.append("")
    return "\n".join(lines)

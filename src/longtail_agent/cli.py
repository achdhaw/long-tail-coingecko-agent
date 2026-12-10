"""Command-line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .agent import DataSourceError, build_memo, render_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="longtail-agent",
        description="Build a source-grounded token due-diligence memo from CoinGecko + Solana read-only data.",
    )
    parser.add_argument("coin_id", help="CoinGecko coin ID, ticker, or Solana mint, e.g. usd-coin, USDC, or EPjFW...")
    parser.add_argument("--mint", help="Optional Solana mint override. Default: CoinGecko platforms.solana")
    parser.add_argument("--rpc-url", help="Optional Solana JSON-RPC URL. Default: SOLANA_RPC_URL or public mainnet-beta")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", "-o", help="Write output to this file instead of stdout")
    parser.add_argument("--no-cache", action="store_true", help="Disable the short local response cache")
    parser.add_argument("--cache-ttl", type=int, help="Local cache TTL in seconds (default: LONGTAIL_CACHE_TTL_SECONDS or 300)")
    args = parser.parse_args(argv)
    if args.no_cache:
        os.environ["LONGTAIL_CACHE_TTL_SECONDS"] = "0"
    elif args.cache_ttl is not None:
        os.environ["LONGTAIL_CACHE_TTL_SECONDS"] = str(max(0, args.cache_ttl))

    try:
        memo = build_memo(args.coin_id, mint_override=args.mint, rpc_url=args.rpc_url)
    except DataSourceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("hint: retries/backoff already ran; keyless CoinGecko access is rate-limited, so wait or set a local API key.", file=sys.stderr)
        return 2

    output = json.dumps(memo.to_dict(), indent=2, ensure_ascii=False) if args.format == "json" else render_markdown(memo)
    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(output + "\n", encoding="utf-8")
        print(f"wrote {path}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Unit tests.

The dictionaries below are synthetic test fixtures only. They are not market
data, not example output, and must never be presented as real token figures.
"""

import unittest

from longtail_agent.agent import Memo, assess, render_markdown


class AssessTests(unittest.TestCase):
    def test_thin_market_and_authorities_raise_caution(self):
        market = {
            "market_cap": 1_000_000,
            "fully_diluted_valuation": 10_000_000,
            "total_volume": 1_000,
            "price_change_percentage_24h_in_currency": 25,
            "price_change_percentage_7d_in_currency": 5,
            "ath_change_percentage": -90,
            "circulating_supply": 10,
            "total_supply": 100,
        }
        solana = {"mint_authority": "MintAuthority111", "freeze_authority": "FreezeAuthority111", "supply_ui": "100"}
        gecko = {
            "data": {
                "attributes": {
                    "total_reserve_in_usd": "5000",
                    "volume_usd": {"h24": "100"},
                    "normalized_total_supply": "100",
                }
            }
        }
        score, verdict, findings = assess(market, solana, gecko)
        self.assertGreaterEqual(score, 55)
        self.assertIn("HIGH REVIEW PRIORITY", verdict)
        self.assertTrue(any(f.severity == "caution" for f in findings))

    def test_missing_solana_mint_is_flagged_not_invented(self):
        market = {
            "market_cap": 1_000_000_000,
            "fully_diluted_valuation": 1_100_000_000,
            "total_volume": 100_000_000,
            "price_change_percentage_24h_in_currency": 1,
            "price_change_percentage_7d_in_currency": 2,
            "circulating_supply": 90,
            "total_supply": 100,
        }
        score, _, findings = assess(market, None, None)
        self.assertEqual(score, 23)  # no Solana mint (15) + no GeckoTerminal data (8)
        self.assertTrue(any("No Solana mint" in f.title for f in findings))

    def test_markdown_contains_attribution_and_limitations(self):
        memo = Memo(
            generated_at="2026-12-10T00:00:00Z",
            coin_id="fixture",
            name="Fixture",
            symbol="FIX",
            verdict="REVIEW BEFORE ACTION — material questions remain",
            caution_score=30,
            market={"current_price": 1, "last_updated": "2026-12-10T00:00:00Z"},
            categories=[],
            solana_mint=None,
            solana=None,
            geckoterminal=None,
            limitations=["Synthetic test fixture only."],
        )
        rendered = render_markdown(memo)
        self.assertIn("Data by CoinGecko", rendered)
        self.assertIn("not financial advice", rendered)
        self.assertIn("Synthetic test fixture only", rendered)


if __name__ == "__main__":
    unittest.main()


class ImprovementTests(unittest.TestCase):
    def test_pool_reserve_contradiction_is_caution(self):
        market = {"current_price": 1, "market_cap": 1_000_000_000, "fully_diluted_valuation": 1_000_000_000,
                  "total_volume": 100_000_000, "price_change_percentage_24h_in_currency": 0,
                  "price_change_percentage_7d_in_currency": 0, "circulating_supply": 100, "total_supply": 100}
        solana = {"mint_authority": None, "freeze_authority": None, "supply_ui": "100"}
        gecko = {"data": {"attributes": {"price_usd": "1", "total_reserve_in_usd": "1000000",
                 "volume_usd": {"h24": "100000"}, "normalized_total_supply": "100"}},
                 "included": [{"attributes": {"reserve_in_usd": "5000000"}}]}
        score, _, findings = assess(market, solana, gecko)
        self.assertGreaterEqual(score, 20)
        self.assertTrue(any("Contradictory pool reserve" in f.title for f in findings))

    def test_missing_fields_are_penalized(self):
        score, _, findings = assess({}, None, None)
        self.assertGreater(score, 50)
        self.assertTrue(any("Missing FDV" in f.title for f in findings))
        self.assertTrue(any("GeckoTerminal DEX data unavailable" in f.title for f in findings))

    def test_rpc_url_redaction(self):
        from longtail_agent.agent import redact_url
        redacted = redact_url("https://user:pass@rpc.example.com/v2/abcdefghijklmnopqrstuvwxyz?api-key=secret")
        self.assertNotIn("pass", redacted)
        self.assertNotIn("secret", redacted)
        self.assertNotIn("abcdefghijklmnopqrstuvwxyz", redacted)

    def test_retry_and_cache(self):
        import io, json, os, tempfile
        from unittest.mock import patch
        from longtail_agent.agent import _request_json_meta
        calls = {"n": 0}
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"ok": true}'
        def flaky(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 1:
                raise TimeoutError("temporary")
            return Response()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "LONGTAIL_CACHE_DIR": tmp, "LONGTAIL_CACHE_TTL_SECONDS": "300",
            "LONGTAIL_MAX_RETRIES": "2", "LONGTAIL_RETRY_BASE_SECONDS": "0",
        }), patch("longtail_agent.agent.urllib.request.urlopen", side_effect=flaky):
            first, _, cached1 = _request_json_meta("https://example.test/data")
            second, _, cached2 = _request_json_meta("https://example.test/data")
        self.assertEqual(first, {"ok": True})
        self.assertEqual(second, {"ok": True})
        self.assertFalse(cached1)
        self.assertTrue(cached2)
        self.assertEqual(calls["n"], 2)

    def test_ticker_and_mint_resolution(self):
        from longtail_agent.agent import CoinGeckoClient, _resolve_input
        client = CoinGeckoClient()
        sources, limitations = [], []
        with unittest.mock.patch.object(client, "search", return_value=([
            {"id": "usd-coin", "symbol": "usdc", "market_cap_rank": 4},
            {"id": "other-usdc", "symbol": "usdc", "market_cap_rank": 900},
        ], "https://example.test/search", "2026-12-10T00:00:00Z", False)):
            coin_id, mint, via = _resolve_input("USDC", client, None, sources, limitations)
        self.assertEqual((coin_id, mint), ("usd-coin", None))
        self.assertIn("Ticker", via)
        self.assertTrue(any("ambiguous" in item for item in limitations))

        mint = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
        with unittest.mock.patch.object(client, "contract", return_value=(
            {"id": "usd-coin"}, "https://example.test/contract", "2026-12-10T00:00:00Z", False)):
            coin_id, resolved_mint, via = _resolve_input(mint, client, None, [], [])
        self.assertEqual((coin_id, resolved_mint), ("usd-coin", mint))
        self.assertIn("mint", via)

    def test_partial_memo_when_market_fails(self):
        from unittest.mock import patch
        from longtail_agent.agent import CoinGeckoClient, DataSourceError, build_memo
        with patch.object(CoinGeckoClient, "market", side_effect=DataSourceError("rate limited")), \
             patch.object(CoinGeckoClient, "coin", return_value=(
                 {"name": "Fixture", "symbol": "fix", "categories": [], "platforms": {}},
                 "https://example.test/coin", "2026-12-10T00:00:00Z", False)):
            memo = build_memo("fixture-coin")
        self.assertEqual(memo.name, "Fixture")
        self.assertLess(memo.data_completeness_percent, 100)
        self.assertTrue(any("PARTIAL MEMO" in item for item in memo.limitations))

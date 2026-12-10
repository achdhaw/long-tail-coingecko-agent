# Demo video script (≤3 minutes)

Do not record until the repo is public, the example output is regenerated,
and any API key is hidden from the screen.

## 0:00–0:25 — Problem

“Token research often starts with unsourced claims. This agent builds a
due-diligence memo where every number links back to CoinGecko, GeckoTerminal,
or Solana RPC. It never trades or touches a wallet.”

Show `README.md` and the architecture diagram.

## 0:25–1:10 — Run it live

Run:

```bash
./scripts/demo.sh usd-coin
```

Point out the generated timestamp, CoinGecko price/market cap/volume, and the
source links at the bottom. State clearly that keyless mode works for the
prototype and the Analyst key can be set locally for higher limits.

## 1:10–1:55 — Solana verification

Scroll to “Solana read-only check”. Explain that the mint came from CoinGecko
platform metadata, then `getAccountInfo` and `getTokenSupply` verified mint
authority, freeze authority, decimals, supply, and finalized slots. Emphasize:
read-only, no wallet, no signing, no fund movement.

## 1:55–2:35 — Agent judgement

Show findings and caution score. Explain two or three flags from the actual
run, especially any cross-source mismatch. Say the score is triage, not a
buy/sell signal.

## 2:35–3:00 — Close

Show limitations and tests:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Close with: “The value is a grounded first memo in seconds, with the questions
a human still needs to answer made explicit.”

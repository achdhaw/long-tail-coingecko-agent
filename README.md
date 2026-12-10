# Long Tail CoinGecko Agent

A narrow, judge-runnable **token due-diligence memo agent** for the Long Tail
AI Agents track. Give it a CoinGecko coin ID, ticker, or Solana mint; it resolves the asset, gathers CoinGecko market and
metadata, GeckoTerminal Solana DEX data, and Solana mint state through
read-only JSON-RPC, cross-checks the sources, and writes a short memo where
every figure is traceable to a source URL and retrieval time.

![Architecture](docs/assets/architecture.svg)

## Demo screenshots and video

Real local terminal output, rendered without changing values. Data by
CoinGecko / GeckoTerminal.

![Real demo command and CoinGecko memo](docs/assets/01-demo-command-memo.png)

![Solana read-only check and GeckoTerminal DEX snapshot](docs/assets/02-solana-geckoterminal.png)

![Real unit test run](docs/assets/03-unit-tests.png)

[Watch the 46 second demo video](docs/assets/demo-video.mp4). It shows the
command, memo output, Solana section, evidence ledger, and unit tests.

> **Safety boundary:** this prototype does not trade, connect a wallet, sign a
> transaction, move funds, or make a buy/sell recommendation. It is research
> triage for a human reviewer.

## Why this exists

Token research is full of unsourced screenshots and confident claims. This
agent does the opposite:

- pulls live market data from CoinGecko;
- resolves the Solana mint from CoinGecko platform metadata;
- verifies mint/freeze authority and supply directly from Solana RPC;
- checks Solana DEX reserve, volume, and top pools through GeckoTerminal;
- flags thin turnover, FDV gaps, large moves, live authorities, low DEX
  reserve, contradictory pool reserves, price/supply mismatches, and missing
  fields (missing data is penalized, never silently treated as safe);
- emits an evidence ledger (value · unit · source · retrieval time · status),
  a data-completeness percentage, and a prioritized reviewer action queue;
- survives individual source failures with an explicitly partial memo, bounded
  retry/backoff, and a short local cache whose original retrieval time is kept;
- redacts credentials/token-like RPC paths and queries from errors and sources;
- prints limitations instead of pretending the memo is complete due diligence.

The caution score is a transparent rule set, not a fraud probability and not
financial advice.

## Quick start (no API key required)

Requirements: Python 3.10+. There are no third-party dependencies.

```bash
git clone https://github.com/achdhaw/long-tail-coingecko-agent.git
cd long-tail-coingecko-agent
./scripts/demo.sh usd-coin
```

Or run the module directly:

```bash
PYTHONPATH=src python3 -m longtail_agent usd-coin
PYTHONPATH=src python3 -m longtail_agent usd-coin --format json
PYTHONPATH=src python3 -m longtail_agent solana
PYTHONPATH=src python3 -m longtail_agent USDC
PYTHONPATH=src python3 -m longtail_agent EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v
```

Ticker resolution uses CoinGecko `/search`; if a ticker is ambiguous, the memo
chooses the highest market-cap-ranked exact-symbol match and explicitly lists
alternatives. Mint resolution uses CoinGecko's Solana contract lookup, then
GeckoTerminal `coingecko_coin_id` as a fallback.

Optional install:

```bash
python3 -m pip install -e .
longtail-agent usd-coin --output memo.md
```

CoinGecko's keyless public API is intended for prototyping and is
rate-limited (about 5 calls/minute per IP, dynamic). If you receive HTTP 429,
wait and retry. A live example captured from the public endpoints is in
[`examples/live-demo-output.md`](examples/live-demo-output.md); regenerate it
before recording the submission video so the timestamps are fresh.

## Using the hackathon Analyst key

Registered Long Tail builders can claim complimentary CoinGecko Analyst access
through the official listing. Keep the key local:

```bash
cp .env.example .env
# edit .env locally; the app loads it automatically (shell exports win):
PYTHONPATH=src python3 -m longtail_agent usd-coin
```

The code also accepts `COINGECKO_DEMO_API_KEY` for a Demo key. Keys are sent
only as request headers, are never printed, and must never be committed. The
repository contains only `.env.example` with blank values.

## How CoinGecko API is used

CoinGecko data is the core of the product, not decoration:

| Endpoint | What the agent uses it for |
|---|---|
| `GET /coins/markets` | Price, market cap, FDV, 24h volume, 24h/7d/30d change, circulating/total supply, ATH distance, last-updated time |
| `GET /coins/{id}` | Categories and platform addresses, including the Solana mint |
| `GET /search` | Ticker-to-coin-ID resolution with ambiguity disclosure |
| `GET /coins/solana/contract/{mint}` | Solana mint-to-coin-ID resolution |
| GeckoTerminal `GET /networks/solana/tokens/{address}?include=top_pools` | Solana DEX price, token reserve, 24h DEX volume, normalized supply, top pools |

Keyless base URLs follow CoinGecko's public API documentation:
`https://api.coingecko.com/api/v3` and
`https://api.geckoterminal.com/api/v2`. With a pro/Analyst key, CoinGecko
calls switch to `https://pro-api.coingecko.com/api/v3`.

Attribution: generated memos state “Data by CoinGecko / GeckoTerminal” and
link each source URL. Follow CoinGecko's attribution guide for any public UI
or video frame that displays the data.

## How Solana is used

Solana integration is meaningful but deliberately read-only:

- the mint is resolved from CoinGecko `platforms.solana`, or supplied with
  `--mint`;
- `getAccountInfo` with `jsonParsed` reads the parsed mint account:
  mint authority, freeze authority, decimals, initialization, owner program;
- `getTokenSupply` reads finalized supply;
- both calls use `finalized` commitment and the memo records the slots;
- GeckoTerminal adds Solana DEX pool context for the same mint.

No wallet connection, signing, payment, program invocation, or fund movement
is implemented. That is an intentional safety choice for a research agent.

## Agent rules

The deterministic agent adds caution points for:

- 24h volume / market cap below 2% (more below 0.5%);
- FDV / market cap above 1.5x (more above 3x);
- circulating supply below 50% of reported total supply;
- absolute 24h or 7d moves of at least 10% (more at 20%);
- mint authority still set;
- freeze authority still set;
- GeckoTerminal total reserve below $1M (more below $100k);
- GeckoTerminal normalized supply differing from Solana RPC supply by >0.1%;
- top-pool reserves contradicting token total reserve, reserve concentration,
  reserve/turnover extremes, and CoinGecko-vs-DEX price deviation;
- missing market, FDV, supply, change, DEX, or Solana fields;
- no Solana mint verified.

Verdicts are review triage only:

- `0-29`: no major flag from these rules;
- `30-54`: review before action;
- `55-100`: high review priority.

## Repository layout

```text
.
├── README.md
├── .env.example
├── pyproject.toml
├── src/longtail_agent/
│   ├── agent.py        # data clients, rules, memo renderer
│   ├── cli.py          # command-line interface
│   └── __main__.py
├── scripts/demo.sh
├── examples/live-demo-output.md
├── docs/
│   ├── assets/
│   │   ├── architecture.svg
│   │   ├── 01-demo-command-memo.png
│   │   ├── 02-solana-geckoterminal.png
│   │   ├── 03-unit-tests.png
│   │   └── demo-video.mp4
│   ├── demo-script.md
│   └── submission-checklist.md
└── tests/test_agent.py
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Tests use clearly labelled synthetic fixtures for rule logic only. They are
not market data and are never presented as example output.

## Built during the hackathon

This prototype was built as a new, narrow project during the Long Tail build
window. It is not a reskin of the Builder Kit recipe: the product surface is a
source-grounded due-diligence memo with CoinGecko/GeckoTerminal/Solana RPC
cross-checks and explicit limitations.

## Limitations and next steps

- Holder concentration, audit status, team identity, unlocks, and offchain
  liabilities are not verified yet.
- Keyless mode can hit shared-IP rate limits; retries/backoff/cache reduce
  fragility, but submission recording should use the claimed Analyst key
  locally or a fresh keyless run. Use `--no-cache` for a fresh capture.
- There is no public UI yet. The repository includes real terminal
  screenshots and a 46 second demo video.
- Future work: same-category comparables, holder concentration from an
  approved data source, scheduled monitoring, and a small web UI. None of
  those should add trading or fund movement without a separate safety review.

## Official references

- Long Tail AI Agents listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
- CoinGecko keyless public API: https://docs.coingecko.com/docs/keyless-public-api
- Solana RPC HTTP methods: https://solana.com/developers/docs/rpc/http
- Solana public RPC endpoints: https://solana.com/rpc

## License

MIT. See [LICENSE](LICENSE).

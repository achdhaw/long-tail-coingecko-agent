# Token due-diligence memo — USDC (USDC)

Generated: `2026-12-10T08:45:54Z`  
Input: `USDC` → CoinGecko ID: `usd-coin` (Ticker USDC via CoinGecko search)  
Verdict: **REVIEW BEFORE ACTION — material questions remain**  
Caution score: **53/100** (higher = more review needed)  
Data completeness: **100%** (weighted source/field coverage; missing data adds caution)

> Data by CoinGecko / GeckoTerminal. Solana state read via public JSON-RPC. This is not financial advice.

## Market snapshot (CoinGecko)

- Price: $0.999813
- Market cap: $69,884,245,699.00 (rank 4)
- Fully diluted valuation: $69,966,731,296.00
- 24h volume: $17,399,977,202.00
- 24h change: +0.01%
- 7d change: +0.07%
- 30d change: +0.04%
- Circulating / total supply: 69,897,316,970.33 / 69,979,817,995.02
- CoinGecko last updated: `2026-12-10T08:44:51.000Z`

## Categories (CoinGecko metadata)

Stablecoins, USD Stablecoin, Solana Ecosystem, Avalanche Ecosystem, Polygon Ecosystem, Near Protocol Ecosystem, Arbitrum Ecosystem, Celo Ecosystem, Ethereum Ecosystem, XDC Ecosystem, Cronos Ecosystem, Algorand Ecosystem

## Solana read-only check

- Mint: `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`
- Parsed type / program: `mint` / `spl-token`
- Owner program: `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`
- Decimals: 6
- Supply (RPC): 8462177755.610366 (raw `8462177755610366`)
- Mint authority: `BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG`
- Freeze authority: `7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar`
- Finalized slots: account `479737312`, supply `479737314`

## GeckoTerminal Solana DEX snapshot

- Token price (DEX): $1.004374
- Total reserve: $294,038,614.00
- 24h DEX volume: $593,012,233.33
- Normalized total supply: 8533061015.15552
- Top pools returned: 3
  - MONERO / USDC — reserve $5,909,015,162.52, 24h volume $1,281,773.51, address `6nZfZE76wXYCSnRwmpQs1Dvz9QqyYNEzffDRUccHKvQy`
  - MONERO / USDC — reserve $871,957,660.57, 24h volume $5,933,416.86, address `72M2oFKRDEFFNkkRWL24uUtVbECgKeLdaFaaF3VQYKer`
  - STELLAR / USDC — reserve $1,805,853,462.10, 24h volume $1,541,251.60, address `GCiMqrBydhwQgWq2G7JN1nXSqz71A3keEJmXyVmadS6h`

## Evidence ledger (value · unit · source · time · status)

| Metric | Value | Unit | Source | Retrieved | Status |
|---|---:|---|---|---|---|
| Price | 0.999813 | USD/token | CoinGecko market data | 2026-12-10T08:45:55Z | reported |
| Market cap | 69,884,245,699 | USD | CoinGecko market data | 2026-12-10T08:45:55Z | reported |
| Fully diluted valuation | 69,966,731,296 | USD | CoinGecko market data | 2026-12-10T08:45:55Z | reported |
| 24h volume | 17,399,977,202 | USD/24h | CoinGecko market data | 2026-12-10T08:45:55Z | reported |
| DEX reserve | 294,038,614.00454 | USD | GeckoTerminal Solana token + top pools | 2026-12-10T08:45:57Z | reported |
| DEX volume | 593,012,233.332994 | USD/24h | GeckoTerminal Solana token + top pools | 2026-12-10T08:45:57Z | reported |
| Solana supply | 8,462,177,755.610366 | tokens | Solana JSON-RPC getAccountInfo + getTokenSupply | 2026-12-10T08:45:57Z | reported |

## Reviewer action queue

1. Resolve [watch] Mint authority is still set: Mint authority: BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG. Confirm who controls it and under what policy.
2. Resolve [watch] Freeze authority is still set: Freeze authority: 7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar. Confirm the freeze policy.
3. Resolve [caution] Contradictory pool reserve data: Top-pool reserves sum to $8,586,826,285.19 USD and the largest pool reports $5,909,015,162.52 USD, versus token total reserve $294,038,614.00 USD. Treat reserve figures as unreliable until the pool identities/indexing are rechecked.
4. Resolve [watch] Cross-source supply mismatch: GeckoTerminal normalized supply differs from Solana RPC supply by 0.84%; treat the RPC finalized slot as the onchain reference and re-check timing/indexing.

## Agent findings

- **[INFO] Reported turnover is not thin by this rule.** 24h volume / market cap is 24.90%. _Source: CoinGecko /coins/markets._
- **[INFO] FDV gap is contained by this rule.** FDV / market cap is 1.00x. _Source: CoinGecko /coins/markets._
- **[INFO] Most reported total supply is circulating.** Circulating / total supply is 99.88%. _Source: CoinGecko /coins/markets._
- **[INFO] Distance from reported ATH.** CoinGecko reports -4.18% versus ATH; this is context, not a valuation. _Source: CoinGecko /coins/markets._
- **[WATCH] Mint authority is still set.** Mint authority: BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG. Confirm who controls it and under what policy. _Source: Solana RPC getAccountInfo._
- **[WATCH] Freeze authority is still set.** Freeze authority: 7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar. Confirm the freeze policy. _Source: Solana RPC getAccountInfo._
- **[CAUTION] Contradictory pool reserve data.** Top-pool reserves sum to $8,586,826,285.19 USD and the largest pool reports $5,909,015,162.52 USD, versus token total reserve $294,038,614.00 USD. Treat reserve figures as unreliable until the pool identities/indexing are rechecked. _Source: GeckoTerminal Solana token + top pools._
- **[WATCH] Cross-source supply mismatch.** GeckoTerminal normalized supply differs from Solana RPC supply by 0.84%; treat the RPC finalized slot as the onchain reference and re-check timing/indexing. _Source: GeckoTerminal vs Solana RPC getTokenSupply._

## Sources

- [CoinGecko search resolver](https://api.coingecko.com/api/v3/search?query=USDC) — retrieved `2026-12-10T08:45:54Z`. Resolved input 'USDC'.
- [CoinGecko market data](https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=usd-coin&price_change_percentage=24h%2C7d%2C30d) — retrieved `2026-12-10T08:45:55Z`. Access mode: keyless; attribution required.
- [CoinGecko coin metadata](https://api.coingecko.com/api/v3/coins/usd-coin?localization=false&tickers=false&market_data=false&community_data=false&developer_data=false&sparkline=false) — retrieved `2026-12-10T08:45:56Z`. Used for categories and Solana platform address.
- [Solana JSON-RPC getAccountInfo + getTokenSupply](https://api.mainnet-beta.solana.com) — retrieved `2026-12-10T08:45:57Z`. Finalized commitment; mint EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v.
- [GeckoTerminal Solana token + top pools](https://api.geckoterminal.com/api/v2/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v?include=top_pools) — retrieved `2026-12-10T08:45:57Z`. CoinGecko onchain DEX data; attribution required.

## Limitations

- This memo is research support, not financial advice and not a buy/sell recommendation.
- The caution score is a transparent triage rule set, not a probability of loss or fraud.
- Holder concentration, contract audit status, team identity, unlock schedule, and offchain liabilities are not verified by this prototype.
- CoinGecko keyless access is rate-limited and intended for prototyping; use the hackathon Analyst key locally for submission-grade runs.
- Solana integration is read-only JSON-RPC. No wallet is connected and no transaction is signed or sent.
- Ticker USDC is ambiguous across 4 CoinGecko assets; chose highest-ranked usd-coin. Alternatives include upsidedowncat-3, fat-cat-bat-rat-wif-hat, upside-down-cat. Re-run with an explicit coin ID to disambiguate.


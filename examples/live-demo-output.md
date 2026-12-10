# Token due-diligence memo - USDC (USDC)

Generated: `2026-12-10T09:09:32Z`  
Input: `usd-coin` → CoinGecko ID: `usd-coin` (CoinGecko coin ID)  
Verdict: **REVIEW BEFORE ACTION - material questions remain**  
Caution score: **53/100** (higher = more review needed)  
Data completeness: **100%** (weighted source/field coverage; missing data adds caution)

> Data by CoinGecko / GeckoTerminal. Solana state read via public JSON-RPC. This is not financial advice.

## Market snapshot (CoinGecko)

- Price: $0.999842
- Market cap: $69,846,562,696.00 (rank 4)
- Fully diluted valuation: $69,907,476,464.00
- 24h volume: $17,373,538,189.00
- 24h change: +0.00%
- 7d change: +0.07%
- 30d change: +0.02%
- Circulating / total supply: 69,857,595,071.94 / 69,918,518,461.19
- CoinGecko last updated: `2026-12-10T09:08:55.000Z`

## Categories (CoinGecko metadata)

Stablecoins, USD Stablecoin, Solana Ecosystem, Avalanche Ecosystem, Polygon Ecosystem, Near Protocol Ecosystem, Arbitrum Ecosystem, Celo Ecosystem, Ethereum Ecosystem, XDC Ecosystem, Cronos Ecosystem, Algorand Ecosystem

## Solana read-only check

- Mint: `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`
- Parsed type / program: `mint` / `spl-token`
- Owner program: `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`
- Decimals: 6
- Supply (RPC): 8430331205.693421 (raw `8430331205693421`)
- Mint authority: `BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG`
- Freeze authority: `7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar`
- Finalized slots: account `479743931`, supply `479743934`

## GeckoTerminal Solana DEX snapshot

- Token price (DEX): $1.00265
- Total reserve: $293,370,018.54
- 24h DEX volume: $595,032,154.53
- Normalized total supply: 8450429185.22178
- Top pools returned: 3
  - MONERO / USDC - reserve $5,928,412,880.73, 24h volume $1,281,771.93, address `6nZfZE76wXYCSnRwmpQs1Dvz9QqyYNEzffDRUccHKvQy`
  - MONERO / USDC - reserve $868,820,435.90, 24h volume $5,933,410.08, address `72M2oFKRDEFFNkkRWL24uUtVbECgKeLdaFaaF3VQYKer`
  - STELLAR / USDC - reserve $1,799,356,164.93, 24h volume $1,541,245.67, address `GCiMqrBydhwQgWq2G7JN1nXSqz71A3keEJmXyVmadS6h`

## Evidence ledger (value · unit · source · time · status)

| Metric | Value | Unit | Source | Retrieved | Status |
|---|---:|---|---|---|---|
| Price | 0.999842 | USD/token | CoinGecko market data | 2026-12-10T09:09:33Z | reported |
| Market cap | 69,846,562,696 | USD | CoinGecko market data | 2026-12-10T09:09:33Z | reported |
| Fully diluted valuation | 69,907,476,464 | USD | CoinGecko market data | 2026-12-10T09:09:33Z | reported |
| 24h volume | 17,373,538,189 | USD/24h | CoinGecko market data | 2026-12-10T09:09:33Z | reported |
| DEX reserve | 293,370,018.536196 | USD | GeckoTerminal Solana token + top pools | 2026-12-10T09:09:35Z | reported |
| DEX volume | 595,032,154.525268 | USD/24h | GeckoTerminal Solana token + top pools | 2026-12-10T09:09:35Z | reported |
| Solana supply | 8,430,331,205.693421 | tokens | Solana JSON-RPC getAccountInfo + getTokenSupply | 2026-12-10T09:09:34Z | reported |

## Reviewer action queue

1. Resolve [watch] Mint authority is still set: Mint authority: BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG. Confirm who controls it and under what policy.
2. Resolve [watch] Freeze authority is still set: Freeze authority: 7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar. Confirm the freeze policy.
3. Resolve [caution] Contradictory pool reserve data: Top-pool reserves sum to $8,596,589,481.56 USD and the largest pool reports $5,928,412,880.73 USD, versus token total reserve $293,370,018.54 USD. Treat reserve figures as unreliable until the pool identities/indexing are rechecked.
4. Resolve [watch] Cross-source supply mismatch: GeckoTerminal normalized supply differs from Solana RPC supply by 0.24%; treat the RPC finalized slot as the onchain reference and re-check timing/indexing.

## Agent findings

- **[INFO] Reported turnover is not thin by this rule.** 24h volume / market cap is 24.87%. _Source: CoinGecko /coins/markets._
- **[INFO] FDV gap is contained by this rule.** FDV / market cap is 1.00x. _Source: CoinGecko /coins/markets._
- **[INFO] Most reported total supply is circulating.** Circulating / total supply is 99.91%. _Source: CoinGecko /coins/markets._
- **[INFO] Distance from reported ATH.** CoinGecko reports -4.18% versus ATH; this is context, not a valuation. _Source: CoinGecko /coins/markets._
- **[WATCH] Mint authority is still set.** Mint authority: BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG. Confirm who controls it and under what policy. _Source: Solana RPC getAccountInfo._
- **[WATCH] Freeze authority is still set.** Freeze authority: 7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar. Confirm the freeze policy. _Source: Solana RPC getAccountInfo._
- **[CAUTION] Contradictory pool reserve data.** Top-pool reserves sum to $8,596,589,481.56 USD and the largest pool reports $5,928,412,880.73 USD, versus token total reserve $293,370,018.54 USD. Treat reserve figures as unreliable until the pool identities/indexing are rechecked. _Source: GeckoTerminal Solana token + top pools._
- **[WATCH] Cross-source supply mismatch.** GeckoTerminal normalized supply differs from Solana RPC supply by 0.24%; treat the RPC finalized slot as the onchain reference and re-check timing/indexing. _Source: GeckoTerminal vs Solana RPC getTokenSupply._

## Sources

- [CoinGecko market data](https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=usd-coin&price_change_percentage=24h%2C7d%2C30d) - retrieved `2026-12-10T09:09:33Z`. Access mode: keyless; attribution required.
- [CoinGecko coin metadata](https://api.coingecko.com/api/v3/coins/usd-coin?localization=false&tickers=false&market_data=false&community_data=false&developer_data=false&sparkline=false) - retrieved `2026-12-10T09:09:34Z`. Used for categories and Solana platform address.
- [Solana JSON-RPC getAccountInfo + getTokenSupply](https://api.mainnet-beta.solana.com) - retrieved `2026-12-10T09:09:34Z`. Finalized commitment; mint EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v.
- [GeckoTerminal Solana token + top pools](https://api.geckoterminal.com/api/v2/networks/solana/tokens/EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v?include=top_pools) - retrieved `2026-12-10T09:09:35Z`. CoinGecko onchain DEX data; attribution required.

## Limitations

- This memo is research support, not financial advice and not a buy/sell recommendation.
- The caution score is a transparent triage rule set, not a probability of loss or fraud.
- Holder concentration, contract audit status, team identity, unlock schedule, and offchain liabilities are not verified by this prototype.
- CoinGecko keyless access is rate-limited and intended for prototyping; use the hackathon Analyst key locally for submission-grade runs.
- Solana integration is read-only JSON-RPC. No wallet is connected and no transaction is signed or sent.


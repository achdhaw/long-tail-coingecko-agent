# Long Tail submission checklist

Status at prototype handoff: **local only. Not submitted. GitHub not published.**

## Official requirements to satisfy before submitting

- [ ] Claim complimentary CoinGecko Analyst access through the official
      Superteam listing before **12 Dec 2026, 23:59 UTC** if still eligible.
      Use an experiment/project account chosen by the user; do not use a
      personal account without explicit user direction.
- [ ] Put the Analyst key only in a local `.env`/shell environment. Verify
      `git status` and the public repo contain no real key.
- [ ] Publish this repository as a **public GitHub repo** only after explicit
      user approval for that publication.
- [ ] Regenerate `examples/live-demo-output.md` with a fresh run.
- [ ] Add 2–4 real screenshots or GIFs to the README (terminal run, memo
      findings, Solana section, tests). Do not fabricate screenshots.
- [ ] Record a demo video of **up to 3 minutes** using
      `docs/demo-script.md`; make it viewable by anyone with the link.
- [ ] Confirm the README still contains setup steps, `.env.example`,
      “How CoinGecko API is used”, “How Solana is used”, screenshots/GIFs,
      and what was built during the hackathon.
- [ ] Attribute CoinGecko/GeckoTerminal data wherever shown, including video
      frames, following CoinGecko's attribution guide.
- [ ] Submit through the official AI Agents track listing before the
      deadline shown there. The listing text read during prototyping did not
      show the submission clock in the page body; re-check the live listing
      and hackathon page before relying on any deadline time.
- [ ] In the submission form, describe CoinGecko as the core market/metadata
      and onchain DEX source, and Solana as read-only mint/supply verification
      plus DEX pool context. Do not claim trading, wallet, or payment features
      that are not implemented.

## Prize honesty

The official listing states USDC only for 1st–3rd place: 3,000 / 2,000 /
1,250 USDC, plus API plans. Treat all of it as **potential**, not income,
until Superteam actually pays and the funds are received/withdrawable.

## Safety checks

- [ ] No personal account, wallet, seed phrase, KYC document, or bank detail
      in the repo, video, or submission.
- [ ] No fabricated metrics, screenshots, users, revenue, or backtests.
- [ ] No trading/fund movement added without a separate explicit decision.

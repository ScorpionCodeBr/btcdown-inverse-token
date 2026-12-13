# Adversarial review — BTCDOWN Inverse (DOWN)

**Date:** 2026-12-09
**Reviewer role:** adversarial — this review tries to break the project, not to praise it.
**Base verified this date:** `forge test` 130 passed, 0 failed, 1 skipped (131 total; 132 with Arbitrum RPC); `python3 simulation/simulate.py` runs clean, reference-example asserts pass, `results.csv` regenerated. External fee/funding/volatility figures were re-checked against public sources on this date (see §7); where the project's numbers differ from the live figures, the live figures are cited.
**Scope:** `WHITEPAPER.md`, `README.md`, `docs/ARCHITECTURE.md`, `docs/ECONOMICS.md`, `docs/RISKS.md`, `docs/ROADMAP.md`, `RELATORIO_VIABILIDADE.md`, `contracts/BTCDownVault.sol`, `contracts/ChainlinkOracle.sol`, `contracts/adapters/GMXAdapter.sol`, `contracts/adapters/MockPerpAdapter.sol`, `simulation/simulate.py` (13 scenarios).

## Verdict

The mathematics is correct and the mock is a solid educational skeleton — the internal audit and the viability report were right about that, and this review re-verified it independently. But as a design for real money, BTCDOWN is not viable in its current form, and the viability report's verdict is, if anything, **too kind**: the GMX bleed is worse than reported (current GMX fees are 0.05–0.07% per side, not 0.04–0.06%, so full daily settlement costs about −52% to −64% of NAV/year, before borrow fees), the funding baseline that is supposed to pay for everything is a stale 2025 number that has already halved in 2026, and — worst of all — the token's central safety claim is wrong by a factor of two: **the short is liquidated at roughly a +50% BTC move in one period, not at the +100% the whitepaper, the simulation, and the README all state.** Scenario 5 (+60% a day for two days, "NAV falls 84%") would in reality liquidate the short on day one and take the vault to approximately zero. The out-of-box package (USDC collateral + batching + Hyperliquid maker + reconciliation) is the only credible path forward, but its headline number (−1.55%/year) requires weekly entry/exit while the text promises daily batching, and it abandons the "BTC-backed" identity the whole project is named for. Nothing here is fixable by a patch: the fixes are a redesign of settlement, a real adapter, a real second oracle, and a fee model that can pay for time-based costs.

---

## Critical findings

### C1. The liquidation boundary is +50% per period, not +100% — the core safety story is wrong by 2x

**Where:** `WHITEPAPER.md` §4–§5 and §7 (scenario 5), `docs/ECONOMICS.md`, `docs/RISKS.md` §1, `simulation/simulate.py` scenario 6, `README.md` ("A 100% rise in one period without rebalancing zeroes the NAV").

**The error.** The NAV formula `NAV(P) = NAV0 · (2 − P/P0)` zeroes at `P = 2·P0`, and the whole document set treats +100% in a period as the death threshold. But the short's loss is `2 × (P−P0)/P0 × NAV`: at a +50% move the short has lost 100% of the NAV — the entire margin is gone. With any maintenance margin at all, liquidation happens before that, around +45–49%. The vault's own mock admits this in a comment (`MockPerpAdapter.sol`: "beyond 2x the reference price the short's loss would exceed the entire collateral — on a real perp the position would have been liquidated before"), and then the test suite proceeds as if it did not matter.

**Consequences, worked through.**

- Scenario 5 (BTC +60% a day for 2 days, claimed NAV −84% to US$ 14,400) is fiction on a real perp: on day one the short loses 120% of the NAV and is liquidated. The vault does not lose 84% over two days; it loses approximately everything on day one.
- Scenario 6 (+100% in one day → NAV zero) describes the mock's linear formula, not a real liquidation. The real event happens at half that move, and it is executed by the venue, not by the vault's accounting — with liquidation fees on top.
- The vault has no mechanism to detect or react to a liquidation mid-period. `currentNavUsd()` keeps computing the linear formula until the next operation reads the (now zero) notional; between liquidation and the next operation, the reported NAV is overstated and mints/redeems price against a hedge that no longer exists.
- The rebalancing defence does not save this: rebalancing only helps if the price path stays inside the liquidation boundary *between* rebalances. With daily rebalancing the boundary is +50% in a day; BTC's largest daily gain since 2014 is +25.2% (7 Dec 2017, close-to-close), so a one-day liquidation is unlikely — but a two-day +60% move, which the simulation presents as survivable, is not. With hourly rebalancing the boundary is +50% in an hour, which has never happened — but the keeper is the only thing standing between the vault and that boundary, and the keeper is a single address set by a single owner key (see M10).

**What must change:** restate the death threshold as ~+50% per period (minus maintenance margin) everywhere; add a deleveraging / partial-trim mechanism (Tese 7, currently undecided) or accept the token as a ~+50%-move-away-from-zero instrument; add a liquidation-detection path in the adapter interface (`shortNotionalUsd()` returning 0 must put the vault into a terminal/closed state immediately, not at the next user operation); and re-run every scenario with liquidation at +50%.

### C2. The fee model is structurally insolvent in quiet markets

**Where:** `WHITEPAPER.md` §8, `docs/ECONOMICS.md` ("Fees and funding"), `contracts/BTCDownVault.sol` `setFees`.

**The mismatch.** The only revenue is flow-based: 0.10% on mint and 0.10% on redeem. The dominant cost is time-based: every settlement/rebalance costs 0.06–0.28% of NAV whether anyone trades or not. In a quiet market with no flows, holders pay 100% of the bleed and the vault earns zero. At maker-weekly rates that is −3.1%/year with no offsetting revenue; at taker-daily rates it is −48%/year. The viability report notes this in §4.1 ("num mercado quieto, sem fluxo, os detentores pagam o giro sem nenhuma receita compensando") and then treats Tese 9 (an explicit rebalance fee) as a small follow-up instead of as a precondition for the product existing at all.

**The deeper problem.** The only way the current fee model balances is if new depositors keep arriving: their mint fees pay the rebalance costs of existing holders. That is not a fee model; it is a flow-dependent subsidy. A token whose carrying cost is paid by the next buyer is a fragile design even before the perp costs are counted.

**What must change:** Tese 9 is not optional. Before any testnet, the design needs an explicit, time-based charge on the NAV (or on funding received) that covers the steady-state settlement cost at the chosen frequency — and the simulation must show the token surviving a zero-flow year, not just a high-flow one.

### C3. The GMX bleed is worse than the viability report states, and the borrow fee is entirely unmodelled

**Where:** `RELATORIO_VIABILIDADE.md` §4.1 and §7; `WHITEPAPER.md` §10 item 5; `docs/RISKS.md` §5.

**Re-derived independently.** Full settlement = close (2× notional × fee) + reopen (2× notional × fee) = 4 × fee × NAV per day. The report uses GMX 0.04–0.06% per side → 0.16–0.24%/day → −44.3% to −58.4%/year. Public GMX v2 fee schedules checked this date put the open/close fee at **0.05–0.07%** (0.05% for limit/trigger orders, ~0.07% for market orders). The correct range is therefore 0.20–0.28%/day, i.e. **about −52% to −64% of NAV/year**, before borrow fees. The report understates the GMX bleed by roughly 7–8 percentage points a year.

**The borrow fee.** GMX v2 charges an hourly borrow fee on open positions, scaled by pool utilisation; public guides put it at a few basis points per hour at high utilisation and note that for positions held more than 24 hours it "often exceeds the open/close fee". The viability report lists it as "extra cost, not zero" and then excludes it from every headline number. A borrow fee of even 0.005%/hour on a 2× notional is 0.24%/day on the NAV — the same order as the position fee itself. The headline bleed numbers are therefore a floor, not an estimate.

**What must change:** re-derive §4.1 and §7 with 0.05–0.07% and a borrow-fee range; stop quoting −44% to −58% anywhere; the simulation's cost model needs a `borrow_bps_per_day` term that is actually exercised in a scenario, not left at its 0.0 default.

### C4. The oracle is single-source in practice — "secondary Pyth in production" is false

**Where:** `WHITEPAPER.md` §8 ("Two BTC/USD price sources: primary Chainlink and secondary Pyth in production"), `README.md` ("The second price source (Pyth) already exists"), `docs/ROADMAP.md` Phase 1 ("Second price source (Pyth) … done on 2026-12-07"), `contracts/BTCDownVault.sol` header, `script/Deploy.s.sol`.

**The evidence.** There is no Pyth adapter in the repository. `contracts/` contains `ChainlinkOracle.sol` and no Pyth contract; `contracts/mocks/MockOracle.sol` plays the second source in every test; the deploy script takes `ORACLE_SECONDARY` as an environment address "of the secondary Pyth BTC/USD oracle" — i.e. the deployer is expected to supply something that does not exist in this repo. The vault's two-source design (freshness + 1% divergence) is real code, but the second source it is designed to check against is, today, a mock.

**Why it matters.** The 1% divergence check is the vault's only defence against a wrong price, and it cannot catch **common-mode staleness**: if both feeds lag spot together (or if the "second source" is just another Chainlink-style aggregated feed), a manipulated or lagging spot price that is fresh and within 1% agreement passes — exactly the case Tese 8 is supposed to fix. The whitepaper's §8 and the README present the two-source oracle as a completed fact; it is an interface slot with a TODO behind it.

**What must change:** write the Pyth adapter (or delete the claim); until then, every doc must say the oracle is single-source Chainlink with a second-source interface. Tese 8 moves from "improvement" to "precondition for testnet".

---

## Major findings

### M1. The circuit breaker is bypassable by a dust redemption and nearly dead code when the keeper is live

**Where:** `contracts/BTCDownVault.sol` `deposit`, `redeem`, `_settle`, `rebalanceNeeded`, `circuitBreakerActive`; `WHITEPAPER.md` §11.

**The mechanism.** The breaker blocks deposits while the price is >15% from `referencePrice`. But `_settle()` — called at the start of **every** deposit *and* redemption — resets `referencePrice` to the current price. So any redemption, however small, clears the breaker: an attacker holding any DOWN can redeem dust and then deposit at the "blocked" price. And when the keeper is live, `rebalanceNeeded()` fires at a >5% deviation, so the reference is reset at 5% moves and the price can essentially never reach 15% from the reference at all. The breaker can only trip in the narrow state "keeper dead AND no user operations AND price moved >15%" — and in exactly that state, one dust redemption defeats it.

**The honest reading.** The breaker does not protect against a manipulated price, because a price that passes the oracle (Chainlink + second source agreeing within 1%) is already a deep oracle compromise, not a flash move. And it blocks deposits precisely when the token is most attractive — after a >15% fall, i.e. when buyers want in — while leaving redemptions open. It is a one-way door that mostly inconveniences legitimate buyers.

**What must change:** either give the breaker teeth (a time-based lock that no user operation can clear, e.g. deposits blocked for N hours after a >15% move, cleared only by a keeper/owner rebalance) or delete it and say so. As written it is security theatre that the docs present as a protection.

### M2. Tese 5's funding baseline is stale, and the "structural floor" argument is wrong

**Where:** `RELATORIO_VIABILIDADE.md` §5, Tese 5, and §6.

**What the data actually says.** The report's funding figures check out for the years cited: Hyperliquid BTC funding averaged 24.1–24.2%/year on notional in 2024 (→ +48.4% of NAV/year at 2× notional) and 10.6%/year in 2025 (→ +21.2% of NAV/year). Both were re-verified against independent public calculations this date. But the trend is the attack: **2026 to late November averaged 5.6%/year on notional (≈ +11.2% of NAV/year), with 20.1% of hours negative** — and the most recent 12-month window (Oct 2025–Oct 2026) put BTC funding at 5.81% on notional. The report's baseline of +3 bps/day (+21.9% of NAV/year) is a 2025 number presented as the going rate; the current run-rate is roughly half of it, and falling.

**The "structural floor" is not a floor.** Tese 5 argues the 0.01%/8h interest component (≈10.95%/year simple on notional) is "structurally in favour of the short". It is not. Hyperliquid's funding formula is `F = premium + clamp(interest − premium, −0.05%, +0.05%)` per 8h: when the premium is sufficiently negative, funding goes below the interest component and can go deeply negative (the hourly rate is capped at 0.5%, i.e. −4,380%/year annualised in the extreme). The 2026 average of 5.6% — *below* the 10.95% interest component — proves empirically that the component is not a floor.

**The combined account halves.** The report's headline combination (maker-weekly −3.1% + funding +21.9% = +0.051% of NAV/day before decay) becomes, at the 2026 run-rate, roughly +11.2% − 3.1% = +8.1%/year before decay — still positive, but the margin is far thinner, and in a year like 2026 the funding leg can spend a fifth of its hours *charging* the short instead of paying it. A thesis that needs funding to pay the bills must be sized on the current regime, not on the best two years of the series.

**What must change:** re-base Tese 5 on 2026 data with a stated funding assumption and a downside case (funding at 0% and at −5%/year on notional); drop the "structural floor" language; add the funding-regime monitor the tese already promises, with a pre-committed trigger (e.g. 30-day average funding below zero → reduce exposure or change venue), not a vague intention.

### M3. The volatility-decay headline uses a volatility regime ~3–10× real BTC

**Where:** `simulation/simulate.py` scenario 3; `WHITEPAPER.md` §7; `docs/ECONOMICS.md`; `RELATORIO_VIABILIDADE.md` §6 ("1 mês de mercado parado custa −24,1%").

**Recomputed independently with the project's own model.** Alternating ±σ swings returning to the same price, 10 days:

| Daily swing σ | 10-day NAV change | Annualised (flat market) |
|---|---|---|
| ±10% (scenario 3) | −8.77% | ≈ −96% |
| ±5% | −2.36% | ≈ −58% |
| ±3% (realistic) | −0.87% | ≈ −27% |
| ±1% (recent median) | −0.10% | ≈ −3.5% |

Real BTC's median daily move in the last 90 days was ~0.8%, and its typical daily range ~2.4%; daily closes of ±10% have not occurred at all in that window. The −8.77%/10 days figure is a legitimate stress scenario, but the report's §6 presents "1 month sideways costs −24.1%" as a general property of the token. At realistic volatility the decay is roughly an order of magnitude smaller — still a real cost (≈ −27%/year in a flat market at σ=3%), but the headline numbers overstate the typical case by ~10× while the funding baseline (M2) overstates the typical income by ~2×. The report is pessimistic about decay and optimistic about funding at the same time, which happens to flatter the combined account.

**What must change:** publish the decay as a function of realised volatility (a small table like the one above), not as a single scenario number; the simulation should include a realistic-volatility sideways scenario (σ≈3%) alongside the ±10% stress case.

### M4. Maker execution fails exactly when it matters most

**Where:** `RELATORIO_VIABILIDADE.md` §5, Tese 3, and §10.

**The problem.** The corrected design's cheapness depends on maker orders (0.015% per side vs 0.045% taker). But a limit order only fills when the price comes to it. In a gap move — the price jumping 10% in minutes — there is no maker fill at all, and the vault stays mis-hedged through exactly the move that threatens it (see C1). Maker execution also carries adverse selection: your limit fills when the market moves through your price, which for a hedge adjustment is tolerable, but for an urgent rebalance after a jump it means the hedge is bought late or not at all. The report acknowledges this ("a ordem maker pode não executar — o que exige a Tese 4") and then proceeds to price the combined package as if maker fills were certain.

**What must change:** the execution policy needs a fallback with a stated cost: maker first, taker after N minutes or X% further movement, with the taker fallback priced into the annual drag. A design whose cheap case assumes perfect maker fills and whose expensive case is "the vault dies" has not priced its own risk.

### M5. Lazy settlement (Tese 1) transforms the cost — it does not eliminate it

**Where:** `RELATORIO_VIABILIDADE.md` §5, Tese 1.

**The credit first.** The arithmetic is right: charging settlement fees only on the fraction that actually turns over (2–10% of NAV/day) cuts the drag from −48% to −1%…−6%/year. That is the single most valuable correction in the report.

**The attack.** Three things the tese does not price:

1. **Concentration on redeemers.** With lazy settlement the NAV includes unrealised PnL, but the vault's wBTC balance does not. A large redemption after a big BTC fall still requires realising the short's gain — closing part of the position, paying the fee, and swapping USDC→wBTC — at redemption time. The cost is deferred to the exit, not removed; in a high-redemption environment (a crash, when everyone exits at once) the realised cost approaches full settlement anyway, and it lands on the redeemers.
2. **Mark-price vs oracle divergence.** The NAV would be marked on the perp's mark price while mints/redeems price on the oracle's spot price. Those two prices diverge — especially in volatility — and the gap is a free option for anyone who can mint/redeem against the cheaper one.
3. **It is a redesign, not an adjustment.** `IPerpAdapter` gains unrealised PnL as the source of truth for the NAV, `_settle` becomes partial settlement by necessity, and the accounting that 130 tests currently verify (NAV = wBTC balance) is replaced by accounting no test covers yet. The report says "esforço médio"; for a vault whose entire safety case is "the balance tracks the NAV", it is a rewrite of the invariant.

**What must change:** quantify the redemption-concentration case (e.g. 50% of NAV redeemed in one day after a −30% BTC move: what is the realised cost, and who pays it?); specify the mark-price/oracle reconciliation rule before adopting Tese 1.

### M6. The out-of-box package's headline number requires weekly batching; the text promises daily batching

**Where:** `RELATORIO_VIABILIDADE.md` §10, Teses 11–12, and §6.

**The inconsistency.** Tese 12 says mint and redemption happen "uma vez por dia, em lote". The package's headline cost of −1.55%/year is the *weekly* maker settlement at USDC 1× notional: 0.03% per settlement × 52 weeks. Daily batching at the same fee is 0.03% × 365 = **−10.4%/year** — nearly 7× the headline. The −1.55% figure requires users to wait up to a week to enter or exit, which for a "short-term directional instrument" is a large product cost that the report never states as a requirement. The §6 table, meanwhile, lists the corrected design as "−1% to −6% (giro) + −3.1% (rebalanço maker semanal)" — a different decomposition again — so the report carries three different cost accounts for the same corrected design without reconciling them.

**The USDC trade, honestly priced.** Tese 11's arithmetic checks out: the NAV formula is identical with USDC collateral (`NAV(P) = NAV0·(2 − P/P0)`), all perp costs halve, and the swap problem moves. But the price is larger than stated:

- The "BTC-backed" identity dies: the vault holds USDC, not BTC. The whitepaper's §1 ("DOWN is backed by bitcoin") becomes false, and the project's name and disclaimer lose their anchor.
- **USDC depeg risk replaces wBTC custody risk.** USDC traded at $0.87 in March 2023; a 13% depeg would cut the NAV 13% regardless of what BTC does. That is a new risk, not an eliminated one.
- **The swap moves to redemption, it does not disappear.** Redemption in BTC now requires the vault to market-buy wBTC with USDC at exit time. In the +159% scenario the vault must buy 7.4× the deposited BTC on the open market, during a crash, when liquidity is thinnest. That cost is unquantified anywhere in the report.
- **A benefit the report misses:** with a 1× short, the liquidation boundary doubles — the position is liquidated near +95–100% per period instead of +50% (see C1). USDC collateral is the only proposal in the report that actually fixes the liquidation-boundary error, and the report does not say so.

**What must change:** pick one batching cadence, state it as a product requirement, and publish the cost for that cadence; add USDC depeg and redemption-swap stress cases; credit Tese 11 with the liquidation-boundary improvement.

### M7. There is no Hyperliquid adapter at all — not even a stub — and "near-synchronous" ignores the bridge

**Where:** `contracts/adapters/` (only `GMXAdapter.sol` — a stub whose functions all revert — and `MockPerpAdapter.sol`); `RELATORIO_VIABILIDADE.md` §5, Tese 14; `docs/ROADMAP.md` Phase 2.

**The gap.** Tese 14 argues the async-execution problem is "a GMX problem, not a perp problem" because Hyperliquid executes market orders in ~1 second. But there is no Hyperliquid adapter in the repo — not a stub, not an interface, nothing. The venue choice that the whole corrected design depends on (Tese 5: "Hyperliquid primeiro") has zero code behind it. And the "one block" claim ignores that the vault lives on Arbitrum while Hyperliquid is its own L1: getting margin there requires a bridge, the bridge is a new trust and latency surface, and Hyperliquid's own sequencer is centralised — a risk the report mentions in one sentence and never prices.

**What must change:** the venue decision cannot be taken on fee/funding tables alone. Before Phase 2, the design needs a bridging and custody architecture for the Hyperliquid margin account, a stated fallback if the bridge or the sequencer halts, and at least a stub adapter so the interface can be reviewed.

### M8. Funding is modelled as path-independent; real funding is correlated with the price path

**Where:** `simulation/simulate.py` scenarios 7, 12–13; `RELATORIO_VIABILIDADE.md` §5, Tese 5.

**The error.** The simulation charges funding as a constant ±bps/day regardless of what BTC does. Real funding is mechanically linked to the perp–spot premium, which is linked to market direction: in a sharp rally the perp trades above spot, funding goes positive and the short *receives* while it is losing; in a crash the perp trades below spot, funding goes negative and the short *pays* while it is winning. Funding is therefore a partial hedge of the directional PnL — it dampens both gains and losses. Constant-funding scenarios overstate the short's gains in crashes (scenario 12's +3 bps/day during a sideways market is fine; the same +3 bps/day during a −10%/day crash would be wrong in sign and size) and understate its resilience in rallies. The report's scenario 7 (−10 bps/day, constant) and scenario 12 (+3 bps/day, constant) are the two tails of a distribution the model assumes is independent of the path.

**What must change:** the simulation needs at least one scenario with funding tied to the price move (e.g. funding bps proportional to the day's BTC return), and the funding baseline must be quoted as a distribution (mean, share of negative hours — 20.1% in 2026) rather than a constant.

### M9. No real-history backtest: 13 deterministic toy paths, zero market evidence

**Where:** `simulation/simulate.py`, `simulation/results.csv`.

**The problem.** Every scenario is a hand-built price path (±10% alternation, −10%/day, +60%/day). There is no run on actual BTC history — no March 2020 crash, no 2021 bull run, no 2022 bear market, no Monte Carlo, no fat tails. The asserts in `simulate.py` check the model against itself (hand-computed values from the same recurrence), which is why they all pass: they verify arithmetic, not the market. A model that has never met a real price series cannot support statements like "viable as a short-term directional instrument" — viability is an empirical claim, and there is no empirical test in the repo.

**What must change:** before any testnet decision, run the model (with costs, funding, and the +50% liquidation boundary from C1) over real daily BTC data for at least 2020–2026, and publish the distribution of outcomes — not three chosen paths.

### M10. Single exit path, single-key owner: "holders can always exit" is false

**Where:** `contracts/BTCDownVault.sol` `pause`, `unpause`, `emergencyCloseAndPause`, `withdrawInsurance`, `setKeeper`, `setFees`, `setLimits`; `WHITEPAPER.md` §11; `docs/RISKS.md` §8.

**The facts.** In the MVP the owner is a single key. That key can: pause the vault — which blocks **redemption even after the short is closed and there is no market risk** (`emergencyCloseAndPause` pauses, and the docs admit holders then "depend on the owner to resume the vault"); withdraw the entire insurance fund "in an emergency" with no timelock, no cap, and no definition of emergency; set fees to zero (removing the only revenue, see C2); set the keeper (or revoke it, leaving only the owner able to rebalance); and lower the NAV cap. The insurance fund has no capitalisation target, no funding source except orphaned fees and voluntary deposits, and — per RISKS §8 — **no function tops up a redemption from it**: it does not actually insure redemptions.

**The exit claim.** The docs repeat that redemptions are "never limited" and "never blocked by the circuit breaker". True — and irrelevant in the states that matter: oracle staleness/divergence (fail-closed, every operation reverts), sequencer downtime (1-hour grace period after recovery), pause, and a NAV that cannot be paid because the wBTC balance is short (redemption reverts, the holder keeps DOWN they cannot sell anywhere else — there is no secondary market, no AMM pool, no listing). DOWN's only exit is the vault, and the vault's exit is gated by one key and two oracles.

**What must change:** multisig + timelock before testnet (already planned, but it is a precondition, not a nice-to-have); an unpause path that does not depend on the same key that paused it; a stated insurance-fund capitalisation rule and an actual redemption-backstop function — or delete the word "insurance" from the fund's name.

### M11. The disclaimer is aspirational, not mechanical

**Where:** `README.md`, `WHITEPAPER.md` §1 ("we use the falls to increase our bitcoin stock").

**The gap.** Nothing in the vault buys BTC on the dip. Redemption returns BTC, and the holder must then decide — manually, with perfect timing — to hold it through the recovery. The mechanism that would actually implement the disclaimer (Tese 10, the "accumulator" wrapper) does not exist. Meanwhile the token's own mechanics punish exactly the behaviour the disclaimer describes: a holder who buys DOWN in a fall and holds it through a sideways recovery loses value to decay (M3), and a holder who waits for the bottom and is early loses to the next leg down. "Use the falls to increase your BTC stock" is a trading strategy the holder must execute themselves, with a token that decays while they wait. The disclaimer is honest about intent and silent about the fact that the product does not implement it.

**What must change:** either build Tese 10 or reword the disclaimer to what the token actually is: a short-term directional short with decay, no automatic dip-buying.

---

## Minor findings

### m1. The mock caps losses at the vault balance — so no test can catch C1
`MockPerpAdapter.sol`: the loss withdrawn is "capped at the vault balance", so the mock never leaves the balance negative. The liquidation boundary error is therefore untestable by construction: all 130 tests pass in a world where the short can lose 120% of the NAV and the vault survives. A mock that cannot liquidate cannot validate a design whose main risk is liquidation.

### m2. The NAV is stale between operations
`currentNavUsd()` documents it itself: funding accrued since the last operation is not in the NAV until the next operation settles it. A holder reading the DOWN price between operations sees a number that excludes accrued funding. Small in quiet markets, material when funding is large.

### m3. Unlimited wBTC approval to the adapter
The constructor approves the adapter for `type(uint256).max` wBTC. The adapter is immutable and unaudited; if it is buggy or malicious it can drain the vault. The approval should be bounded per settlement or removed in favour of explicit transfers.

### m4. Volume-tier upside ignored (a point in the project's favour)
The report prices Hyperliquid at tier-0 rates (taker 0.045%, maker 0.015%). At real volume the fees fall: maker reaches **0%** above $500M of 14-day volume, taker 0.024–0.030% at the top tiers, plus HYPE staking discounts. A vault doing $20M/day of notional turnover would reach the upper tiers within weeks. The headline −48.2% taker bleed is the worst case for a small vault; the report never credits the tier effect.

### m5. The public repo is stale and the local folder is not a git repo
The viability report itself notes it (§4.7): GitHub shows 40 tests / 5 scenarios while local has 130 / 13. The local folder has no `.git` directory at all. Anyone evaluating the project from the outside sees a less mature project than the one that exists — and the local work has no version-control history to audit.

### m6. Settlement frequency is set by user flow, not by design
`_settle()` runs on every deposit and redemption, so in an active vault the "daily rebalance" cadence is fiction: settlement happens as often as users transact. The keeper schedule only matters in a quiet vault — which is precisely the vault where the fee model is insolvent (C2). The design has no lever that controls how often it pays settlement costs.

### m7. The fee floor is unenforced
`setFees` enforces only the 10 bps ceiling; the 0.05% floor is governance policy. The owner can set fees to zero — a "fee holiday" that removes the vault's only revenue with no constraint. The whitepaper is honest about this; the fee model is not protected by it.

---

## False or overstated claims (checklist)

| Claim | Where | Verdict |
|---|---|---|
| NAV zeroes at +100% in one period | WHITEPAPER §4–§5, README, ECONOMICS | **False on a real perp.** Liquidation at ~+50% (C1). |
| Scenario 5: +60%/day × 2 → NAV −84% | WHITEPAPER §7, simulation scenario 5 | **False on a real perp.** Liquidated on day one (C1). |
| "Secondary Pyth in production" / "second price source already exists" | WHITEPAPER §8, README, ROADMAP | **False.** No Pyth adapter exists; the second source is a mock in tests (C4). |
| GMX full daily settlement −44% to −58%/year | RELATORIO §4.1, §7 | **Understated.** Current fees give ≈ −52% to −64%/year, before borrow fees (C3). |
| Funding baseline +21.9%/year of NAV (Tese 5) | RELATORIO §5, §6 | **Stale.** 2026 run-rate ≈ +11.2%/year; 20% of hours negative (M2). |
| Interest component is "structurally in favour of the short" | RELATORIO §5, Tese 5 | **Wrong.** The clamp lets funding go below it and negative (M2). |
| "1 month sideways costs −24.1%" | RELATORIO §6 | **Misleading as a general claim.** True only at ±10% daily swings; at realistic σ≈3% it is ≈ −2.6%/month (M3). |
| Out-of-box package costs −1.55%/year | RELATORIO §10 | **Conditional.** Requires weekly batching; daily batching (as Tese 12 states) costs −10.4%/year (M6). |
| "Holders can always exit" / redemptions never blocked | WHITEPAPER §11, ROADMAP | **False in the states that matter.** Pause, oracle freeze, and sequencer downtime all block redemption (M10). |
| "Use the falls to increase our bitcoin stock" | README, WHITEPAPER §1 | **Aspirational, not mechanical.** No dip-buying mechanism exists (M11). |
| Circuit breaker protects deposits | WHITEPAPER §11, ROADMAP | **Overstated.** Bypassable by a dust redemption; dead code when the keeper is live (M1). |

## Attacks that succeed

1. **Liquidation-boundary attack (C1).** A +50% BTC move inside one rebalance period kills the vault. No code, test, or scenario defends it; the docs deny it.
2. **Breaker bypass (M1).** One dust redemption clears the circuit breaker. Cost to the attacker: gas.
3. **Oracle single-source (C4).** Compromise or outage of Chainlink (or a common-mode lag) leaves the vault with no second opinion and, on staleness, no exit.
4. **Quiet-market bleed (C2).** Hold the token for a year in a flat market with no flows: the vault pays settlement costs from the NAV with zero fee income. No trade is needed to extract value from holders.
5. **Funding-regime attack (M2).** The corrected design's profitability depends on a funding regime that has already halved; a sustained negative-funding year turns the "funding pays for everything" leg into a second bleed.
6. **Pause-and-hold (M10).** Whoever holds the owner key can freeze all redemptions indefinitely, including after the market risk is gone.

## Attacks that fail (and why)

1. **"The core math is wrong."** It is not. `NAV(P) = NAV0·(2 − P/P0)`, the 2× short, the −1x target, and the reference example (−50% → NAV US$ 135,000, DOWN US$ 150, redemption 3 BTC) were re-verified by hand and by the simulation's own asserts. The formula is correct; the liquidation boundary around it is not.
2. **"The Tese 6 correction is wrong."** It is right, and stronger than stated: spot borrowing cannot reach −1x at any LTV below 200%, and looping does not help — each loop adds equal long and short, so the net stays at +1× the initial capital. Aave wBTC max LTV was re-checked this date at 73–81% (81% read from the contract in November 2026), so the maximum net short via borrowing is ≈ +0.19× long. Tese 6 is correctly discarded as a full replacement.
3. **"The Hyperliquid fee numbers are invented."** They are not: taker 0.045% / maker 0.015% at base tier were confirmed against the live fee schedule this date. The GMX numbers are the ones that are stale (C3).
4. **"The 2024/2025 funding numbers are invented."** They are not: 24.1–24.2% on notional in 2024 and 10.6% in 2025 were confirmed against two independent public calculations. The problem is 2026, not 2024–2025 (M2).
5. **"The USDC-collateral arithmetic is wrong."** It is right: the NAV formula is identical, all perp costs halve, and maker-weekly at 1× notional is indeed −1.55%/year. The problems are the batching cadence (M6) and the identity/depeg costs, not the arithmetic.
6. **"The contract accounting is broken."** It is not, within the mock: 130 tests pass, the settlement-before-mint accounting, the orphan fee/funding sweeps, the terminal-NAV precedence, and the sequencer-uptime check are all implemented and tested. The accounting breaks only where the mock departs from reality (C1, M1, m1).
7. **"Lazy settlement's arithmetic is wrong."** It is right: settling only the turned-over fraction cuts the drag as claimed. The problems are concentration, mark-price divergence, and the redesign cost (M5), not the arithmetic.

## What must change before the thesis is credible

In order — nothing in this list is optional for real money, and items 1–4 are preconditions for a meaningful testnet:

1. **Fix the liquidation boundary (C1).** Restate the death threshold as ~+50% per period everywhere; add deleveraging/partial-trim (Tese 7, decide it) or a liquidation-detection path; re-run all scenarios with liquidation at +50%.
2. **Make the fee model pay for time (C2).** Implement Tese 9 (explicit rebalance fee) and show the token surviving a zero-flow year in simulation.
3. **Fix the oracle (C4).** Write the Pyth adapter (or a genuinely independent second source) and add a TWAP; until then, stop claiming two-source production.
4. **Re-base the economics on current data (C3, M2, M3).** GMX fees at 0.05–0.07% with a borrow-fee range; funding on the 2026 run-rate with a downside case; decay as a function of realised volatility.
5. **Decide the package honestly (M6, M7).** One batching cadence, stated as a product requirement, with the cost for that cadence; a Hyperliquid bridging/custody design; USDC depeg and redemption-swap stress cases.
6. **Make the breaker real or delete it (M1).** A time-based lock no user operation can clear, or nothing.
7. **Decentralise the owner (M10).** Multisig + timelock, an unpause path independent of the pausing key, and a real insurance-fund rule — before testnet, not after.
8. **Backtest on real history (M9).** Real BTC daily data 2020–2026, with costs, funding, and the +50% liquidation boundary, published as a distribution — not thirteen hand-built paths.
9. **Price the execution fallback (M4, M5).** Maker-first with a stated taker fallback and its cost; lazy settlement with a redemption-concentration stress case.
10. **Build Tese 10 or reword the disclaimer (M11).** The product must either buy the dip or stop saying it does.

## Sources checked this date (2026-12-09)

- Hyperliquid fee schedule (base tier, perps): taker 0.045%, maker 0.015%; maker 0% above $500M 14-day volume; taker 0.024–0.030% at top tiers. Confirmed.
- GMX v2 open/close fee: 0.05% (limit/trigger) to ~0.07% (market orders) on majors, plus hourly borrow fee scaled by utilisation. The report's 0.04–0.06% range is stale.
- Hyperliquid BTC funding, public history: 2024 average 24.1–24.2%/year on notional; 2025, 10.6%/year; 2026 to late November, 5.6%/year, 20.1% of hours negative; most recent 12 months (Oct 2025–Oct 2026), 5.81% on notional. Interest component 0.01%/8h = 10.95%/year simple (11.6% compounded); funding formula `F = premium + clamp(interest − premium, −0.05%, +0.05%)` per 8h, paid hourly.
- Aave v3 wBTC: max LTV 73–81% (81% read from the Pool contract, November 2026), liquidation threshold 78–85%.
- BTC daily moves since 2014 (close-to-close): largest gain +25.2% (7 Dec 2017); largest fall −37.2% (12 Mar 2020); median daily move in the last 90 days ≈ 0.8%.
- Test/simulation verification done locally this date: `forge test` 130 passed / 0 failed / 1 skipped; `python3 simulation/simulate.py` reference asserts pass; decay scaling recomputed independently with the project's own `nav_after` (±10% → −8.77%/10d; ±3% → −0.87%/10d; ±1% → −0.10%/10d).

---

## Resumo em português

O veredito é duro, mas preciso: **a matemática está certa e o esqueleto educacional é sólido — mas o desenho, como está, não sobrevive a uma perp real, e o relatório de viabilidade foi até generoso demais.**

Os três achados críticos: **(1)** o ponto de morte do token não é +100% de alta do BTC num período, e sim **cerca de +50%** — é quando o short perde 100% do NAV e é liquidado; o cenário 5 da simulação (+60% ao dia por 2 dias, "NAV cai 84%") liquidaria o short já no primeiro dia. **(2)** o modelo de taxas é insolvente num mercado parado: a receita depende de fluxo (0,10% por operação) e o custo é por tempo (todo rebalanço custa, com ou sem fluxo) — sem fluxo, o detentor paga tudo. **(3)** o sangramento no GMX é pior do que o relatório diz (taxas atuais 0,05–0,07% por lado, não 0,04–0,06%: cerca de −52% a −64% do NAV/ano, antes do borrow fee), e o funding que deveria pagar a conta caiu pela metade em 2026 (média de 5,6%/ano, 20% das horas negativas) — o "piso estrutural" da Tese 5 não existe, porque a fórmula do funding permite valores abaixo do componente de juros e até negativos.

Outros achados importantes: o oráculo é de fonte única na prática (não existe adapter Pyth, apesar de o whitepaper dizer que existe); o circuit breaker é contornável com um resgate mínimo e quase nunca dispara com o keeper ativo; o decaimento de −8,77%/10 dias usa volatilidade 3 a 10 vezes maior que a real; o pacote USDC + lote + maker só custa −1,55%/ano se o lote for **semanal**, mas o texto promete lote **diário** (−10,4%/ano); e o dono de chave única pode congelar todos os resgates indefinidamente.

O que sobreviveu ao ataque: a fórmula do NAV, a correção da Tese 6 (empréstimo spot nunca chega a −1x), os números de taxas da Hyperliquid e de funding de 2024/2025, a aritmética do colateral USDC e da liquidação preguiçosa, e os 130 testes do vault. O caminho crível continua sendo o pacote fora da caixa — mas com lote semanal declarado, identidade "lastreado em BTC" abandonada às claras, e as correções acima antes de qualquer testnet.

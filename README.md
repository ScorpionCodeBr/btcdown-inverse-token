# BTCDOWN Inverse (DOWN)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/ScorpionCodeBr/btcdown-inverse-token)](https://github.com/ScorpionCodeBr/btcdown-inverse-token/stargazers)

🇧🇷 Versão em português: [README.pt-BR.md](README.pt-BR.md)

**Short bitcoin from your own wallet — no exchange account, no margin, no liquidation call at 3 a.m.**

DOWN is an ERC-20 token that targets -1x the weekly return of BTC. You buy it, hold it in self-custody like any crypto, and a vault does the shorting for you. It rises when BTC falls and falls when BTC rises. In the adopted design (below) it is backed by USDC in a vault holding a 1x perpetual short, rebalanced in a weekly batch; redemption pays the stablecoin by default, with an opt-in exit swap to BTC.

> **Status: educational MVP, not audited. Do not deploy on mainnet and do not use real money.**
>
> **Measured on real history (2020-2026, settled funding, all NAV-scaling costs — [docs/REAL_HISTORY.md](docs/REAL_HISTORY.md)):** in every 26-week window where BTC fell at least 20%, the pure design finished net positive (median +44.7%, worst +2.6%; 2022: +100.7% with BTC -64.7%). Sideways it bleeds (median -11.5% per 26 weeks), in rises it loses heavily (median -41.5%), and buy-and-hold over the full history is -97.7%. It is a tactical fall instrument, never a savings asset. The optional stop-only intelligence saves in rises but can miss a fall — off by default, on purpose.
>
## Approved direction (2026-12-15) — read this first

The project owner approved the credible package on 2026-12-15. This is the
direction Phase 2 implements (the V2 vault, weekly batching and runbook
below). Sections explicitly labelled "legacy" describe the old MVP
(wBTC collateral, 2x short, daily settlement), kept as a tested
educational skeleton and **superseded** as a product design:

- **USDC collateral** (a dollar stablecoin), not BTC collateral. The new
  risk this buys is stated plainly: a depeg hits the collateral itself
  (simulation scenario 25: USDC at $0.87 cuts the NAV by 13% with BTC flat),
  and redemption needs an exit swap back to BTC (scenario 26).
- **1x short target** — an unleveraged -1x exposure: with dollar collateral
  there is no long leg to cancel, so the short is 1x the NAV, not 2x. The
  model's NAV zero moves from about +50% per period (legacy 2x) to +100%;
  a real perp liquidates sooner — about +81% emulated with the 10% cash
  buffer and no top-up (docs/CALIBRATION.md).
- **Weekly batching** of flows and settlement instead of settling on every
  operation.
- **Lazy settlement**: deposits, redemptions and rebalances do not fully
  close and reopen the position; the NAV carries unrealized PnL and accrued
  funding, and only the delta is traded.
- **Maker execution triggered by deviation** (limit orders when the price
  moves past a band), not calendar-driven market orders.
- **Notional reconciliation**: the accounting reads the notional the venue
  actually holds and flags drift against the target — a pending or failed
  adjustment order must never be priced as if it had filled. The legacy
  vault already exposes this check (`targetShortNotionalUsd()` /
  `notionalDriftBps()`); the redesign keeps it against the 1x target.

Superseded where they conflict with the above: BTC (wBTC/tBTC) collateral
with a 2x short, daily full settlement on every operation, calendar/taker
rebalancing, and every thesis or scenario recommendation that assumes those
(the scenarios stay as measured evidence, not as the plan). The venue itself
is still chosen on execution quality — maker fees, funding, async-execution
behaviour, and the margin custody/bridge path — not named here as settled.
No mainnet, no real money: the redesign runs only locally against an
emulated venue (`DeployV2` refuses non-local chains) until a real
adapter, an audit and timelocked governance exist; a public testnet is
a post-v1.0 limit, not a step to take now. The emulated-venue
end-to-end acceptance run is recorded in
[`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md); local operation of the
redesign (deploy script + weekly crank runbook, emulated venue only)
is in [`docs/RUNBOOK_V2.md`](docs/RUNBOOK_V2.md).

> **Disclaimer: we believe in the power of bitcoin.** BTCDOWN is not rooting for BTC to fall — it uses the window of a fall to build cash and buy bitcoin on the dip, as soon as a rise is perceived. In other words: we use the falls to increase our bitcoin stock.

## Quickstart — about 5 minutes (plus Foundry install if needed)

```bash
git clone https://github.com/ScorpionCodeBr/btcdown-inverse-token.git
cd btcdown-inverse-token

# 1. See the math in one screen, no install needed (full 169-scenario
#    evidence run: drop --summary; --help lists the options)
python3 simulation/simulate.py --summary

# 2. Run the test suite (needs Foundry: curl -L https://foundry.paradigm.xyz | bash && foundryup;
#    if `forge` is not found afterwards: export PATH="$HOME/.foundry/bin:$PATH")
forge install --no-git --shallow OpenZeppelin/openzeppelin-contracts@v5.0.2 foundry-rs/forge-std@v1.9.4
forge test

# 3. Use it locally end to end (fresh anvil, emulated venue): deposit,
#    BTC -50%, full redemption — see docs/RUNBOOK_V2.md
bash script/runbook_e2e.sh
```

Expected output: the simulation summary prints the five core outcomes (BTC halves/rises/doubles, volatile sideways, steady fall) in about 20 lines; without `--summary` it prints all 169 scenarios and saves `simulation/results.csv`; the tests report **276 passed, 0 failed, 1 skipped** (the skipped entry is the Arbitrum fork contract — 2 fork tests — which needs `ARBITRUM_RPC_URL`; with it set, 278 passed) (last verified 2026-12-18, Foundry 1.10.1, OpenZeppelin 5.0.2, forge-std 1.9.4).

## What it is

- A tokenized -1x weekly inverse of BTC: hold DOWN, get the opposite of BTC's move over the weekly epoch (plus funding and costs).
- A vault that holds USDC collateral and a perpetual short of 1x the NAV — no long leg to cancel, so net exposure is -1x unleveraged.
- Redemption in the stablecoin by default (burn DOWN, receive your share of NAV), with an opt-in exit swap to BTC; the default payout asset is the stablecoin by council decision (docs/OWNER_DECISIONS.md).
- Open source with no hidden owner and no promise of return.

## What it is not

- **Not a savings product.** In a sideways, volatile market DOWN decays: −8.77% over 10 days in the simulated scenario, even with BTC ending at the same price.
- **Not safe from going to zero.** If BTC rises a lot, DOWN can go to zero. In the adopted 1x design the model's NAV zero is a +100% rise within one weekly epoch, and a real perp would liquidate sooner (about +81% emulated with the 10% cash buffer and no top-up, docs/CALIBRATION.md); the weekly batch and the unpaid 10% deviation crank — if someone cranks — only reset that window, they do not eliminate it. (The legacy 2x design liquidated at about +50%; that is history, not the current design.)
- **Deployable size, emulated venue only.** `BTCDownVaultV2` runtime bytecode measures 10,176 bytes (largest library 16,763), under the EIP-170 limit of 24,576 after the external-library split in `contracts/libraries/` (docs/V1_CHECKLIST.md); local anvil deploys need no size-limit flags (docs/RUNBOOK_V2.md). That is a size statement, not a mainnet readiness claim — see the next bullet.
- **Not audited, not production-ready.** The real perp adapter (GMX/Hyperliquid) is still a stub, the owner is centralized in the MVP, and there is no TWAP: the vault uses the primary oracle's spot price, with 1-hour freshness and a maximum 1% divergence between the two price sources.
- **Not financial advice, and not a bet against bitcoin.** See the disclaimer above.

## Why this matters

| | Short on an exchange | DOWN |
|---|---|---|
| Where the position lives | Exchange account | Your wallet |
| Who can freeze it | The exchange | Nobody can freeze DOWN itself — but the collateral issuer could immobilise the backing (T55) |
| Margin and liquidation | You manage it | The vault manages it |
| Needs an account | Yes | No, just a wallet |
| Transferable | No | Yes, like any token |

You don't need to know how to trade perps to hold a bearish thesis. And you can hold that thesis for weeks or months without trading every day: in a steady fall the token compounds in your favor — BTC −10% a day for 10 days takes the NAV to +159.37% in the simulation. But be honest with yourself: in a sideways, volatile market it has decay, and if BTC rises a lot DOWN can go to zero. It's a bet, not savings — and the bad numbers are in this repo along with the good ones.

## How it works in 1 paragraph

You queue a USDC deposit (or a DOWN redemption) and it settles in the weekly batch at the epoch price; between batches the NAV carries the 1x short's unrealized PnL and accrued funding (lazy settlement), and only the delta is traded, maker-first when the price deviates past the band. The price of DOWN is the vault's NAV divided by the supply. An intelligence layer with council-adopted stop-only thresholds (`adoptedIntelligenceParams()`; shipped disabled and off by default after the real-history evidence above — enabling it is an explicit owner act, never a routine deploy step) would keep full 1x exposure through a fall and stops out on a rising reversal between batches — measured in docs/INTELLIGENCE.md. The legacy BTC-collateral/2x/daily vault below remains as a tested educational skeleton.

## Numerical example (legacy model arithmetic)

The table below is the legacy model's arithmetic, kept because the simulation's reference check uses it; the adopted 1x design has the same NAV path per epoch (NAV0 × (2 − P/P0)) with USDC collateral and weekly epochs. A deposit of 1 BTC at US$ 90,000 mints 900 DOWN at US$ 100 (NAV of US$ 90,000).

| BTC | NAV | DOWN | Redemption |
|---|---|---|---|
| US$ 90,000 | US$ 90,000 | US$ 100 | 1 BTC |
| US$ 45,000 (−50%) | US$ 135,000 | US$ 150 | 3 BTC |
| US$ 135,000 (+50%) | US$ 45,000 | US$ 50 | 0.33 BTC |

If BTC doubled in a single period without rebalancing, the NAV would go to zero in the gross model. Daily rebalancing only resets that window each day: a rise spread over several days is survivable, but a +100% rise in a single day crosses the +50% liquidation boundary and liquidates the short, so the vault is terminal on a real perp (simulation scenario 20: a +50% day already liquidates the short, LIQ NAV 0). The token also has volatility decay: with BTC sideways and swinging 10% for 10 days, the NAV falls 8.77% even with BTC ending at the same price. Details and formulas in `WHITEPAPER.md` and `docs/ECONOMICS.md`.

## Repo structure

```
README.md                  this file
README.pt-BR.md            versão em português
WHITEPAPER.md              full whitepaper
GOOD_FIRST_ISSUES.md       starter tasks for new contributors (all 7 done — see the file for what's next)
CONTRIBUTING.md            how to contribute
CODE_OF_CONDUCT.md         community rules
SECURITY.md                how to report a vulnerability
docs/                      19 docs: ARCHITECTURE, ECONOMICS, RISKS, ROADMAP, REAL_HISTORY,
                           REDESIGN_USDC_1X, WEEKLY_BATCH, LAZY_SETTLEMENT,
                           MAKER_EXECUTION, RECONCILIATION_GATE, CALIBRATION,
                           INTELLIGENCE, ACCEPTANCE, RUNBOOK_V2,
                           OWNER_DECISIONS, V1_CHECKLIST, CRANK_INCENTIVES, GAS_AND_LIMITS, PERFORMANCE
contracts/
  BTCDown.sol              ERC-20 DOWN (mint/burn only by the vault)
  BTCDownVaultV2.sol       adopted design: USDC collateral, 1x short, weekly batch
  libraries/               V2 subsystems (accounting, gate, intelligence,
                           cranks, settlement, flows) — EIP-170 split
  BTCDownVault.sol         legacy MVP vault (wBTC, 2x, daily) — superseded
  ChainlinkOracle.sol      IOracle adapter over a Chainlink feed (+ L2 sequencer check)
  interfaces/              IOracle, IPerpAdapter, ILazyPerpAdapter
  adapters/
    MockLazyPerpAdapter.sol emulated venue for V2 (tests/local only)
    MockPerpAdapter.sol    simulated perp for the legacy vault
    GMXAdapter.sol         STUB — all functions revert (TODO)
  mocks/                   MockOracle, MockWBTC, MockUSDC (tests only)
test/                      26 Foundry suites, 276 tests pass offline
                           (incl. AcceptanceV2, IntelligenceV2, fork tests
                           skipped without ARBITRUM_RPC_URL)
script/
  DeployV2.s.sol           adopted-design deploy (local chains only)
  runbook_e2e.sh           RUNBOOK_V2 executed end to end on fresh anvil
  Deploy.s.sol             legacy deploy (testnet/local)
simulation/
  simulate.py              -1x NAV simulation (stdlib only)
  README.md                how to run
  results.csv              simulation output (generated)
foundry.toml  .gitignore  LICENSE (MIT)
```

## How to run the simulation

```bash
python3 simulation/simulate.py
```

It prints 169 scenarios: the 26 core scenarios (50% fall, 50% rise, volatile sideways, prolonged fall, prolonged rise, 100% rise in one day — NAV zero, volatile sideways with funding −10 bps/day, volatile sideways NET of full daily settlement at Hyperliquid taker fees, prolonged fall NET of the same settlement, volatile sideways NET of weekly settlement at Hyperliquid maker fees, volatile sideways NET of daily settlement at the same maker fees, volatile sideways with funding +3 bps/day — Hyperliquid baseline, short receives — volatile sideways with the same funding NET of weekly settlement at the same maker fees, volatile sideways with the same funding and weekly settlement plus a 20% performance fee on funding received, volatile sideways with the same funding and weekly settlement plus a 1%/year annual fee on the NAV, 50% fall with the short only 0.8x — spot loan at 80% LTV, Tese 6 — and volatile sideways with the same 0.8x short, realistic-volatility sideways for 30 days (±2% a day), and the same path NET of the full daily settlement cost stack (taker + borrow + price impact), the +50% day with the short liquidated at the +50% liquidation boundary (LIQ NAV 0, scenario 20), the same +60%-a-day path with the short liquidated on day 1 (LIQ NAV 0, scenario 21), the +45% day just below the boundary (gross and LIQ NAV 49,500, scenario 22), the intermediate-volatility sideways path for 30 days (±5% a day, scenario 23), and the same path NET of the full daily settlement cost stack (scenario 24), the USDC depeg stress (scenario 25: BTC flat, USDC at $0.87 on days 2–8 — PEG NAV 78,300, DOWN 87, redemption 0.87 BTC — and repegged, NAV back to 90,000), and the redemption-swap stress (scenario 26: scenario 4's path with a 100 bps exit swap — SWAP redemption 7.3644 BTC instead of 7.4388, a 0.0744 BTC haircut), plus 143 cross-referenced thesis scenarios (27–169, T15–T156, documented in `simulation/README.md`) and saves `simulation/results.csv`. The script checks at the end whether scenarios 1 and 2 match the reference example, whether scenario 6 zeroes the NAV, whether scenario 7 ends below scenario 3 with the expected numbers, whether scenarios 12–13 end above scenario 3 with the expected numbers, whether scenarios 14–15 end below scenario 13 and above scenario 10 with the expected numbers and reserves, whether scenarios 16–17 show the spot-loan hedge moving with BTC instead of against it (scenario 16: NAV 81,000 on the −50% day; scenario 17: NAV 90,656.45 on the sideways path), whether scenarios 18–19 measure the realistic-volatility decay (−1.17% in 30 days at ±2% a day, against −24.1% a month extrapolated from scenario 3's ±10% swings) and the full cost stack (0.30% of the NAV per day, −66.6% a year) with the expected numbers, whether scenarios 20–22 measure the liquidation boundary (scenario 20: gross NAV 45,000 with LIQ NAV 0; scenario 21: gross NAV 36,000 then 14,400 with LIQ NAV 0 from day 1; scenario 22: gross and LIQ NAV 49,500, DOWN 55, redemption 0.3793 BTC), and whether scenarios 23–24 complete the volatility ladder (scenario 23: NAV 83,781.36, −6.91% in 30 days at ±5% a day, between scenario 3's −24.06% a month at ±10% and scenario 18's −1.17% at ±2%; scenario 24: NET NAV 76,535.21, −14.96%, below scenario 19's NET NAV of 81,276.09 and scenario 8's NET NAV of 80,624.06), and whether scenarios 25–26 quantify the remaining M6 stress cases (scenario 25: PEG NAV 78,300 during the depeg and 90,000 after the repeg; scenario 26: SWAP redemption 7.3644 BTC, a 0.0744 BTC haircut, 2.48x the haircut on scenario 1's redemption at the same 100 bps).

Verified result: 50% fall ⇒ NAV US$ 135,000, DOWN US$ 150, redemption 3 BTC; 50% rise ⇒ NAV US$ 45,000, DOWN US$ 50, redemption 0.33 BTC; volatile sideways for 10 days ⇒ NAV −8.77%; 100% rise in one day ⇒ NAV US$ 0, DOWN US$ 0, redemption 0 BTC (terminal vault); volatile sideways with funding −10 bps/day ⇒ NAV −10.60%, DOWN US$ 89.40, redemption 0.8940 BTC; volatile sideways with funding +3 bps/day (Hyperliquid baseline) ⇒ NAV −8.21%, DOWN US$ 91.79, redemption 0.9179 BTC; same funding NET of weekly settlement at maker fees ⇒ NAV −8.27%, DOWN US$ 91.73, redemption 0.9173 BTC; same funding and weekly settlement plus a 20% performance fee on funding received ⇒ NAV −8.38%, DOWN US$ 91.62, redemption 0.9162 BTC, reserve US$ 99.13 (about 1.9x the weekly settlement cost); same plus a 1%/year annual NAV fee instead ⇒ NAV −8.30%, DOWN US$ 91.70, redemption 0.9170 BTC, reserve US$ 22.64 (about 44% of the weekly settlement cost); 50% fall with the short only 0.8x — the biggest short a spot loan can fund at 80% LTV (Tese 6) — ⇒ NAV −10.00%, DOWN US$ 90, redemption 1.8 BTC: the token loses on the crash, it does not invert; volatile sideways with the same 0.8x short ⇒ NAV +0.73%, DOWN US$ 100.73, redemption 1.0073 BTC — it behaves like a +0.2x long, not like DOWN; realistic-volatility sideways for 30 days (±2% a day) ⇒ NAV −1.17%, DOWN US$ 98.83, redemption 0.9883 BTC — against −24.1% a month at ±10% a day; same path NET of the full daily settlement stack (taker 0.045%/side + borrow 2 bps/day + price impact 2 bps) ⇒ NET NAV −9.69%, NET DOWN US$ 90.31, NET redemption 0.9031 BTC (0.30% of the NAV per day, −66.6% a year); the +50% day liquidates the short on a real perp (gross NAV US$ 45,000, LIQ NAV US$ 0 — scenario 20), the +60%-a-day path liquidates on day 1 (LIQ NAV 0 — scenario 21), and the +45% day survives just below the boundary (NAV US$ 49,500, DOWN US$ 55, redemption 0.3793 BTC — scenario 22); intermediate-volatility sideways for 30 days (±5% a day) ⇒ NAV −6.91%, DOWN US$ 93.09, redemption 0.9309 BTC — between −24.06% a month at ±10% and −1.17% at ±2% (scenario 23); same path NET of the full daily settlement stack ⇒ NET NAV −14.96%, NET DOWN US$ 85.04, NET redemption 0.8504 BTC — below scenario 19's NET NAV of 81,276.09 (scenario 24).

> **Note (2026-12-10, M2 of the adversarial review — funding baseline is from 2025):** the "+3 bps/day (Hyperliquid baseline)" funding in scenarios 12–15 is the **2025** baseline (+21.9%/year of the NAV), not the current rate — the 2026 rate to end-November is about half (5.6%/year on the notional, ≈ +11.2%/year of the NAV, ~+0.03%/day). The scenario numbers above are unchanged: they are a sensitivity to the 2025 baseline, declared as such in `simulation/README.md`. But the headline that follows from them is **not** current: at the 2026 rate the scenario-14 reserve would be ~US$ 50, about **1.0x** the US$ 51.29 weekly settlement cost — not 1.9x — so the 20% performance fee alone would **not** pay the weekly settlement. The 1%/year fee conclusion is unchanged (it does not depend on funding), and the Tese 1 recommendation is unchanged. Full re-derivation in `RELATORIO_VIABILIDADE.md` (Teses 5 and 9) and `DECISOES_TESES_1_4_7.md`.

## How to run the tests (Foundry)

```bash
forge install --no-git --shallow OpenZeppelin/openzeppelin-contracts@v5.0.2 foundry-rs/forge-std@v1.9.4
forge test
```

The tests cover mint (1 BTC ⇒ 900 DOWN), redemption after a 50% fall (3 BTC) and after a 50% rise (0.33 BTC), NAV after −50% and +50%, rebalancing, pause and the 0.10% fee (a fee above 10 bps reverts `FeeTooHigh`, exactly 10 bps is accepted, and 0 is allowed — the 0.05% floor is policy, not enforced), plus PnL and funding settlement in wBTC (including funding settled on every deposit and redeem), the adapter's entry and unrealized-PnL views (`entryPrice()` is the last settled price and `unrealizedPnlUsd()` the linear short PnL since entry — zero with no short, +US$ 90,000 at US$ 45k and −US$ 90,000 at US$ 135k on a US$ 180,000 short, zero again after a rebalance re-anchors the entry), NAV after emergency close, total redemption and orphan funding (including orphan funding paid above the insurance fund, which zeroes the fund instead of underflowing — and below the fund, which drains it partially), insurance-fund reconciliation when the NAV zeroes, redemption burning DOWN directly from the redeemer's balance (no DOWN transfer or allowance to the vault), and the
second price source (divergence above 1% reverts in either direction — secondary above or below the primary — exactly 1% is accepted, stale secondary source reverts, future timestamp is treated as stale, zero price from either source reverts with `ZeroPrice`), the oracle's own guards (a feed with decimals other than 8 reverts `WrongDecimals` in the constructor, `decimals()` returns 8 — matching the feed — and a zero or negative answer reverts `InvalidAnswer` instead of being cast to a huge uint256, and an incomplete round — `answeredInRound < roundId` — reverts `IncompleteRound`, with `isFresh` false for it and for an invalid answer), and the mock oracle's `isFresh` (fresh within the max age, exactly at the 1-hour boundary, stale past it — the future-timestamp case is covered on the real adapter in `ChainlinkOracle.t.sol`), the L2 sequencer check (sequencer down or inside the 1-hour grace period after it recovers reverts `SequencerDown` / `GracePeriodNotOver`, including a future or zero `startedAt`, and an incomplete round on the uptime feed reverts `IncompleteRound` with `isFresh` false — an "up" answer not computed in the latest round may hide a pending status change), the exposure limits (a single deposit above `maxDepositUsd` reverts `DepositTooLarge`, a deposit that would take the NAV above `navCapUsd` reverts `NavCapExceeded`, the exact limits are accepted, and lowering the caps never blocks a redemption), and the keeper (only the owner or the keeper set with `setKeeper` can rebalance, `rebalanceNeeded()` is true after 1 day or on a price move above 5% — exactly 5% is not enough — `checkUpkeep` never reverts on a stale price and reads "not needed" on one even after the 1-day trigger (so Automation never calls a `performUpkeep` that would revert `StalePrice`), a deposit resets the 1-day timer, and `rebalanceNeeded()` is false while paused (so Automation does not call `performUpkeep`), and the keeper guard of 2026-12-12: a non-owner keeper rebalancing while not due reverts `UpkeepNotNeeded` — 10 spammed calls settle nothing — and a keeper rebalance during a >15% move settles/resizes the hedge but does not clear the tripped breaker, which only an owner rebalance re-anchors), the circuit breaker (a deposit reverts `CircuitBreakerTripped` while the price moved more than 15% from the price at the last rebalance — exactly 15% does not trip — redemptions are never blocked by it, and only an owner rebalance clears it once tripped, so a dust redemption cannot unblock deposits; with the short closed after an emergency close, a price above 2x the close price hits the breaker — US$ 110k, +22% from the US$ 90k anchor — not `NavZero`, because the vault is not terminal there), the emergency close working when the vault was already paused first (pause, then close — the close must not revert `EnforcedPause` and leave the short open), and a redemption that would pay out zero wBTC reverts `InsufficientOutput` instead of burning DOWN for nothing (including redeeming worthless DOWN after the NAV zeroes, not only a 1-wei rounding dust), and a 1-satoshi deposit that would mint 0 DOWN reverts `InsufficientOutput` too (only at a dust BTC price — DOWN ~US$ 200 after a ~100% crash — so the deposit is worth less than 1 wei of DOWN), and funding owed above the NAV zeroes it instead of going negative, making the vault terminal (a later deposit reverts `NavZero` on the zero DOWN price), and the zero-amount guards (`deposit(0)`, `redeem(0)` and `depositInsurance(0)` revert `ZeroAmount`), and the zero-address guards (the vault and oracle constructors revert `ZeroAddress` on a zero address, the vault constructor reverts `ZeroPrice` on a zero initial reference price — a zero reference would divide every NAV computation by zero — and the vault constructor reverts `WrongDecimals` on a collateral token or either oracle with decimals other than 8 — an 18-decimal token such as tBTC, and a 6-decimal oracle, both revert, so a vault can never deploy mispricing by orders of magnitude — and withdrawing more than the insurance fund holds reverts `InsufficientInsuranceBalance`, and withdrawing the insurance fund to the zero address reverts `ZeroAddress` (the vault's only transfer to a caller-supplied address — the check does not depend on the collateral token's own zero-address behaviour)), and the token's access control (mint/burn only by the vault revert `OnlyVault`, `setVault` only by the owner and reverting `ZeroAddress` on a zero address, and locked after the first set — a second set reverts `VaultAlreadySet`), and the mock adapter's guards (its constructor reverts `ZeroAddress` on a zero address, its writes revert `OnlyVault` for anyone but the vault, and a short loss larger than the vault balance is capped at the balance — at 3x the reference price the US$ 360,000 loss is worth 1.333... BTC against a 1 BTC balance, so the rebalance drains the vault and zeroes the NAV instead of reverting), and the GMXAdapter stub's fail-closed behaviour (its constructor reverts `ZeroAddress` on a zero address and all 8 functions revert `NotImplemented`, so a vault wired to the stub by mistake fails loudly instead of silently misbehaving), and the deploy script (its vault-address prediction — from `tx.origin`, the account that actually broadcasts the deploys, not `msg.sender` — the default deploy, the keeper/limits deploy and the external-adapter deploy, with a first deposit through the deployed vault: 1 BTC mints 899.1 DOWN after the default 0.10% fee, and the DOWN price is US$ 100.1001... because the fee stays in the vault). First run on 2026-12-07 with Foundry 1.10.1, OpenZeppelin 5.0.2 and forge-std 1.9.4: 28 tests, 0 failures. Current suite (last verified 2026-12-18): **276 tests pass offline, 0 failures, 1 skipped** (the skipped entry is the Arbitrum fork contract — 2 fork tests with real wBTC + real Chainlink price; the second covers redemption after a 50% drop with real wBTC — deposit 1 wBTC, halve the price, redeem 3 BTC — skipped without `ARBITRUM_RPC_URL`; with it set, 278 pass). Dependencies in `lib/` (via `forge install`, ignored by git).

## Deploy

Adopted design (V2): local only, emulated venue — follow
[`docs/RUNBOOK_V2.md`](docs/RUNBOOK_V2.md) (`script/DeployV2.s.sol`
refuses non-local chains). The legacy MVP deploy below is kept for the
educational skeleton (testnet/local, never mainnet):

```bash
export WBTC=<address> ORACLE=<address> ORACLE_SECONDARY=<address>
# Optional: KEEPER=<address> MAX_DEPOSIT_USD=<whole USD> NAV_CAP_USD=<whole USD>
forge script script/Deploy.s.sol --rpc-url <url> --broadcast
```

Without `PERP_ADAPTER`, the deploy uses the MockPerpAdapter. Without `KEEPER` / the limits, the deploy leaves the keeper unset (only the owner rebalances) and the vault uncapped — the launch values are a governance decision, not a script default.

## Risk warnings

- DOWN can go to zero if BTC rises a lot.
- Volatility decay in a sideways market: −8.77% over 10 days in the simulated scenario.
- Negative perp funding erodes the NAV.
- Contracts not audited, centralized owner in the MVP, real adapter (GMX / Hyperliquid) still a stub.
- Read `docs/RISKS.md` before any use.

## Contribute in 3 steps

1. **Run it** — `python3 simulation/simulate.py`, then `forge test`. If something fails or confuses you, that is already a useful issue.
2. **Pick a task** — the starter list in [`GOOD_FIRST_ISSUES.md`](GOOD_FIRST_ISSUES.md) is complete (all 7 tasks done), so the next work is an open issue, a slice of the real adapter below, or a flaw you found by running the tests. No need to ask for permission to take one; comment on the issue (or open one) saying you're on it.
3. **Open a PR** — follow [`CONTRIBUTING.md`](CONTRIBUTING.md). Small PRs get reviewed faster; one task per PR.

What's most missing, and where your help changes the game:

- **The real adapter (the biggest gap):** today GMX is just a stub. Implementing the GMX v2 or Hyperliquid adapter is the step that takes the project off paper. This is a large task — see `docs/ROADMAP.md` Phase 2 and the TODOs in `contracts/adapters/GMXAdapter.sol`.
- **Run and harden the tests:** the Foundry tests pass, but they still need expanding, including on an Arbitrum fork.
- **Crank incentives (open gap):** in the adopted design the weekly batch and the 10% deviation crank are permissionless and unpaid — if nobody cranks, only the weekly batch resizes, and the stops never fire (counted in docs/REAL_HISTORY.md). The 1-day / 5% `setKeeper` trigger from 2026-12-08 is legacy-vault only, not the current design. The second price source already exists: pricing reverts if the sources diverge by more than 1%.
- **Security review:** read the vault with a critical eye, find a flaw, propose a fix. No external audit exists yet — your review counts. Please report vulnerabilities privately first; see [`SECURITY.md`](SECURITY.md).

You don't need to be an expert in everything. Know Solidity, DeFi, oracles, testing or simulation? There's a task for you. Technical discussion is welcome, and criticism of the model too — if the math is wrong, it's better to discover it now, in public, than later.

## Docs

- [Whitepaper](WHITEPAPER.md) — the full design
- [Architecture](docs/ARCHITECTURE.md) — contracts, flows, deferred decisions
- [Economics](docs/ECONOMICS.md) — formulas, fees, funding, decay
- [Risks](docs/RISKS.md) — read before any use
- [Roadmap](docs/ROADMAP.md) — phases 0 to 4, and what is not promised
- [Owner decisions](docs/OWNER_DECISIONS.md) — council decisions (intelligence thresholds, deviation band, depeg pause, payout asset, insurance split): proponent vs adversary, measured costs, adopted parameters
- [Runbook V2](docs/RUNBOOK_V2.md) — run the adopted design locally end to end
- [Acceptance](docs/ACCEPTANCE.md) — multi-week emulated-venue acceptance run
- [v1.0 checklist](docs/V1_CHECKLIST.md) — what is done, what remains, honest limits
- [Real history](docs/REAL_HISTORY.md) — 2020-2026 replay, corrected costs, pre-fixed forward readings
- [Crank incentives](docs/CRANK_INCENTIVES.md) — options measured for paying the permissionless cranks, none adopted
- [Gas and limits](docs/GAS_AND_LIMITS.md) — measured gas on the main paths, no loops in the contracts, what a year of unsettled epochs costs, and what the mock venue cannot tell us
- [Performance](docs/PERFORMANCE.md) — measured response times of the simulation paths, hostile-input costs found and fixed, and honest unbounded limits
- [Simulation](simulation/README.md) — how to run and extend the model

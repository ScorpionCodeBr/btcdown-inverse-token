# Redesign spec — USDC collateral, 1x short (Phase 2, item 1)

Status: design specification for the direction approved on 2026-12-15
(USDC collateral, 1x short target, weekly batching, lazy settlement,
maker execution triggered by deviation, notional reconciliation — see
`docs/ROADMAP.md`, Phase 2). This document specifies the vault
accounting only. It is not code, not a deploy, and not a promise of
return. No mainnet, no real money. The legacy vault
(`contracts/BTCDownVault.sol`, BTC collateral, 2x short, daily full
settlement) stays as the Phase 1 skeleton until this redesign replaces
it; where this spec and the legacy design conflict, this spec wins for
Phase 2 work.

## 1. Denomination

- Collateral: a 6-decimal dollar stablecoin (USDC). The legacy vault's
  8-decimal collateral check (`WrongDecimals`) does not carry over; the
  redesign constructor must require exactly 6 decimals for the
  collateral token and reject anything else, so a wrong token cannot be
  wired in by mistake.
- DOWN remains an ERC-20 with elastic supply. Its price is denominated
  in dollars: `downPriceUsd = navUsd / totalSupply`, with the initial
  price set at deployment (the simulation convention is US$ 100).
- Deposits and redemptions settle in the weekly batch (item 2 of the
  roadmap checklist), priced at the batch NAV — never at a stale
  intra-week NAV. A deposit queued during the week mints at the batch
  price; a redemption queued during the week burns at the batch price.
  This is what makes one settlement per week possible regardless of
  user count, and it must be stated wherever mint/redemption is
  described: waiting up to T+7 is part of the product, not a delay bug.

## 2. NAV formula (lazy settlement)

Between batches the NAV carries unrealized amounts instead of realizing
them:

```
navUsd = collateralUsd            (stablecoin balance, marked per §4)
       + unrealizedPnlUsd         (short PnL at the venue mark price)
       + accruedFundingUsd        (funding accrued, signed)
       - pendingFeesUsd           (fees owed but not yet paid)
```

- Only the delta trades. At a batch (or a deviation-triggered maker
  adjustment), the short is resized toward its target; the position is
  never fully closed and reopened per operation. Full daily settlement
  is the cost this redesign exists to remove (legacy cost model:
  −48.2%/ano liquidating everything daily at taker rates, versus
  −1.55%/ano for the weekly maker package before fallback — see
  `DECISOES_TESES_1_4_7.md`).
- The adapter interface must therefore expose, as first-class reads:
  actual short notional, unrealized PnL, and accrued funding. The
  legacy vault already exposes the reconciliation views
  (`targetShortNotionalUsd()`, `notionalDriftBps()`); the redesign
  keeps that shape with a 1x target (see §3) and adds the PnL/funding
  reads to `IPerpAdapter` (roadmap checklist item 3).
- Mint/redemption pricing reads the same NAV identity. There is one
  NAV, computed one way, for pricing, for the short target, and for
  reporting. A second, divergent NAV computation anywhere is a bug by
  definition.

## 3. Short target and payoff

- Target: `targetShortNotionalUsd = navUsd` (1x). No long leg exists to
  compensate, so net exposure is −1x directly. The legacy 2x target
  (net +1 −2 = −1 against BTC collateral) is superseded.
- Between rebalances, with reference price `P0` and current price `P`,
  the model NAV is `navUsd = nav0 * (2 - P/P0)` before funding, fees
  and depeg marking. Worked example at the simulation convention
  (NAV0 = US$ 90,000, 900 DOWN at US$ 100, P0 = US$ 90,000), verified
  by direct arithmetic:
  - BTC halves to US$ 45,000: NAV US$ 135,000, DOWN US$ 150 (+50%).
  - BTC flat at US$ 90,000: NAV US$ 90,000, DOWN US$ 100.
  - BTC rises 50% to US$ 135,000: NAV US$ 45,000, DOWN US$ 50 (−50%).
  - BTC doubles to US$ 180,000: NAV US$ 0. The model NAV zero is
    +100% per period (emulated liquidation about +81%
    with the 10% cash buffer and no top-up, docs/CALIBRATION.md), versus about
    +50% for the legacy 2x short. A pure 1/P price remains impossible
    to back with finite collateral and is not promised.
- Volatility decay is unchanged in kind: the package removes the
  execution bleed, not the decay of a −1x reset product in a sideways
  market. Any user-facing number must keep saying so.

## 4. Depeg handling (scenario 25)

- Collateral is marked at its market price, not assumed to be US$ 1.
  If the stablecoin trades at `q` dollars, `collateralUsd` in the NAV
  identity is `balance * q`. At q = 0.87 with BTC flat, a US$ 90,000
  NAV reads US$ 78,300 (−13%, simulation scenario 25) — the loss is
  visible in the price immediately, and only realized by whoever
  redeems during the depeg.
- The venue may still margin the short as if the stablecoin were
  US$ 1; that gap between venue margin marking and vault NAV marking
  changes the real liquidation boundary during a depeg and remains a
  post-v1.0 limit for a real adapter. In the emulated adapter margin
  is tracked in collateral units and marked at the same `q` as vault
  cash, and USD bucket moves (realized PnL, funding, fees) settle in
  `amount / q` units, so posting margin is a bucket move at any `q`
  and no phantom NAV appears in a depeg bootstrap (AI re-verification
  finding A3, closed 2026-12-16; `test/DepegPhantomNav.t.sol`).
- Sub-decision, since adopted 2026-12-15 (docs/OWNER_DECISIONS.md #3: pause while q < 0.98, set at deploy):
  a depeg threshold at which new deposits pause (redemptions never
  pause), analogous to the legacy 15% circuit breaker on BTC moves.
  Proposed default to decide against: pause deposits while q < 0.98,
  resume once q ≥ 0.98 again. The mechanism is implemented in
  `BTCDownVaultV2` (`depegPauseThresholdQ` / `depegDepositPauseActive`,
  2026-12-15); the contract default is 0 and the deploy script sets
  the adopted 0.98:
  when enabled, new deposit queueing pauses while a fresh q is below
  the threshold or q cannot be verified fresh (stale/future/zero);
  redemption queueing, cancellation, settlement of already-queued
  deposits and claims never pause on depeg. A threshold above the
  peg (q > 1) is rejected as a wiring mistake. Claim amounts are
  fixed by the pricing snapshot (batch price and `collateralQ`): a
  later q move changes what a fixed payout is worth, including the
  BTC returned by the opt-in exit swap, but never grosses the payout
  up beyond the units reserved at settlement or changes the DOWN
  minted for a deposit. The end-to-end acceptance run in
  `docs/ACCEPTANCE.md` pins this after finding the claim-time-q bug.

## 5. Exit swap back to BTC (scenario 26)

- Redemption pays out of dollar collateral. If the product promises
  redemption in BTC, the payout path includes a swap from the
  stablecoin to BTC at redemption time, and the swap cost is borne as
  stated here, not hidden in the NAV: impact scales with redemption
  size, and the largest redemptions happen in a crash (scenario 26:
  100 bps impact on a 7.4388 BTC redemption costs 0.0744 BTC; the
  100 bps is a stress assumption, not a venue quote).
- Sub-decision, since adopted 2026-12-15 (docs/OWNER_DECISIONS.md
  #4): default payout asset is the stablecoin, with BTC as an opt-in
  swap at the redeemer's cost — the whitepaper must label the product
  accordingly and must not claim BTC backing for dollar collateral.
  The opt-in mechanism is implemented 2026-12-15: `claimInBtc(epoch, minBtcOut)` in `BTCDownVaultV2`
  swaps the stablecoin payout through a once-wired `IExitSwap`
  router (unset = stablecoin only), the vault re-checks the
  delivered amount against `minBtcOut`, and a failed swap leaves
  the claim open. The emulated venue (`MockExitSwap`) prices at
  fresh q/BTC marks with a flat impact haircut (scenario-26 stress
  100 bps in tests) and its own BTC inventory; a real venue is a
  post-v1.0 limit, not a v1.0 gate.

## 6. Reconciliation gate (roadmap checklist item 5)

- Pricing mint/redemption while the venue's actual notional drifts
  from target beyond a stated band is forbidden: a pending or failed
  order is never priced as filled. Beyond the band, batch pricing
  pauses until the notional is back in line or the NAV is restated
  from the actual notional. The band value is a parameter to fix
  before adapter code, with the drift views (`notionalDriftBps()`)
  as the measuring instrument. Specified in
  `docs/RECONCILIATION_GATE.md` (2026-12-15), which separates the
  accounting-mismatch gate (pauses pricing) from the hedge-drift gate
  (gates post-resize release and, after restatement, new deposits).

## 7. What this spec does not decide

Venue choice (execution quality, margin custody/bridge path — roadmap
Phase 2), the maker non-fill policy (checklist item 4), the depeg
deposit-pause threshold and default payout asset (§4–§5 above), launch
limits, and anything about mainnet or real money. Each needs its own
decision or measurement; none is settled by this document.

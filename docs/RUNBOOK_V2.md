# Runbook — BTCDOWN V2 local/emulated operation

Operational package for the adopted redesign (USDC collateral, 1x short,
weekly batching; approved 2026-12-15). Everything here runs against the
emulated venue (`MockLazyPerpAdapter`): no mainnet, no real money, no
real venue. A real adapter, audit, testnet and mainnet are post-v1.0
limits, not steps in this runbook. The legacy `script/Deploy.s.sol`
wires the superseded wBTC / 2x / daily vault and is kept as history.

## 1. Deploy locally

```bash
anvil --disable-code-size-limit   # terminal 1, local chain 31337
forge script script/DeployV2.s.sol \
  --rpc-url http://127.0.0.1:8545 --broadcast --non-interactive \
  --disable-code-size-limit \
  --private-key <anvil-dev-key>   # terminal 2
```

Known limit (measured 2026-12-15, human-use pass): `BTCDownVaultV2`
runtime bytecode is 32,779 bytes at the shipped optimizer settings
(32,024 with `optimizer_runs = 1`; 32,306 deployed on anvil), above the EIP-170 limit of 24,576
bytes — so the flags above are required even on anvil, and the vault
**cannot deploy on a standard EVM chain** until it is split or shrunk
below the limit. That is the open v1.0 milestone in
`docs/V1_CHECKLIST.md`; the local deploy below proves wiring only,
never deployability.

Zero-config deploys `MockUSDC` and two `MockOracle`s (BTC US$ 90,000,
q = 1) and wires DOWN, `BTCDownVaultV2` and the emulated adapter.
The script reverts on chain 1 (Ethereum) and 42161 (Arbitrum One):
the emulated adapter must never custody real money.

Shipped defaults (see `docs/CALIBRATION.md`): cutoff 1h before epoch
end, fee 10 bps, initial DOWN price US$ 100, cash buffer 10%, drift
band 100 bps, dust US$ 10, deviation band 10%, emulated maintenance
5%. Each is overridable by a `V2_*` environment variable listed in
`script/DeployV2.s.sol`; an override is an explicit operator act and
should be recorded with the deploy.

Council-adopted parameters set by the script
(`docs/OWNER_DECISIONS.md`): deviation band 10%, depeg deposit pause
at q < 0.98, insurance split 25% of fees, stablecoin payout by
default (opt-in BTC exit swap unset until a real venue exists).
After the first settlement makes the hedge live, the owner enables
the adopted intelligence: `enableIntelligence(adoptedIntelligenceParams())`
(stop-only thresholds; `disableIntelligence()` restores pure -1x).

## 2. Weekly cadence (permissionless cranks)

Epochs are 7 days from the vault anchor; requests queue into
`queueEpoch()` and close `cutoffSeconds` before `epochEnd(epoch)`.

1. **Queue** — users call `queueDeposit(amount)` /
   `queueRedemption(amount)`; `cancelDeposit` / `cancelRedemption`
   work before the cutoff. Queued collateral is escrow, not NAV.
2. **Settle** — after `epochEnd(epoch)`, anyone calls
   `settleEpoch(epoch)` (synchronous) or `beginEpochSettlement(epoch)`
   (maker ladder: claims stay locked until
   `finalizeEpochSettlement(epoch)` reconciles; if the ladder cannot
   fill inside its leash, `retryEpochResize(epoch)` re-places it).
   Oracles and the venue mark must be fresh (≤ 1h) and within 1%
   divergence, or settlement reverts — refresh them, never force it.
3. **Claim** — each user calls `claim(epoch)`. Claim amounts use the
   collateral mark q struck at pricing, so a later depeg changes the
   payout's value, never the units promised.
4. **Deviation** — intra-epoch, if `deviationAdjustmentNeeded()`
   reads true (BTC moved strictly more than the 10% band from the last
   resize reference), anyone runs `adjustForDeviation()`, or the
   async pair `beginDeviationAdjustment()` /
   `finalizeDeviationAdjustment()` (`retryDeviationResize()` if the
   ladder rests). This resizes only the hedge: queue, supply and the
   epoch clock do not move. It is leverage/tail insurance, not a
   tracking improvement (`docs/CALIBRATION.md`).
5. **Intelligence (only if the owner enabled it)** — off by default;
   while off, skip this step entirely. If enabled, crank every ~4h
   (the simulated cadence): `beginIntelligenceAdjustment()` steps the
   exposure state and rests any resize on the maker ladder;
   `finalizeIntelligenceAdjustment()` after the fill reconciles
   (`retryIntelligenceResize()` if the ladder ended unfilled).
   `crankIntelligence()` is the synchronous alternative. Inside the
   quiet band the crank places nothing. While an intelligence ladder
   is pending it owns the resize: batch/deviation cranks and
   `disableIntelligence()` wait for finalize/retry (or emergency).

## 3. Health checks before and after each crank

- `gateState()` — `accountingPass` and `driftInBand` must read true
  after a settlement or deviation finalize; a false accounting
  verdict has no owner override: pricing/release stay paused until
  the venue reads agree again (bucket sum, PnL cross-check, known
  orders, fresh mark — `docs/RECONCILIATION_GATE.md`).
- `navUsd()`, `downPriceUsd()`, `targetShortNotionalUsd()` vs the
  adapter's `shortNotionalUsd()`, `notionalDriftBps()` and
  `effectiveLeverageBps()` (≈ 10,000 bps = 1x).
- `depegDepositPauseActive()` and the collateral oracle q: while a
  threshold is enabled and q is below it (or unverifiable), new
  deposit queueing pauses; redemption, cancellation, settlement of
  queued deposits and claims never pause.
- A priced batch that cannot release past the restatement grace is
  restated with `restateEpoch(epoch)`; deposits then stay paused
  until the hedge is back in band, redemptions keep settling at the
  restated NAV.

## 4. Emergency

`emergencyClose()` is owner-only and closes the short; it never
reopens by itself, and the deviation crank never reopens an
emergency-closed hedge. Treat any use as an incident: record the
gate state, NAV, notional and oracle reads before and after.

## 5. Verification

```bash
python3 simulation/simulate.py   # reference: -50% => NAV 135k, DOWN 150
forge test                       # full suite incl. test/DeployV2.t.sol
forge test --match-contract AcceptanceV2Test   # multi-week acceptance
```

`docs/ACCEPTANCE.md` describes the four-epoch acceptance run this
runbook mirrors. Nothing here promises a return, an audit, a venue or
a launch date.

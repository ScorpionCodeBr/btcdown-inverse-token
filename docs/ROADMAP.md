# Roadmap — BTCDOWN Inverse

> **Status note (2026-12-17):** v1.0 of the adopted design is closed
> in software against an emulated venue (docs/V1_CHECKLIST.md), and
> the design was replayed on real 2020-2026 history
> (docs/REAL_HISTORY.md; pure design net positive in every measured
> fall window, intelligence opt-in and off by default, forward
> readings pre-fixed). Checklist entries below are the dated record
> of how it got there — unchecked real-adapter/audit/testnet/mainnet
> items are honest post-v1.0 limits, each needing its own express
> owner decision, not work in progress.

## Phase 0 — Skeleton (this delivery, complete)

- Whitepaper, README and docs on architecture, economics, risks and roadmap.
- Contracts: DOWN, vault, interfaces, functional MockPerpAdapter,
  GMXAdapter as a stub, oracle and wBTC mocks.
- Foundry tests covering mint, redemption, NAV after -50% and +50%,
  rebalancing, pause and fee.
- Python simulation with the 26 scenarios (169 now, with the cross-referenced thesis scenarios 27–169), verified numbers.
- Foundry deploy script (testnet/local, no mainnet).

## Phase 1 — Harden the MVP (before any public testnet)

- [x] Install OpenZeppelin and run `forge build` and `forge test` —
  done on 2026-12-07: Foundry 1.10.1 installed, `forge build` OK,
  `forge test` with 28 tests and 0 failures.
- [x] Fork tests on Arbitrum with real wBTC and Chainlink oracle — done on
  2026-12-07: `test/BTCDownVaultFork.t.sol` deposits 1 real wBTC at the real
  Chainlink price and asserts the minted DOWN matches the NAV formula; new
  `contracts/ChainlinkOracle.sol` adapter wraps the feed. Skipped without
  `ARBITRUM_RPC_URL`, passes with it (verified against the public RPC).
  On 2026-12-07 the adapter also gained the L2 Sequencer Uptime Feed check
  (reverts while the sequencer is down or within the 1-hour grace period
  after it recovers; 9 tests in `test/ChainlinkOracle.t.sol` at the time —
  13 now), and the fork
  test now deploys it with the real Arbitrum uptime feed. On 2026-12-08 a
  second fork test was added in the same file: redemption after a 50% drop
  with real wBTC — a second vault with controllable mock oracles seeded at
  the live Chainlink price (the live feed cannot move on a fork), deposit
  1 wBTC, halve the price, redeem 3 BTC, vault left with no wBTC. Suite
  at the time: 94 tests pass with the RPC set (92 offline + 2 fork tests).
  Current suite: 274 pass offline, 0 failures, 1 skipped (the fork
  contract — 2 fork tests); 276 with the RPC set. Hosted CI
  (`.github/workflows/test.yml`) runs forge, the simulation and the
  real-history engine tests on every push and PR.
- [x] Second price source (Pyth) and automatic pause if the divergence
  between sources exceeds 1% — done on 2026-12-07: the vault reads two sources
  (`oracle` + `secondaryOracle`), reverts `PriceDivergence` above 1%
  (strict limit, exactly 1% is accepted) and `StalePrice` if either source
  becomes stale; 4 new tests, `forge test` with 35 tests and 0 failures.
- [x] Decentralized keeper (Chainlink Automation or Gelato) for
  daily rebalancing, with a price-deviation limit to rebalance
  outside the schedule too — done on 2026-12-08: `setKeeper`
  (owner only, address(0) revokes) allows a keeper besides the owner
  to call `rebalance()`; `rebalanceNeeded()` is true 1 day after the
  reference was last reset (any deposit/redeem also resets it, via
  `_settle`) or when the price moved more than 5% from the reference
  (exactly 5% is not enough); `checkUpkeep`/`performUpkeep` expose
  the Chainlink Automation interface (`checkUpkeep` never reverts — a
  stale/divergent price reads as "not needed"; `performUpkeep` is
  keeper-gated and re-checks the need first). In production the keeper
  is the Automation registry (or Gelato executor) address. The keeper
  moves no value to itself and cannot extract funds — but extra
  rebalances are not free to the vault: each call settles PnL, paid from
  the NAV on a real adapter, up to ~0.20–0.28% of NAV per full settlement
  on GMX under the project's cost model (zero on the mock, so no test
  measures the cost itself). Keeper guard added 2026-12-12 (local, 7
  regression tests; suite 131 → 138 offline): a non-owner keeper may
  rebalance only while `rebalanceNeeded()` is true (otherwise
  `UpkeepNotNeeded`), and a keeper rebalance never clears a tripped
  circuit breaker — only the owner re-anchors it, while the keeper still
  settles/resizes the hedge. This closes the keeper gap documented under
  Tese 4, question 6, without deciding Tese 4 itself. 18 new tests (access, event, revoke, schedule,
  deviation, no-holders, upkeep interface, deposit resetting the
  timer); suite at the time: 92 tests offline, 94 with the Arbitrum RPC.
- [x] Limits: maximum deposit per address at the start, total NAV cap,
  pause circuit-breaker for a daily BTC move above a threshold — done
  on 2026-12-08 (first two parts): `setLimits` in the vault caps a single
  deposit (`maxDepositUsd`) and the total NAV (`navCapUsd`), both 0 = no
  limit by default, enforced on deposit only — redemptions are never
  limited, so lowering a cap below the current NAV cannot trap funds.
  8 new tests (revert above each cap, exact cap accepted, redemption
  with the cap below the NAV, owner-only setter, event); suite at the
  time: 58 tests offline, 60 with the Arbitrum RPC (85/87 at the time,
  after the keeper, done 2026-12-08, and the circuit-breaker, done
  2026-12-08). The limits are a launch guard, not a
  sybil-proof cap (one actor can split across addresses), and the launch
  values are a governance decision. The circuit-breaker (third part) is
  done 2026-12-08, decided by the project owner's delegation to Muse: deposits revert
  `CircuitBreakerTripped` while the BTC price moved more than 15% from the
  price at the last rebalance (exactly 15% does not trip), redemptions
  are never blocked by it, and only an owner rebalance re-anchors a tripped
  breaker and clears it (keeper guard, 2026-12-12) — a redemption, even a dust one, does not
  (fixed 2026-12-09, adversarial finding M1: the breaker used to be anchored
  on the NAV reference, which every operation resets). The terminal NAV-zero state outranks the breaker:
  with holders and BTC at or above 2x the reference, deposits revert `NavZero`.
  6 new tests (deposit blocked at +16% and at -16%, exactly 15% allowed,
  redemption works while tripped, rebalance clears it, dust redemption does
  not clear the breaker); 2 pre-existing tests adapted at implementation
  (the emergency-close deposit and the funding-before-mint deposit now
  re-anchor with a rebalance first, or run inside the 15% band); the
  emergency-close deposit test updated 2026-12-09 (US$ 100k → US$ 110k:
  +11% from the US$ 90k anchor no longer trips) and 3 more pre-existing
  tests adapted the same day (the full-redemption sweep, the emergency
  close with zero supply and the unpause-reopening test now rebalance
  before the new deposit at the moved price).

- [x] Token vault locked after the first set — done 2026-12-08, decided by
  the project owner's delegation to Muse: `BTCDown.setVault` reverts `VaultAlreadySet`
  on any second call, so the owner cannot redirect minting to another vault
  and mint unbacked DOWN; a vault upgrade means deploying a new token +
  vault pair. 1 new test (`testSetVaultTravaAposPrimeiroSet`, guard verified
  by temporarily removing the lock); suite at the time: 92 tests offline,
  94 with the Arbitrum RPC.

## Phase 2 — Real adapter

> **Approved direction (2026-12-15):** the project owner approved the
> credible package, and Phase 2 implements it: **USDC collateral, a 1x
> short target** (unleveraged -1x exposure; model NAV zero
> +100% per period instead of the legacy ~+50%; emulated liquidation
> about +81% with the 10% cash buffer, docs/CALIBRATION.md), **weekly batching** of
> flows and settlement, **lazy settlement** (NAV carries unrealized PnL
> and accrued funding; only the delta trades), **maker execution
> triggered by deviation**, and **notional reconciliation** (accounting
> reads the venue's actual notional and flags drift; a pending or failed
> order is never priced as filled — the legacy vault already exposes
> `targetShortNotionalUsd()` / `notionalDriftBps()`). Superseded where
> they conflict: BTC collateral with a 2x short, daily full settlement on
> every operation, calendar/taker rebalancing, and thesis recommendations
> assuming those. The venue is chosen on execution quality (maker fees,
> funding, async-execution behaviour, margin custody/bridge path), not
> settled by name here. No mainnet and no real money in this phase.
>
> Redesign checklist before any real adapter code:
>
> - [ ] Vault accounting for dollar collateral (6-decimal stablecoin) and
>   a 1x target: NAV formula, mint/redemption denomination and the exit
>   swap back to BTC, with depeg handling stated (scenarios 25-26).
>   Specified in `docs/REDESIGN_USDC_1X.md` (2026-12-15); vault
>   accounting implemented 2026-12-15 in `contracts/BTCDownVaultV2.sol`
>   (6-decimal check, single NAV identity with depeg-marked signed cash,
>   1x target, fees to NAV; 10 tests with the batch item below, suite
>   165 pass / 1 skipped). The insurance-fund fee split is implemented
>   2026-12-15 (`insuranceSplitBps`, default 0 until calibrated;
>   earmark excluded from NAV, held as cash, reconciled after a full
>   close; 4 tests, suite 190 pass / 1 skipped). The depeg
>   deposit-pause mechanism is implemented 2026-12-15
>   (`depegPauseThresholdQ`, ships disabled at 0 because the
>   threshold value is still the owner's sub-decision; when enabled,
>   new deposit queueing pauses below the threshold or on an
>   unverifiable q, while redemption queueing, cancellation and
>   settlement of queued deposits never pause; 5 tests, suite 195
>   pass / 1 skipped). The threshold value, the default payout
>   asset and the exit swap remain.
> - [ ] Weekly batch window for deposits/redemptions/settlement, with the
>   deviation trigger able to pull a maker adjustment forward.
>   Specified in `docs/WEEKLY_BATCH.md` (2026-12-15): 7-day epochs with
>   a pre-end cutoff (late requests roll to the next epoch, cancellation
>   only before the cutoff), escrow segregation (queued collateral is
>   not NAV, queued DOWN stays in supply), one batch price for all
>   flows, netting before any transfer, delta-only resize, reconcile-
>   before-release, permissionless settlement crank, deviation
>   adjustment that never settles flows early, and the stale-oracle /
>   missed-batch / terminal-NAV / depeg edge cases. Queue, cutoff,
>   escrow segregation, permissionless settlement, netting, claims and
>   terminal refunds implemented 2026-12-15 in
>   `contracts/BTCDownVaultV2.sol` against the synchronous mock
>   (worked example pinned: supply 910, NAV US$ 136,500, delta
>   +US$ 91,500). The deviation trigger followed 2026-12-15
>   (`adjustForDeviation()`: strict >5% starting band from the last
>   resize reference, permissionless, queue/epoch untouched, same
>   gates as settlement, never reopens an emergency-closed hedge;
>   3 tests, suite 171 pass / 1 skipped). Async two-phase release
>   implemented 2026-12-15 (`beginEpochSettlement` prices and places
>   the maker resize, claims locked until `finalizeEpochSettlement`
>   reconciles, `retryEpochResize` re-places an unfilled ladder,
>   priced batches restate past the grace; 4 tests, suite 182 pass /
>   1 skipped). Cutoff/deviation/buffer/dust/drift parameters were
   calibrated against emulated paths 2026-12-15
   (`docs/CALIBRATION.md`, `simulation/calibrate_v2_params.py`):
   intra-week resizes create tracking error against -1x weekly, so
   the deviation band is leverage/tail insurance; widening it from
   the shipped 5% to 10% is proposed for the owner's decision, not
   adopted. Buffer 10%, dust US$ 10, drift band 100 bps and cutoff
   1h keep their values on the emulated evidence.
> - [ ] Lazy settlement in the adapter interface: unrealized PnL and
>   accrued funding in the NAV, delta-only trades, no full close/reopen
>   per operation.
>   Specified in `docs/LAZY_SETTLEMENT.md` (2026-12-15): the four NAV
>   terms as disjoint buckets (a funding credit, a partial-decrease
>   realization or a fee deduction moves value between buckets exactly
>   once and never changes the NAV), first-class reads (actual
>   notional, size/entry for the PnL cross-check, unrealized PnL,
>   accrued funding since a credit watermark, pending fees, margin and
>   available margin, timestamped mark with a divergence pause),
>   delta-only `resizeShort` computed from the actual notional
>   (increase re-weights entry and realizes nothing; decrease realizes
>   pro-rata; full close only on the emergency path, funding settled
>   exactly once), cash moving only for net batch payout, margin
>   safety or venue debits, one pending order at a time never priced
>   as filled, and the invariant tests the implementation must ship.
>   Interface and mock implemented 2026-12-15
>   (`contracts/interfaces/ILazyPerpAdapter.sol`,
>   `contracts/adapters/MockLazyPerpAdapter.sol`, 11 tests pinning the
>   §3 examples, bucket-move NAV invariance, dust no-op, delta from the
>   actual notional and close-exactly-once; suite 155 pass / 1 skipped).
>   The mock fills synchronously, so async pending/partial-fill behaviour
>   remains the real adapter's. Vault integration done 2026-12-15
>   (`BTCDownVaultV2` settles against the mock; margin deposit/withdraw
>   added to the interface for the §4 cash waterfall); the
>   dust/margin-buffer parameter values remain.
> - [ ] Maker-by-deviation execution with an explicit non-fill policy
>   (how long an order may rest, when it is repriced or escalated).
>   Specified in `docs/MAKER_EXECUTION.md` (2026-12-15): the fee
>   saving is small against drift risk (3 bps break-even adverse
>   drift at the simulation cost model), so rest windows are short
>   with a mechanical reprice ladder toward the mark (never
>   crossing it), escalation to taker under a slippage cap at a
>   stated deadline, still-unfilled leaving reported drift with
>   payouts unreleased, margin safety bypassing the ladder, and
>   stale/divergent marks cancelling resting orders. The deviation
>   trigger crank is implemented (above), and the ladder itself is
>   implemented against the mock (2026-12-15: `placeMakerResize` /
>   permissionless `advanceExecution` in the adapter interface and
>   mock — post-only limit, offset halving 2→1→0 bps, batch/deviation
>   rest and escalation leashes, taker escalation under the 10 bps
>   slippage cap leaving drift when it cannot fill inside it, partial
>   fills recomputed from the actual notional, stale-mark cancel, no
>   stacked orders, maker/taker fees in the pending-fees bucket;
>   7 tests, suite 178 pass / 1 skipped), and wired into the vault
>   through the async two-phase batch release (above), and the
>   deviation crank routes through the ladder too (2026-12-15,
>   `beginDeviationAdjustment` / `finalizeDeviationAdjustment` /
>   `retryDeviationResize`; reference moves only on reconciliation).
>   The real venue adapter remains (post-v1.0); parameter
   calibration against emulated paths is done (above).
> - [ ] Notional reconciliation as a gate: drift beyond a stated band
>   pauses mint/redemption pricing until the venue's actual notional is
>   back in line or the NAV is restated from it.
>   Specified in `docs/RECONCILIATION_GATE.md` (2026-12-15): two gates,
>   not one — an accounting mismatch (PnL cross-check, bucket sum,
>   unknown orders, stale/divergent mark) pauses pricing and release
>   with no owner override, while hedge drift (the normal state
>   between resizes) gates only the post-resize release (starting band
>   100 bps of target) and, after a permissionless restatement past a
>   stated grace, new deposits until the hedge is back in band;
>   redemptions keep settling at the restated NAV. Implemented against
>   the mock (2026-12-15): accounting gate, drift band, signed drift /
>   effective-leverage views and the restatement path with deposit
>   pause; the full gate-evaluation event and `gateState()` verdict
>   view followed 2026-12-15 (4 tests, suite 205 pass / 1 skipped);
>   bucket-sum and known-orders checks followed 2026-12-15 against the
>   emulated venue (margin bucket vs the venue's independent
>   collateral-balance read within max(US$ 1, 1 bp of NAV); the vault
>   records the maker order id it placed and an unknown order reverts
>   `UnknownOrder`, distinct from its own resting resize; companion
>   `GateAccountingEvaluated` event; 6 tests, suite 211 pass /
>   1 skipped). The same checks against a real venue's reads and
>   parameter calibration are post-v1.0 limits, not gates. All five
>   checklist items are now specified and implemented against the
>   emulated venue. The end-to-end acceptance run
>   (`docs/ACCEPTANCE.md`, `test/AcceptanceV2.t.sol`, 2 tests, suite
>   213 pass / 1 skipped) walks four weekly epochs — bootstrap, async
>   maker batch after BTC halves, intra-epoch deviation, depeg
>   settlement with opt-in BTC exit, deposit pause and repeg — and
>   pins final conservation. It found and fixed a claim-pricing bug:
>   claims now use the collateral mark q struck at pricing, not the
>   claim-time q, so a later depeg cannot promise more units than the
>   batch reserved. A real venue adapter, audit, testnet and mainnet
>   remain post-v1.0 work. The local/emulated operational package
>   followed 2026-12-15: `script/DeployV2.s.sol` wires the adopted
>   design against the emulated venue (zero-config mocks, shipped
>   defaults, mainnet guard, recorded sub-decisions left unset) with
>   `docs/RUNBOOK_V2.md` for the weekly crank cadence and health
>   checks (1 test, suite 214 pass / 1 skipped). The
   win-in-the-fall / stop-in-the-rise intelligence was then measured
   against pure weekly -1x (`docs/INTELLIGENCE.md`,
   `simulation/intelligence_triggers.py`, emulated paths): epoch-
   anchored triggers barely fire because the weekly batch re-anchors
   them; persistent cycle state (take-profit steps, adverse and
   reversal stops, quiet band, trend/time re-entry) keeps fall profits
   through a V reversal (+27.6% vs -11.1% deterministic) and cuts
   drawdown in every regime, at the cost of roughly half the
   continued-fall gain (+27.0% vs +50.6% mean in the fall regime).
   Thresholds are a recorded sub-decision, not adopted: pure weekly
   -1x stays the default promise, intelligence would ship opt-in.
   The opt-in state machine then landed in the V2 vault 2026-12-15,
   disabled by default, mirroring the measured persistent rules
   (owner supplies every threshold at enable time; cycle state
   persists across batches; disabling below 1x makes the deviation
   crank restore the pure target; 11 tests). Its resize also runs
   async on the maker ladder (deviation leash, begin/finalize/retry,
   one resize owner at a time; +4 tests, suite 229 pass / 1 skipped;
   crank cadence in `docs/RUNBOOK_V2.md` §2). Enabling it with any
   thresholds remains the owner's recorded sub-decision. A
   multi-week acceptance with the intelligence enabled
   (`test/AcceptanceIntelligenceV2.t.sol`, 1 test, suite 230 pass /
   1 skipped) then walked seven epochs with user flows between
   batches — take-profit steps, the batch resizing to cut exposure,
   funding of both signs, the V-reversal stop banking the fall
   profit, a deposit at zero exposure, quiet sideways cranks and
   the 4-week time re-entry — against the emulated venue. The recorded
   owner sub-decisions (intelligence thresholds, deviation band,
   depeg pause, payout asset, insurance split) are consolidated as
   decision material in `docs/OWNER_DECISIONS.md` (2026-12-15):
   shipped defaults, options, measured costs and a recommendation
   each, none adopted and none blocking — deciding nothing keeps the
   pure weekly -1x defaults. The decision council then adopted all
   five on 2026-12-15 (proponent vs adversary, judged by net profit
   when BTC falls): stop-only intelligence thresholds shipped as
   `adoptedIntelligenceParams()` (no take-profit cut — fall mean
   +31.2% vs combined +27.0%, continued fall +130.2% kept in full),
   10% deviation band, depeg deposit pause at q < 0.98, stablecoin
   payout with BTC opt-in, and 25% of fees to insurance — the last
   three set at deploy by `script/DeployV2.s.sol`
   (`docs/OWNER_DECISIONS.md`).

- [ ] Implement the GMXAdapter (TODOs listed in
  `contracts/adapters/GMXAdapter.sol`): orders, position reading,
  PnL with mark price, funding, async execution.
- [ ] Hyperliquid alternative via its own adapter, comparing fees,
  liquidity and latency with GMX. No Hyperliquid adapter exists yet —
  not even a stub (adversarial finding M7, disposed 2026-12-11):
  choosing Hyperliquid first also requires a bridge + margin-account
  custody design and a written fallback if the bridge or the
  centralised sequencer halts, before Phase 2 code; the ~1-block
  execution claim covers execution inside Hyperliquid only, not
  getting margin there or back for BTC redemption.
- [ ] Adapter integration tests on a fork, including order execution
  failure and price gap.
- [x] Decide the collateral — decided 2026-12-15: USDC (see the approved
      direction above). The wBTC/tBTC question is superseded; the legacy
      vault still only accepts 8-decimal collateral and reverts
      `WrongDecimals` otherwise, which the redesign replaces.

## Phase 3 — Security and governance

- [ ] Full external audit (vault, token, adapters) and fixing of the
  findings; a second audit after relevant changes.
- [ ] Bug bounty.
- [ ] Governance with timelock: replace the owner with a multisig, then with a DAO;
  fees and parameters with an execution delay.
- [ ] Public on-chain proof of reserves and a dashboard for NAV, short and funding.

## Phase 4 — Public testnet and, only then, mainnet

- [ ] Deploy on Arbitrum testnet, with small amounts and monitoring.
- [ ] Observation period with real rebalances and a public report.
- [ ] Only move to mainnet if: real adapter tested on a fork, audit
  complete, governance with timelock active and exposure limits defined.
- [ ] Launch with a low NAV cap, increasing gradually.

## What this roadmap does not promise

There is no date, expected return, exchange listing, partnership or contracted audit.
Each phase only starts once the previous one is verified.

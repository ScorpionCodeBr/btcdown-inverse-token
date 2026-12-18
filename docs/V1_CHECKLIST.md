# v1.0 closing checklist — BTCDOWN (adopted design)

Denominator: v1.0 reachable with code, documentation, simulation and
labelled emulation only ("só nós e código"). Real venue, audit, testnet,
mainnet, real money and external actors are post-v1.0 limits, never gates.

## Done against the emulated venue
- [x] USDC collateral, 1x short, weekly batching, lazy settlement
      (`BTCDownVaultV2`, docs/REDESIGN_USDC_1X.md, docs/WEEKLY_BATCH.md)
- [x] Maker execution by deviation, async ladder, notional reconciliation
      gate incl. bucket-sum and known-orders (docs/MAKER_EXECUTION.md,
      docs/RECONCILIATION_GATE.md)
- [x] Insurance fund (25% fee split), depeg deposit pause (q<0.98),
      opt-in BTC exit swap — mechanisms shipped, values council-adopted
- [x] Parameter calibration in labelled emulation (docs/CALIBRATION.md)
- [x] Win-in-the-fall / stop-in-the-rise intelligence measured vs pure
      weekly -1x incl. whipsaw/funding (docs/INTELLIGENCE.md), implemented
      opt-in and off by default, async maker resize, crank cadence in
      docs/RUNBOOK_V2.md
- [x] Multi-week end-to-end acceptance, pure and intelligence-enabled
      (docs/ACCEPTANCE.md)
- [x] Local operational package: DeployV2 (anti-mainnet guard) + runbook
- [x] Five sub-decisions adopted by decision council: stop-only
      intelligence, 10% band, depeg pause q<0.98, stablecoin payout,
      25% insurance split (docs/OWNER_DECISIONS.md)
- [x] Docs consistency sweep: README/README.pt-BR/WHITEPAPER lead with the
      adopted design; legacy wBTC/2x/daily labelled history only

## Remaining for 100%
- [x] Final full-suite + simulation re-verification (2026-12-15,
      fresh clone): simulation exit 0, reference OK (BTC -50% => NAV
      US$ 135,000, DOWN US$ 150); forge 230 passed / 0 failed /
      1 skipped; personal-data scan of the tracked tree clean
      (no owner name in tracked files; exclusions untracked)
- [x] Human-use pass (2026-12-15): fresh clone + corrected quickstart
      (both pinned deps — `forge-std` was missing from every install
      instruction) + simulation + suite all pass; RUNBOOK_V2 deploy
      exposed the size limit below
- [x] Shrink/split `BTCDownVaultV2` below the EIP-170 runtime limit
      (2026-12-15): subsystems extracted into six external libraries
      under `contracts/libraries/` (accounting/NAV 4,487 B, gate
      4,440 B, intelligence 2,614 B, cranks 16,763 B, settlement
      15,738 B, flows 4,582 B), delegatecalled over one `State`
      storage struct; vault runtime 32,779 -> 10,176 bytes
      (optimizer_runs 200), every contract under the 24,576 limit,
      external ABI byte-identical, suite 230 passed / 0 failed /
      1 skipped with no test edits. Fresh anvil deploy via
      `script/DeployV2.s.sol` succeeds **without**
      `--disable-code-size-limit` (Foundry deploys and links the
      libraries automatically); on-chain codesizes match the build

- [x] Total redemption after a profitable fall settles and pays in
      full (2026-12-15): the AI human-use pass found the emulated
      venue credited realized PnL to the margin bucket with no
      counterparty paying it in tokens, so a full exit after BTC
      halved (NAV US$ 135,000 vs US$ 90,000 of mock tokens) reverted.
      `MockLazyPerpAdapter` now settles realized PnL/funding/fees in
      mock tokens against a labelled counterparty (profit minted in,
      losses paid out to the sink), the margin bucket is token-backed,
      and `test/TotalRedemptionAfterProfit.t.sol` pins both the profit
      exit (pays 135,000) and the loss exit (pays 45,000, counterparty
      receives 45,000). Suite 232 passed / 0 failed / 1 skipped

- [x] Emergency close survives the weekly settlement (2026-12-16,
      AI re-verification finding A2): `emergencyClose` sets an
      `emergencyClosed` state the settlement respects — flows price
      at the unhedged NAV, the batch targets a zero short, and only
      the owner's `resumeHedge()` lets the next settlement reopen.
      Suite 233 passed / 0 failed / 1 skipped

- [x] Orphan residual at zero supply sweeps to insurance
      (2026-12-16, AI re-verification finding A1): a full redemption
      at an unchanged price pays 89,910 of 90,000, the retained
      US$ 90 fee sweeps to the insurance fund in the same batch
      (sync and async paths), NAV and short go to zero, and the
      next dust depositor mints at ~US$ 100 instead of capturing
      the residual at US$ 190.19. A negative residual is absorbed
      by insurance; uncovered debt settles terminally with deposits
      refunded. Suite 235 passed / 0 failed / 1 skipped

- [x] No phantom NAV in a depeg bootstrap (2026-12-16, AI
      re-verification finding A3): emulated margin is tracked in
      collateral units and marked at the same q as vault cash, USD
      bucket moves settle in amount/q units, and DeployV2 wires the
      q oracle into the adapter. Bootstrap at q = 0.5 (90,000 units)
      reads NAV US$ 45,000, not US$ 65,250; full redemption in the
      depeg pays the marked value; a later depeg to q = 0.87 marks
      cash and margin to NAV US$ 78,300 (scenario 25). Suite 238
      passed / 0 failed / 1 skipped

- [x] Permissionless mock hooks closed (2026-12-16, AI
      re-verification finding A4): every NAV-moving hook on
      MockLazyPerpAdapter is operator-only (deployer, immutable) and
      MockOracle.setPrice is deployer-only, so a third party cannot
      inflate NAV through funding/margin/prices and redeem against
      holders; DeployV2 deploys only on local chains (anvil 31337,
      hardhat/ganache 1337) — public testnets revert too, not just
      mainnets. Suite 241 passed / 0 failed / 1 skipped
      (test/PermissionlessHooksV2.t.sol replays the A4 exploit).

- [x] Executable end-to-end runbook flow (2026-12-16):
      `script/runbook_e2e.sh` runs docs/RUNBOOK_V2.md against a
      fresh anvil — deploy, 90,000 mock-USDC deposit, settle, claim
      899.1 DOWN, BTC halved (NAV US$ 134,966.25, DOWN US$ 150.11),
      full redemption next epoch pays 134,831.28 mock USDC, all
      asserted. Executing it found the runbook omitted refreshing
      the collateral oracle q before settlement (`StalePrice`);
      RUNBOOK_V2 now says refresh all three reads.

- [x] Human-use pass repeated (2026-12-16, independent AI agent, fresh
      clone, project instructions only): simulation reference OK
      (169 scenarios), suite 241 passed / 0 failed / 1 skipped,
      `script/runbook_e2e.sh` deposit 90,000 -> 899.1 DOWN, BTC -50%
      NAV US$ 134,966.25 / DOWN US$ 150.11, full redemption pays
      134,831.28 mock USDC. Seven non-blocking documentation frictions
      found (PATH/install notes, `--no-commit`, stale repo tree,
      pt-BR quickstart/counts, legacy framing, runbook dev key) —
      fixed in the same round.

- [x] Adversarial re-verification pass repeated (2026-12-16): first
      run FAILED with two executed blockers — B1 insurance earmark
      denominated in USD let the owner withdraw extra collateral
      units during a depeg and capture the holders' repeg recovery
      (US$ 9,500 of US$ 90,000), B2 a lying exit-swap router consumed
      the claim while delivering 0 BTC. Both fixed the same round:
      insurance tracked in collateral units marked at q (fee split
      and orphan sweep convert at the settle mark), BTC claim
      measures the recipient's actual balance delta. Regression
      tests in test/Pass2BlockersV2.t.sol; suite 244 passed /
      0 failed / 1 skipped. Six non-blocking findings (emergency
      close in deep loss, maker residual to zero, crank liveness,
      boundary whipsaw, constructor wiring traps, stale RISKS.md)
      recorded for hardening; they do not gate v1.0.

- [x] Adversarial pass repeated again (2026-12-16): B1/B2 confirmed
      closed, one new blocker B3 — a router delivering BTC while
      pulling no collateral kept a live allowance over the payout
      and could drain vault cash later. Fixed same round: allowance
      zeroed after the swap and the pulled collateral delta must
      equal the payout exactly; regression test added, suite
      244 passed / 0 failed / 1 skipped.

- [x] Adversarial re-verification pass repeated a second time
      (2026-12-16, independent AI agent, fresh clone of 224ba5a):
      PASSED, no blockers. B1/B2/B3 confirmed closed with executed
      evidence, including neighbouring variants (router pulling
      half/extra, kickback to the vault, reentrancy into
      claim/settle/deposit/insurance/emergency paths, insurance
      withdrawal through depeg/repeg, donation-inflation attack,
      permissionless hooks). Simulation exit 0 (169 scenarios,
      reference OK), suite 244 passed / 0 failed / 1 skipped,
      runbook e2e pays 134,831.28 after BTC -50%; the pass's own
      35 adversarial tests all pass (279 total in its clone).
      Owner criterion measured: -50% fall pays 134,864 of 90,000
      on-chain, continued -60% fall +130.2% with stop-only, stop
      zeroes exposure on +15% rebound and +20% direct rise, quiet
      sideways. Three non-blocking findings recorded for hardening
      (insolvent close on the emulated venue when debt exceeds
      margin+cash at NAV <= 0, insurance earmark seniority by
      design, stale NatDoc) — they do not gate v1.0.

**v1.0 is closed: 100%** of the "só nós e código" denominator —
human-use pass and adversarial re-verification pass both passed
with executed evidence (2026-12-16). Hardening continues; the
limits below remain post-v1.0, never gates.

Post-v1.0 hardening since closure: RISKS.md leads with the adopted
design's risks (legacy labelled); the insolvent-close finding is
closed — `closeAll` on the emulated venue caps settlement at the
posted margin and writes down the excess (`InsolventCloseWriteDown`)
instead of reverting and leaving the short open at NAV <= 0, with
regressions in test/MockLazyPerpAdapter.t.sol (funding owed
US$ 100,000 on US$ 90,000 margin writes down US$ 10,000; BTC +110%
writes down US$ 9,000; suite 246 passed / 0 failed / 1 skipped).
The stale-NatDoc finding is also closed: vault/library comments no
longer call the five sub-decisions open/undecided — they state the
adopted values (insurance 25%, depeg q < 0.98, stablecoin payout,
stop-only `adoptedIntelligenceParams()`) and that 0/disabled is only
the unwired constructor state before DeployV2/enable runs. Comment
only, no behaviour change. The last recorded non-blocking item —
insurance earmark seniority, by design — is now pinned by an
executed regression (`testSeguroSeniorSobreviveAoNavTerminal`):
BTC +100% zeroes holder NAV, the US$ 1,045 earmark survives
outside NAV (no automatic top-up of the shortfall) and remains
withdrawable. Writing that test exposed a real stranding bug:
the pre-close margin top-up posted the earmark cash to the venue
and nothing pulled the residual back, so `withdrawInsurance`
reverted on free cash after a terminal/emergency close;
`pullResidualMarginToCashInternal` now sweeps residual margin
back to vault cash (claimable payouts + earmark) after both
full-close paths. Suite 247 passed / 0 failed / 1 skipped. No
recorded non-blocking findings remain open. The sibling sweep path
is now pinned too (`testSeguroSacavelAposEmergencyClose`): after
`emergencyClose` with holder NAV intact, the US$ 1,045 earmark is
back in vault cash and withdrawable in full. Suite 249 passed /
0 failed / 1 skipped. Double claim is pinned too
(`testClaimDuploReverteSemMoverSaldo`): a settled epoch pays each
user exactly once — the second claim reverts `AlreadyClaimed` on
both legs without moving any balance, and a user who queued
nothing reverts `NothingQueued`. Suite 250 passed / 0 failed /
1 skipped. Epoch order/timing guards are pinned too
(`testSettleForaDeOrdemOuAntesDoFimReverte`): neither the
synchronous settle nor the async begin prices a future epoch
(`EpochOutOfOrder`) or the current epoch before it ends
(`EpochNotEnded`), state untouched, and the same epoch settles
normally at its end. Suite 251 passed / 0 failed / 1 skipped.
Hidden-client UX pass (2026-12-16, three personas on a clean clone):
no new value-loss flaw (donation-inflation re-checked by calculation:
18-decimal DOWN plus weekly batch pricing bounds rounding theft to
dust); medium UX findings fixed — `simulate.py --summary/--help`
(unknown flags error instead of silently running all 169 scenarios),
on-chain `previewDeposit`/`previewRedemption`/`claimPreview` views so
a user sees amounts before signing, plain-language runbook preflight
errors, and `forge install --no-git --shallow` so the quickstart no
longer stages submodules into the user's git tree. Suite 274 passed /
0 failed / 1 skipped.

## Post-v1.0 honest limits (not gates, not waiting on anyone)
Real perp adapter/venue behaviour, external audit, public testnet,
mainnet, governance/timelock, and the pre-fixed forward readings
(calendar time; docs/REAL_HISTORY.md). Real-history replay is no
longer a limit: done 2026-12-17 on 2020-2026 prices and settled
proxy funding, opening/closing deltas charged; the design venue's
own funding enters only through the forward register. Unpaid cranks
remain an open incentive gap, counted there. The five
parameter sub-decisions are adopted (docs/OWNER_DECISIONS.md).

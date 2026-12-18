# Runbook — BTCDOWN V2 local/emulated operation

Operational package for the adopted redesign (USDC collateral, 1x short,
weekly batching; approved 2026-12-15). Everything here runs against the
emulated venue (`MockLazyPerpAdapter`): no mainnet, no real money, no
real venue. A real adapter, audit, testnet and mainnet are post-v1.0
limits, not steps in this runbook. The legacy `script/Deploy.s.sol`
wires the superseded wBTC / 2x / daily vault and is kept as history.

## 1. Deploy locally

```bash
anvil   # terminal 1, local chain 31337
forge script script/DeployV2.s.sol \
  --rpc-url http://127.0.0.1:8545 --broadcast --non-interactive \
  --private-key 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80   # terminal 2
  # ^ anvil's well-known dev account #0 key — local only, never use elsewhere
```

No size-limit flags: since the external-library split (2026-12-15,
`contracts/libraries/Vault*Lib.sol`, delegatecall over one `State`
storage struct) `BTCDownVaultV2` runtime bytecode is 10,176 bytes at
the shipped optimizer settings and the largest library
(`VaultCrankLib`) is 16,763 bytes — every contract under the EIP-170
limit of 24,576, down from the vault's previous 32,779. Foundry
deploys and links the six libraries automatically before the script
runs (they appear first in the broadcast output); verified on a fresh
anvil without `--disable-code-size-limit`, on-chain codesizes
matching the build. Size is not mainnet readiness: the adapter here
is still the emulated venue.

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
The intelligence is NOT enabled as a deploy step. Real-history
evidence (docs/REAL_HISTORY.md, 2026-12-17) shows the stop-only rules
can miss the fall the product is judged on, so it ships off and stays
off unless the owner explicitly decides otherwise on that evidence:
only then, after the first settlement makes the hedge live,
`enableIntelligence(adoptedIntelligenceParams())`
(`disableIntelligence()` restores pure -1x).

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
   Refresh ALL THREE reads (BTC oracle, collateral oracle q, venue
   mark): after a week of chain time the q oracle is stale too and
   settlement reverts `StalePrice` (found by executing this runbook
   end to end, 2026-12-16).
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
reopens by itself: the deviation crank reverts, and the weekly
settlement prices flows at the unhedged NAV while targeting a zero
short (`emergencyClosed()` reads true). Only the owner's
`resumeHedge()` clears the emergency state, and the short then
reopens at the next weekly settlement — never in the resume call
itself. Treat any use as an incident: record the gate state, NAV,
notional and oracle reads before and after.

## 5. Verification

Prerequisite on a fresh clone: install the pinned dependencies first
(`forge install --no-git --shallow OpenZeppelin/openzeppelin-contracts@v5.0.2 foundry-rs/forge-std@v1.9.4`),
and make sure `forge` is on your PATH (`export PATH="$HOME/.foundry/bin:$PATH"`).

```bash
python3 simulation/simulate.py   # reference: -50% => NAV 135k, DOWN 150
forge test                       # full suite incl. test/DeployV2.t.sol
forge test --match-contract AcceptanceV2Test   # multi-week acceptance
bash script/runbook_e2e.sh       # this runbook, executed end to end
```

`script/runbook_e2e.sh` starts a fresh anvil, deploys via DeployV2,
queues a 90,000 mock-USDC deposit, settles and claims 899.1 DOWN,
halves BTC (operator moves oracle + venue mark), checks NAV
≈ US$ 134,966 / DOWN ≈ US$ 150.11, then redeems in full in the next
weekly batch and checks ≈ 134,831 mock USDC paid out. It asserts
each number and exits non-zero on any mismatch (verified
2026-12-16).

`docs/ACCEPTANCE.md` describes the four-epoch acceptance run this
runbook mirrors. Nothing here promises a return, an audit, a venue or
a launch date.

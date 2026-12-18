# Architecture — BTCDOWN Inverse

> **Adopted design (2026-12-15), described first below:** dollar-stablecoin
> (USDC) collateral, a 1x short target, weekly batched mint/redemption,
> lazy settlement, maker execution by deviation and a notional
> reconciliation gate. It is implemented as `BTCDownVaultV2` plus
> `contracts/libraries/`, against an **emulated** venue only. The legacy
> Phase 1 MVP (wBTC collateral, 2x short, full settlement on every
> operation) is superseded as a product design and kept, clearly labelled,
> at the end of this file. Companion docs: `docs/REDESIGN_USDC_1X.md`,
> `docs/WEEKLY_BATCH.md`, `docs/LAZY_SETTLEMENT.md`,
> `docs/MAKER_EXECUTION.md`, `docs/RECONCILIATION_GATE.md`,
> `docs/RUNBOOK_V2.md`; evidence in `docs/REAL_HISTORY.md`. Where a doc
> and the code disagree, the code is what this file describes.

## Phase 2 (adopted): USDC collateral, 1x short, weekly batch

DOWN is an elastic-supply ERC-20 whose price is vault NAV divided by
supply. The vault holds 6-decimal dollar-stablecoin collateral and targets
a perpetual short whose notional equals the NAV (1x), so between resets
the model NAV is `nav0 * (2 - P/P0)` before funding, fees and depeg
marking. A pure `1/P` price cannot be backed with finite collateral and
is not promised; no return is promised either. The volatility decay of a
reset -1x product remains — the package removes execution bleed, not
decay. There is no mainnet deployment, no real money, no real venue
adapter and no independent audit.

```
                 BTC/USD oracle (8 dec) ----+
                 stablecoin mark q (8 dec) --+--> gates / pricing
                                             |
User --queueDeposit (stablecoin escrow)-->  v
User --queueRedemption (DOWN escrow)----> BTCDownVaultV2 ---- mint/burn ----> DOWN (ERC-20)
                                             |   ^
        claim: stablecoin (default) <--------+   |
        claimInBtc: opt-in exit swap <--- IExitSwap (unset until wired)
                                             |
                          delta resize only  v
                                     ILazyPerpAdapter
                                     (emulated venue today:
                                      MockLazyPerpAdapter)
                                     buckets: margin, unrealized PnL,
                                     accrued funding, pending fees
```

Anyone may crank settlement and adjustments; the owner only wires the
adapter/exit swap once, sets the insurance split and depeg threshold,
enables/disables the opt-in intelligence, and closes/resumes the hedge in
an emergency.

### Contracts (Phase 2)

| Contract | Role |
|---|---|
| `contracts/BTCDown.sol` | ERC-20 DOWN. Only the vault set once by `setVault` (then locked) can mint and burn. |
| `contracts/BTCDownVaultV2.sol` | The vault: types, state, events/errors, owner and reentrancy gates, and the external ABI. Subsystems live in external libraries, delegatecalled over one `State` storage struct, so the runtime fits EIP-170. |
| `contracts/libraries/VaultAccountingLib.sol` | Epoch clock, cash, the single NAV identity, DOWN price, target notional, drift/leverage reads, insurance, depeg pause, cash/margin rebalancing. |
| `contracts/libraries/VaultGateLib.sol` | Reconciliation-gate measurement (`gateState()`), the pricing snapshot, drift, bucket-sum and PnL cross-checks. |
| `contracts/libraries/VaultSettlementLib.sol` | Weekly batch settlement: synchronous `settleEpoch`, async maker-ladder begin/finalize/retry, restatement, terminal epochs, applying flows. |
| `contracts/libraries/VaultCrankLib.sol` | Intra-epoch deviation crank and intelligence resize cranks (sync and async), emergency close. One owner of the resize at a time. |
| `contracts/libraries/VaultIntelligenceLib.sol` | Opt-in exposure state machine (off by default; see below) and its adopted stop-only parameters. |
| `contracts/libraries/VaultFlowsLib.sol` | Queue, cancel, claim (stablecoin or opt-in BTC), previews and exit-swap quote. |
| `contracts/interfaces/ILazyPerpAdapter.sol` | Lazy-settlement venue interface: bucket reads, actual notional/size/entry, delta-only `resizeShort`, `placeMakerResize`/`advanceExecution`, margin deposit/withdraw, `closeAll`. |
| `contracts/interfaces/IExitSwap.sol` | Opt-in stablecoin-to-BTC exit swap: `quoteBtcOut`, `swapExactIn` under the redeemer's `minBtcOut`. No venue is chosen by the interface. |
| `contracts/interfaces/IOracle.sol` | 8-decimal price with update time and freshness. The vault takes two instances: BTC/USD and the collateral mark q. |
| `contracts/ChainlinkOracle.sol` | `IOracle` adapter over an 8-decimal feed, rejecting non-positive/incomplete rounds and, on an L2, a down or recently recovered sequencer (3,600-second grace). Available to wire; the deploy script takes oracle addresses from the environment and otherwise uses mocks. |
| `contracts/adapters/MockLazyPerpAdapter.sol` | The emulated venue: disjoint buckets, delta-only resizes, the maker ladder, operator-only test hooks. Emulation, not a venue quote. |
| `contracts/mocks/MockUSDC.sol`, `MockExitSwap.sol`, `MockOracle.sol` | 6-decimal fake stablecoin; emulated exit swap with a flat, test-set impact haircut; controllable oracle. Tests only. |

### Parameters, as the code has them

Hard constants in `BTCDownVaultV2`: `EPOCH_LENGTH = 7 days`,
`MAX_PRICE_AGE = 1 hours`, `MAX_DIVERGENCE_BPS = 100` (1%),
`MAX_FEE_BPS = 10` (0.10%; the constructor enforces only this ceiling, no
floor), `RESTATEMENT_GRACE = 24 hours`. Collateral must have exactly 6
decimals; the deviation band must be non-zero and below 10,000 bps.
Cutoff, fee, initial DOWN price, cash buffer, drift band, dust and
deviation band are immutable constructor parameters. The deploy-script
defaults (`script/DeployV2.s.sol`, all overridable by environment) are:
cutoff 1 hour before epoch end, fee 10 bps each way, initial DOWN price
US$ 100, cash buffer 1,000 bps (10% of NAV), drift band 100 bps, dust
US$ 10, deviation band 1,000 bps (10%), depeg deposit-pause at
q < 0.98, insurance split 2,500 bps (25% of fees), emulated maintenance
500 bps. The depeg threshold and insurance split are set by the deploy
script after construction; a bare constructor leaves both at 0
(disabled/unwired), which is a wiring state, not a design choice.
Sub-decision record: `docs/OWNER_DECISIONS.md`.

### Weekly epochs, escrow and cutoff

Epochs run back to back from the deployment anchor, 7 days each, and
settle strictly in order. `queueDeposit` escrows stablecoin;
`queueRedemption` escrows DOWN, which stays in total supply — its owner
keeps the price exposure — until burned at settlement. Queued collateral
is never NAV. A request submitted at or after the cutoff
(`epochEnd - cutoffSeconds`) automatically belongs to the next epoch and
is never priced in the closing one; cancellation is possible only before
the cutoff, after which a request is firm. New deposit queueing pauses
while a wired depeg threshold is breached or q cannot be verified fresh,
and after a restated (off-target) batch until an in-band resize;
redemption queueing never pauses on either.

### NAV and lazy buckets

One identity, computed one way, for pricing, the short target and
reporting (`VaultAccountingLib.navUsdInternal`):

```
navUsd = cashUsd + marginUsd + unrealizedPnlUsd + accruedFundingUsd
         - pendingFeesUsd - insuranceFundUsd
```

Cash is the vault's stablecoin balance marked at q, excluding queued
escrow and reserved claim payouts (signed: a reserve can temporarily
exceed the balance, and clamping would overstate NAV). The venue buckets
are disjoint: margin, unrealized PnL at the venue mark, funding accrued
since the credit watermark, and fees owed but not yet deducted. A venue
event moves value between buckets exactly once, so a bucket move never
changes NAV. Pricing reads the buckets; it never forces a realization,
swap or transfer just to know the price — there is no
`settlePnl`/`settleFunding` on the Phase 2 pricing path. Resizes trade
only the delta from the venue's *actual* notional, never close/reopen: an
increase re-weights the entry and realizes nothing, a decrease realizes
the closed fraction pro-rata into margin. A dust delta is
success-with-no-order. `navUsd()` is a reporting read without freshness
checks; settlement enforces them before pricing anything. After flows,
cash is rebalanced toward reserved payouts plus the cash buffer plus the
insurance earmark, drawing only on available (withdrawable) margin and
reverting rather than under-reserving claims.

### Pricing snapshot and reconciliation gate

Nothing prices through a bad read (`VaultGateLib`). The snapshot requires:
fresh (at most 1 hour old, not future-dated) BTC oracle, collateral q and
venue mark; venue mark within 1% (`MAX_DIVERGENCE_BPS`) of the BTC oracle
— beyond that, pricing reverts with `PriceDivergence`; note this is
mark-versus-oracle, as Phase 2 wires one BTC oracle, not the legacy dual
oracle; no pending resize order (pending is not filled), and an order the
vault never placed is a mismatch (`UnknownOrder`); the venue margin
bucket agreeing with its independent collateral-balance read; and
reported unrealized PnL agreeing with `size * (entry - mark)`. Both
agreement tolerances are the larger of US$ 1 and 1 bp of NAV — rounding
room, not disagreement room. Release additionally requires the actual
notional within `max(driftBandBps * target / 10,000, dustUsd)` of target.
`gateState()` exposes every measured value without reverting, so any
holder can reproduce the verdict. If drift stays outside the band,
`restateEpoch` releases the batch at its struck price only after the
24-hour grace, pauses new deposit queueing until an in-band resize, and
never passes an accounting mismatch.

### Settlement, maker/taker execution and claims

Two paths share one pricing core. `settleEpoch` is synchronous (the
mock's immediate fill). The async path prices and applies flows in
`beginEpochSettlement`, places the delta on the maker ladder, and keeps
claims locked until `finalizeEpochSettlement` reconciles the venue's
actual notional in band; a ladder that ends unfilled is retried
permissionlessly (`retryEpochResize`), re-targeted at the then-current
NAV, and later epochs cannot price ahead of an unreleased batch. On the
emulated venue the ladder rests post-only on the non-crossing side,
reprices toward the mark (offset halving, never crossing) via the
permissionless `advanceExecution` crank, escalates to taker under a
slippage cap at the trigger deadline, and cancels on a stale mark; its
starting parameters in `MockLazyPerpAdapter` (2 bps offset, 15/30-minute
batch/deviation rests, 1/2-hour escalations, 10 bps slippage cap,
1.5/4.5 bps maker/taker fees into the pending-fees bucket) are simulation
parameters, not venue quotes, and the synchronous mock resize charges no
fee. The batch price is NAV/supply (the initial price for an empty vault),
with the mint/redemption fee applied per flow; price and q are struck
once, so claims are never repriced at claim time. A terminal epoch
(NAV at or below zero with holders, or negative) mints nothing, refunds
deposits in full and closes the short best-effort.

`claim(epoch)` pays minted DOWN and/or the stablecoin payout — the
default payout asset — and unclaimed amounts do not expire into the
vault. `claimInBtc(epoch, minBtcOut)` is a per-claim opt-in through a
router wired once by the owner (unset until a real venue exists, so
payouts are stablecoin-only today): the redeemer bears the swap cost, and
the vault measures the recipient's actual BTC balance delta and the exact
collateral pulled, clearing the allowance, so a lying or under-delivering
router cannot consume a claim.

### Deviation crank, intelligence, insurance, emergency

Between batches, if BTC has moved strictly more than the deviation band
from the last resize reference, anyone may resize only the delta back to
target (`adjustForDeviation`, or the async ladder pair). Queued flows are
not settled and the epoch clock does not move: this bounds leverage drift
without creating a faster exit lane. A priced-but-unreleased batch, a
pending deviation ladder and a pending intelligence ladder each block the
others — one owner of the resize at a time.

The win-in-the-fall / stop-in-the-rise intelligence is an **opt-in
exposure state machine, disabled by default**; while disabled the target
is exactly the pure weekly -1x, and it is not enabled routinely (the
2026-12-17 real-history evidence shows the stops can miss the fall;
`docs/REAL_HISTORY.md`, `docs/OWNER_DECISIONS.md` #1). Enabling is
owner-only, over a live hedge, with every threshold passed explicitly.
The shipped stop-only parameters (`adoptedIntelligenceParams()`) cut
nothing on take-profit falls, cut exposure to 50%/0 on adverse rises of
10%/20% from cycle entry and on rebounds of 7.5%/15% from the trough
after a fall of at least 10%, restore the take-profit level on a trough 2% below the reversal-cut trough, and re-enter by
time after 4 weeks at a weekly batch. Cycle state exists only at cranked
prices and persists across batches, which then resize to the current
exposure instead of restoring 1x. With it on, DOWN is path insurance on a
-1x core, not a faithful -1x in a rise.

The insurance fund is an earmark in collateral units, held as vault cash,
marked at q and excluded from NAV: funded by the wired share of fees and
by anyone's `depositInsurance`, withdrawable by the owner only up to the
earmark and free cash, so holder money cannot leave through that path.
`emergencyClose` (owner) closes the short without reconciliation gates;
settlement then prices at the unhedged NAV and targets a zero short until
`resumeHedge`, and nothing reopens by itself.

### Cranks are unpaid, and other honest limits

- **Liveness is an assumption, not a mechanism.** Settlement, deviation,
  ladder advance/finalize/retry and intelligence calls are all
  permissionless and none is paid. If nobody calls, the pure design
  degrades to weekly-only and the intelligence never fires. Options are
  measured, none adopted, in `docs/CRANK_INCENTIVES.md`.
- The venue is emulated. No real adapter, venue choice, margin-custody or
  bridge path, liquidation engine, testnet or mainnet deployment, real
  money, launch caps, or independent audit exists; each needs its own
  express decision by the author. Mock fills, fees, maintenance and exit
  impact are labelled starting parameters.
- Phase 2 reads one BTC oracle plus the venue mark (1% divergence gate)
  and q; the vault constructor reverts `WrongDecimals` unless both
  oracles answer in 8 decimals. No TWAP, no second BTC source.
- Weekly batching means entry and exit wait for the batch; the deviation
  crank defends margin intra-week only if somebody cranks it.
- Forward readings are calendar time and are never anticipated;
  thresholds are not re-tuned on the data that judges them.

---

## Phase 1 legacy (superseded, kept for history)

Everything below describes the original MVP — wBTC collateral, 2x short,
full settlement on every operation, redemption always in BTC. It is not
the adopted design, its contracts (`BTCDownVault`, `IPerpAdapter` and
their mocks/stubs) are not the Phase 2 path, and its numbers and
deferred-decision notes are historical. It is preserved because the
failure modes it documents (unsettled PnL, funding leakage between
holders, breaker anchoring) are what the lazy buckets, batching and gate
above were designed against.

### Overview

The system has 4 parts: the DOWN token, the vault, the oracle and the perp adapter.
The vault is the only one that can mint and burn DOWN. The adapter is pluggable: the
vault doesn't know whether the short is on GMX, Hyperliquid or a mock — it just
calls `adjustShort`, `closeAll`, `settlePnl` and `settleFunding`, and reads
notional, entry and pending funding.

```
User --deposits wBTC--> Vault --minting--> DOWN (ERC-20)
   ^                          |  (short 2x the NAV via adapter)
   |                          v
   +--redeems wBTC <--- Decentralized perp (GMX v2 / Hyperliquid)
   Chainlink/Pyth BTC/USD oracle --> Vault (price, rebalancing)
```

### Contracts

| Contract | Role |
|---|---|
| `contracts/BTCDown.sol` | ERC-20 DOWN, mint/burn only by the vault. |
| `contracts/BTCDownVault.sol` | Core: deposit/mint, burn/redeem, NAV, rebalance, pause, fees, insurance. |
| `contracts/interfaces/IOracle.sol` | BTC/USD price, 8 decimals, with freshness. The vault reads two sources (primary and secondary) and rejects divergence greater than 1%. |
| `contracts/ChainlinkOracle.sol` | `IOracle` adapter over a Chainlink Data Feed (8 decimals, reverts on a non-positive answer or an incomplete round, `answeredInRound < roundId`); on an L2 it also reads the Sequencer Uptime Feed and reverts while the sequencer is down, within the 1-hour grace period after it recovers, or on an incomplete round of the uptime feed. |
| `contracts/interfaces/IPerpAdapter.sol` | Pluggable interface for the perpetual short. |
| `contracts/adapters/MockPerpAdapter.sol` | Simulated perp, functional, for tests. |
| `contracts/adapters/GMXAdapter.sol` | Stub: all functions revert, with TODOs. |
| `contracts/mocks/MockOracle.sol` | Controllable oracle for tests. |
| `contracts/mocks/MockWBTC.sol` | Fake wBTC, 8 decimals, for tests. |

### Flows

**Mint (deposit).** The user approves wBTC and calls `deposit(amount)`. The vault
(1) settles the PnL and funding up to the current price (`_settle`: records the live NAV
and resets the reference to the current price), (2) calculates the USD value
of the deposit, (3) mints DOWN at the current price less the 0.10% mint fee,
(4) adds the value to the stored NAV and (5) adjusts the short to 2x the NAV.

**Redemption (redeem).** The user calls `redeem(downAmount)`. The vault settles,
calculates the USD value, converts it to wBTC at the current price less the 0.10%
redemption fee, burns the DOWN, transfers the wBTC and readjusts the short to 2x
the remaining NAV. Redemption is always in BTC, never in dollars. Settlement
includes `settlePnl` and `settleFunding`: the short's profit comes into wBTC in the
vault before payment, so redemption can be paid (see "Why
settle the PnL in wBTC" below), and accrued funding enters the NAV before
calculating the price — without it, whoever redeems escapes their share of the funding
to pay, or loses their share of the funding to receive (see "Why settle
funding on every deposit/redeem" below). If redemption zeroes the supply, the
remaining NAV (accumulated redemption fee, with no holders) is swept to
the insurance fund and the short is closed — without it, the next depositor
would capture the old holders' fees for free by minting at a fixed US$ 100.

**Rebalancing.** `rebalance()` (owner or keeper — see below) settles the PnL and the
perp's pending funding in wBTC (both inside `_settle`) and adds the realized value
to the NAV, resets the reference to the current price and readjusts the
short to 2x the NAV. Cadence: 1x a day, or hourly in high
volatility. The pending funding zeroes on settlement (`settleFunding`), so
the same funding is not added to the NAV twice — adding it without settling
would leave the NAV unbacked by wBTC and count the same value at every
rebalance. With no holders (supply zero), realized funding goes to the
insurance fund instead of the NAV: orphan funding only arises if it accrues
after a total redemption (redemption settles funding before paying),
and the next rebalance or close sends it to the fund — without
that, the next depositor would capture that value for free by minting at a
fixed US$ 100.

### Why settle on every deposit/redeem

Without settlement, a deposit made after the price moved would be added
to the old NAV on the wrong basis and the NAV would be distorted. After settlement
the factor (2 - P/P0) is 1, so adding or subtracting the USD value is exact.
The same applies to total redemption: the live NAV is captured before the burn,
because after burning everything the supply is zero.

### Why settle the PnL in wBTC (`settlePnl`)

The NAV from the formula already includes the short's profit or loss, but the
vault's wBTC balance only tracks the NAV if the PnL is actually settled in wBTC.
Without it, a redemption after a BTC fall would ask for more wBTC than the vault
has: with 1 BTC deposited at US$ 90,000 and BTC at US$ 45,000, redeeming
900 DOWN is worth US$ 135,000 = 3 BTC, but the vault would only have 1 BTC — redemption
would revert for insufficient balance. That is why `_settle()` calls
`perpAdapter.settlePnl(price)` on every deposit, redeem and rebalance:
the short's profit comes into wBTC in the vault and the loss goes out, and the vault's balance
starts tracking the NAV (BTC balance × P = NAV, apart from fees
and rounding). The loss withdrawn is limited to the vault's balance — on a real perp the position
is liquidated at about +50% in one period (margin in USDC, C1), long before the loss could
exceed the collateral at 2x the reference price. `closeAll` (emergency
close) also settles the PnL before zeroing the position, at the current price.
The vault approves the adapter in the constructor for the loss withdrawal; the
adapter is immutable and chosen at deploy.

### Why settle funding on every deposit/redeem

Perp funding accrues continuously between operations, but only enters the
NAV when it is settled in wBTC (`settleFunding`). If deposit and redeem
settled only the PnL, the mint and redemption price would exclude the accrued
funding — and whoever entered or exited would transfer value with the old
holders. Example (1 BTC deposited at US$ 90,000, BTC at US$ 45k, funding of
US$ 9,000 receivable): without settling funding on deposit, 1 BTC would mint
300 DOWN at US$ 150 (NAV of US$ 135,000) instead of 281.25 DOWN at US$ 160
(NAV of US$ 144,000) — the depositor would capture US$ 2,250 of the funding (25%
of it, their pro-rata share) when it was settled at the next
rebalance. In the opposite direction, with US$ 9,000 of funding to pay, a total
redemption would leave with 3 BTC instead of 2.8 BTC, leaving the debt to the
remaining holders (or to nobody, with supply zero). That is why `_settle()`
settles PnL and funding on every operation — deposit, redeem, rebalance
and emergency close — and the mint/redemption price always includes the
accrued funding. Cost of the design: the real adapter needs to support
frequent funding settlements (see TODO 10 of GMXAdapter); on GMX v2
funding is settled when reducing the position, so that needs its own design.
And the settlement is not free on a real perp: realizing PnL means closing
and reopening (part of) the position, at 0.05–0.07% position fee each way on
the 2x NAV notional — about 0.20–0.28% of the NAV per full settlement — plus
borrow fees, price impact and the USDC→wBTC swap for short profits (see
`docs/RISKS.md` §5). The mock settles for free, and neither the simulation
nor the fee model includes these costs.
Between operations, the NAV read (`currentNavUsd`) still doesn't include the funding
accrued since the last operation — it only enters when the next operation
settles it.

### Scale and precision

Oracle price: 8 decimals. Internal USD and DOWN price: 18 decimals.
wBTC: 8 decimals — enforced by the vault constructor (`WrongDecimals`),
which rejects a collateral token or either oracle with other decimals.
Initial DOWN reference price: US$ 100.

### Security (MVP)

Pausable (deposits, redemptions and rebalancing lock on pause),
ReentrancyGuard, Ownable, SafeERC20, checks-effects-interactions on redemption
(burn before transfer). Stale price (older than 1 hour, or with
a timestamp in the future) reverts with `StalePrice`.
Extreme emergency: `emergencyCloseAndPause()` closes the short and pauses.
It also works when the vault is already paused — pausing first to stop the
flows and then closing the short is the natural incident sequence, and an
unconditional `_pause()` at the end would revert `EnforcedPause` and roll
back the whole close, leaving the short open until the owner unpaused.
The close settles first (`_settle`, which settles PnL and funding).
After the close the NAV becomes the wBTC balance times the price
(see `currentNavUsd`), because with no short open the linear formula no longer
applies — without that, the NAV would keep following the open-short formula and, if the price
rose again, would go to zero with the vault full of BTC, locking the funds.
The vault stays paused until the owner calls `unpause()` — while paused,
deposit, redeem and rebalance revert, including redemption. Only after
`unpause()` does the first deposit, redeem or rebalance after the close
record that NAV and reopen the short at 2x.
Insurance fund: `insuranceFundWBTC` is bookkeeping on the vault's single
wBTC balance, not a segregated account. A short loss (or funding paid)
larger than the NAV backing eats the fund's wBTC, because the adapter
withdraws from the total balance, capped at it — that only happens once
the NAV is already zero (beyond 2x the reference price the loss exceeds
the collateral). `_settle` reconciles the fund to the actual balance
whenever the NAV is zero, so the public view never overstates what the
vault holds and `withdrawInsurance` for the full amount works.
Exposure limits: `setLimits` (owner only) caps a single deposit
(`maxDepositUsd`) and the total NAV (`navCapUsd`), both in USD with
18 decimals and 0 = no limit by default — the launch values are a
governance decision, not baked into the contract. The check runs in
`deposit()` after `_settle`, against the live NAV, and reverts
`DepositTooLarge` / `NavCapExceeded`; the limit is strict, the exact cap
is accepted. Redemptions are never limited: lowering a cap below the
current NAV only blocks new deposits, never an exit. The caps are a
launch guard, not sybil-proof — one actor can split across addresses.
Keeper: `setKeeper` (owner only, address(0) revokes) allows one address
besides the owner — the Chainlink Automation registry or Gelato executor
in production — to call `rebalance()`; anyone else reverts
`NotKeeperOrOwner`. `rebalanceNeeded()` is true 1 day after the reference
was last reset (any deposit/redeem resets it too, via `_settle`) or when
the price moved more than 5% from the reference (exactly 5% is not
enough), and false with no holders or while paused. `checkUpkeep` /
`performUpkeep` expose the Chainlink Automation interface: `checkUpkeep`
never reverts (a stale/divergent price reads as "not needed" — even
after the 1-day trigger, since the price is validated before the
schedule shortcut — because a rebalance would revert on that price
anyway) and `performUpkeep` is
keeper-gated and re-checks the need first, reverting `UpkeepNotNeeded`.
The keeper moves no value to itself and cannot extract funds — but extra
rebalances are not free to the vault: each call settles PnL, paid from
the NAV on a real adapter, up to ~0.20–0.28% of NAV per full settlement
on GMX under the project's cost model (zero on the mock, so no test
measures the cost itself). Keeper guard (2026-12-12): a non-owner keeper
may call `rebalance()` only while `rebalanceNeeded()` is true (otherwise
`UpkeepNotNeeded`, same as `performUpkeep`), and a keeper rebalance —
via either entry point — does not re-anchor a tripped circuit breaker;
only an owner rebalance clears it. The keeper still settles and resizes
the hedge during the move, and re-anchors the breaker while it is not
tripped (normal cadence, so slow drift never trips it spuriously). The
owner may rebalance at any time.
Circuit breaker: `CIRCUIT_BREAKER_BPS = 1500` (15%). `deposit()` checks the
live price against the price at the last rebalance
(`circuitBreakerReferencePrice`) BEFORE `_settle` resets the NAV reference
(after settlement the deviation would always be 0) and reverts
`CircuitBreakerTripped` above 15% — exactly 15% does not trip. Redemptions
are never checked, and only an owner `rebalance()` re-anchors a tripped
breaker and clears it (a keeper rebalance re-anchors only while not
tripped): deposits and redemptions settle the NAV reference
but leave the breaker anchor alone. Before the 2026-12-09 fix the breaker
was anchored on the NAV reference itself, so any redemption — even a dust
one — cleared it (adversarial finding M1); the anchor is now a separate
state variable, set at deploy and moved only by `_rebalance()`.
`circuitBreakerActive()` is a public
view for frontends. The terminal NAV-zero state outranks the breaker: with
holders and a zero live NAV, `deposit()` reverts `NavZero` first. The NAV
is read live (`currentNavUsd()`), not inferred from the price alone: with
the short closed after an emergency close, the NAV is the wBTC balance
times the price, so a price above 2x the close price does not mean terminal
— the breaker handles that case, and a rebalance re-anchors it
and reopens the short. Before the first deposit there is no NAV to zero, so a first deposit
at a moved price is still allowed — and the owner can rebalance an empty
vault to reset the deploy reference.

#### Triage of `forge lint` warnings (2026-12-07)

`forge build` emits linter warnings (43 before this triage). The
counts below were re-checked on 2026-12-08: 54 `forge lint` warnings in
total (the +11 since the first triage all come from `ChainlinkOracle`,
added after the triage — the sequencer check and its tests — and are
triaged in the same categories below; +2 since 2026-12-07, both from the
keeper added 2026-12-08, triaged below), plus the 8 `pure`-mutability
warnings from `solc` on the GMXAdapter stub. The fixable ones were fixed: `nonReentrant` became the first
modifier on deposit, redeem, rebalance and `emergencyCloseAndPause`
(OpenZeppelin and linter recommendation — the reentrancy lock must
engage before any other check), and the constructors of
GMXAdapter, MockPerpAdapter, the vault and ChainlinkOracle now revert
`ZeroAddress` on a zero address (the vault constructor already
checked, with a `require` string — now a custom error like everywhere
else), and `withdrawInsurance` reverts `InsufficientInsuranceBalance`
above the fund: those were the last `require` strings in the contracts. The rest are
false positives, triaged one by one:

- `reentrancy-no-eth` / `reentrancy-events` (13): all functions that
  call the adapter have `nonReentrant`, and the adapter is immutable and chosen
  at deploy; the only external call that moves value is to the adapter, the
  wBTC and DOWN — none of them is controlled by the user. The linter doesn't
  credit the lock; the real risk is covered.
- `unsafe-typecast` (12): all casts are guarded by a sign check
  (`funding > 0` / `< 0` before `uint256(funding)`) or by
  domain (prices with 8 decimals and notionals in 18-decimal USD, far
  below 2^255 before `int256`). The 12th, added 2026-12-07, is
  `uint256(answer)` in `ChainlinkOracle.getPrice`, guarded by the
  `answer <= 0` revert just above it.
- `divide-before-multiply` (5): all expressions multiply before
  dividing (`(usdValue * 1e18) / pricePerDown`, fees, USD/wBTC conversions);
  the only rounding is the final floor, in 1-wei dust,
  already handled by the total-redemption sweep.
- `block-timestamp` (13): the comparisons are the price-freshness check
  (`MAX_PRICE_AGE` = 1 hour) on both sources and in the mock's `isFresh` — 3
  before (one per source, plus the mock's) and 3 new since 2026-12-07: the
  `updatedAt > now_` comparison in each source and in the mock, which treats a
  timestamp in the future as stale (without it, `block.timestamp - updatedAt`
  would underflow and panic instead of reverting `StalePrice`). The timestamp is
  captured once in `now_` so both checks see the same
  instant; timestamp manipulation by a validator is on the order of seconds,
  not hours. The other 6, added 2026-12-07, are the sequencer grace-period
  comparisons in `ChainlinkOracle` (`_checkSequencer` and `isFresh`): the
  same 1-hour window, the same rationale — a `startedAt` in the future is
  treated as "grace period not over" instead of underflowing. The 13th,
  added 2026-12-08, is the 1-day interval comparison in the keeper's
  `rebalanceNeeded()`: a validator skew of seconds cannot move a 1-day
  threshold.
- `missing-zero-check` (1, added 2026-12-08): `setKeeper` takes an
  address without a zero check on purpose — address(0) is the
  documented way to revoke the keeper.
- `arbitrary-send-erc20` (2, mock): the `transferFrom` uses `from = vault`
  (immutable, fixed), not an arbitrary address — it is the design of
  the loss settlement, with allowance given by the vault in the constructor.
- `missing-events-arithmetic` (3, mock): `_shortNotionalUsd` /
  `_entryPrice` are internal state of a test mock; the real adapter
  emits the perp's own events.
- `unused-return` (5): the return of `settlePnl` in `_settle` is not used
  on purpose — the PnL is already reflected in the NAV formula
  (`storedNavUsd = currentNavUsd()`); what matters in the call is the
  wBTC movement, not the returned value. The other 4, added 2026-12-07,
  are the sequencer `latestRoundData()` calls in `ChainlinkOracle`:
  only `updatedAt` is deliberately ignored there. The price path reads
  `roundId`/`answeredInRound` since 2026-12-15 and rejects an incomplete
  round (`IncompleteRound`), and the sequencer path does the same since
  2026-12-15 — an "up" answer from an incomplete round may hide a
  pending status change; only `startedAt` is ignored on the price path.

### Deferred decisions (not invented here)

Decided 2026-12-15 (no longer deferred): USDC collateral, 1x target,
weekly batching, lazy settlement, maker execution by deviation and
notional reconciliation — see the banner above and `docs/ROADMAP.md`.
Still deferred: the venue choice itself (on execution quality, including
the margin custody/bridge path and its halt fallback), governance with
timelock, audit, and TWAP or price averaging on the oracle (today the
vault uses the primary source's spot price, with 1-hour freshness and
maximum 1% divergence between the two sources — see `docs/RISKS.md` §4).

# Weekly batch window — deposits, redemptions, settlement (Phase 2, item 2)

Status: design specification for the direction approved on 2026-12-15
(USDC collateral, 1x short target, weekly batching, lazy settlement,
maker execution triggered by deviation, notional reconciliation — see
`docs/ROADMAP.md`, Phase 2, and the accounting spec in
`docs/REDESIGN_USDC_1X.md`). This document specifies the batch window
only. It is not code, not a deploy, and not a promise of return. No
mainnet, no real money. The legacy vault (BTC collateral, 2x short,
settlement on every operation) stays as the Phase 1 skeleton until
this redesign replaces it; where this spec and the legacy design
conflict, this spec wins for Phase 2 work.

## 1. Epochs and the queue

- Time is divided into consecutive 7-day epochs from a fixed anchor
  set at deployment. Epoch `n` covers `[anchor + 7n days, anchor +
  7(n+1) days)`. There is exactly one open epoch at a time; requests
  never belong to two epochs.
- During an epoch, a user queues a deposit (stablecoin escrowed by the
  queue contract) or a redemption (DOWN escrowed by the queue
  contract). Nothing mints, burns or pays out intra-epoch. Waiting up
  to T+7 is part of the product, not a delay bug, and must be stated
  wherever mint/redemption is described.
- Cutoff: requests and cancellations for epoch `n` close 1 hour
  before the epoch ends (parameter, to fix before code). A request
  submitted after the cutoff belongs to epoch `n+1` automatically —
  it is never priced in epoch `n`. Cancellation is possible only
  before the cutoff; after it, the request is firm. This is the
  anti-gaming rule: nobody can queue, watch the price into the epoch
  end, and then cancel or join with knowledge of the batch price.
- Escrow segregation: queued stablecoin is not part of the NAV and is
  not margin for the short until its epoch settles; queued DOWN still
  counts in `totalSupply` until it is burned at settlement, and its
  owner keeps the price exposure until the batch price is struck.
  Counting queued collateral in the NAV, or removing queued DOWN from
  supply early, would misprice every other holder — both are bugs by
  definition, like a second NAV computation
  (`docs/REDESIGN_USDC_1X.md` §2).

## 2. Settlement sequence

Settlement of epoch `n` may start only after the epoch ends. It is a
permissionless crank: anyone may call it, the caller receives no
value, and no owner/keeper liveness is required for users to exit.
The sequence is atomic in intent and ordered:

1. **Snapshot.** Read the BTC price through the same dual-source
   checks as the legacy vault (stale or >1% divergent sources abort
   the settlement; see §4) and compute the single NAV identity
   (collateral marked per depeg, plus unrealized PnL, plus accrued
   funding, minus pending fees).
2. **Price.** `downPriceUsd = navUsd / totalSupply` at the snapshot,
   before any flow of this epoch is applied. Every queued deposit
   mints and every queued redemption burns at this one price —
   never at the price when the request was queued.
3. **Net flows.** Deposits and redemptions net against each other
   first: only the net stablecoin amount moves between the queue
   escrow and the vault, and only the net DOWN amount is minted or
   burned. Mint/redemption fees (0.05%–0.1% band) apply at the batch
   price and accrue to the vault/insurance fund, stated in the
   settlement event.
4. **Resize.** The short is resized toward the post-flow target
   (`targetShortNotionalUsd = navUsd` after flows) trading only the
   delta, maker-first (checklist item 4). The position is never
   fully closed and reopened for a batch.
5. **Reconcile before release.** Payouts and minted DOWN are released
   only once the venue's actual notional is within the stated drift
   band of the target, or the NAV is restated from the actual
   notional (checklist item 5). A pending or failed resize order is
   never priced as filled; escrow stays locked, and cancellation does
   not reopen, while reconciliation is pending.

Worked example (simulation convention, verified by direct
arithmetic): NAV0 = US$ 90,000, 900 DOWN at US$ 100, short notional
US$ 90,000 opened at BTC US$ 90,000. During the week BTC halves to
US$ 45,000, so at the snapshot NAV = US$ 135,000 and DOWN = US$ 150.
Queued: US$ 15,000 of deposits and 90 DOWN of redemptions. At the
batch price the deposits mint 100 DOWN and the redemptions burn 90
DOWN and pay out US$ 13,500; net stablecoin into the vault is
US$ 1,500, supply becomes 910 DOWN, post-flow NAV is US$ 136,500 and
the price is unchanged at US$ 150. The short's actual notional is now
US$ 45,000 (1 BTC at US$ 45,000), so the resize trades a delta of
+US$ 91,500 of notional — one maker adjustment for the whole week of
flows and price move, instead of a full close/reopen per operation.

## 3. Deviation trigger (intra-epoch)

- The batch settles flows; it is not the only moment the hedge may
  move. If intra-epoch BTC moves strictly more than the stated band
  from the last resize reference (constructor parameter
  `deviationBandBps`; adopted value 1000 bps = 10% deploy
  default, docs/OWNER_DECISIONS.md #2; 500 bps was the legacy starting value), anyone
  may crank `adjustForDeviation()` and pull the resize forward. It
  trades only the delta back to the 1x NAV target, under the same
  accounting and post-resize drift gates as batch settlement, and
  updates the reference only on success — a failed crank changes
  nothing and stays retryable. Implemented 2026-12-15 in
  `contracts/BTCDownVaultV2.sol` against the synchronous mock; the
  maker ladder/non-fill policy (item 4) was routed through the crank
  the same day (docs/MAKER_EXECUTION.md), still against the emulated
  venue only. Cranks are unpaid: if nobody cranks, only the weekly
  batch resizes (counted in docs/REAL_HISTORY.md). An
  emergency-closed or terminal hedge is never reopened by the crank.
- A deviation adjustment does not settle queued flows early, does not
  strike a batch price, and does not reset the epoch clock. Holders
  who queued keep waiting for the epoch price; the trigger exists to
  bound leverage drift, not to create a faster exit lane that would
  be gamed against the queue.
- The 15% circuit breaker semantics carry over in spirit: an extreme
  move may pause new deposit queueing (redemptions never pause), but
  it never cancels already-queued requests.

## 4. Failure and edge cases

- **Stale/divergent oracle at epoch end:** settlement aborts and may
  be retried by anyone once prices are fresh and agreeing. The batch
  then prices at the actual settlement snapshot, not at the scheduled
  epoch-end price — there is no stale pricing, and the delay is
  visible in the settlement event. Requests queued for the next epoch
  are unaffected and stay in their own epoch.
- **Missed batch:** because settlement is permissionless, a missed
  batch means nobody called it, not that an operator withheld it.
  Epochs do not merge: epoch `n` settles at its (late) snapshot before
  epoch `n+1` can settle, preserving request order.
- **Terminal NAV:** if the snapshot NAV is zero or negative (BTC at or
  above roughly +100% over the period, less margin), queued deposits
  are refunded in full from escrow — nobody mints into a dead vault —
  and queued redemptions share any residual pro-rata with the other
  holders. The short is closed under the emergency path, not resized.
- **Depeg at settlement:** collateral marks at market `q`
  (`docs/REDESIGN_USDC_1X.md` §4); deposits mint against the marked
  NAV, so a depeg loss is borne by existing holders and redeemers at
  the batch price, not diluted onto new depositors or hidden from
  them. The deposit-pause threshold sub-decision recorded there
  applies to queueing, not to already-queued requests.
- **Full exit / orphan residual:** when a batch burns the last DOWN,
  the retained fees (and any other residual NAV at zero supply) sweep
  to the insurance fund in the same settlement and the short closes —
  zero supply means no holders, so the next depositor mints at the
  initial price against only their own money and cannot capture the
  residual. A negative residual (e.g. the taker fee for closing the
  orphan short on the async path) is absorbed by insurance at the
  next settlement; what insurance cannot cover settles terminally
  with deposits refunded, so nobody inherits the debt.
- **Rounding:** mint/burn/payout rounding dust stays in the vault.
  Aggregate-then-divide (net the epoch first, then split pro-rata)
  keeps dust bounded by one rounding per user claim, never one per
  request.
- **Claims:** after release, minted DOWN and redemption payouts are
  claimable per user from the settled epoch record; unclaimed amounts
  do not expire into the vault. Both legs use the batch price and the
  collateral mark q struck at pricing, never the claim-time q: the
  aggregate mint and payout reserve were booked at that snapshot, so
  repricing a claim later could exceed them or strand value.

## 5. What this spec does not decide

The exact cutoff length and deviation band values (stated parameters
above, to calibrate with measurements), the maker non-fill policy
(checklist item 4), the drift band value (item 5), the depeg
deposit-pause threshold and default payout asset
(`docs/REDESIGN_USDC_1X.md` §4–§5), venue choice, launch limits, and
anything about mainnet or real money. None of these blocks writing
the queue/settlement code against this state machine; each value
must be stated in code and docs when fixed, not silently defaulted.

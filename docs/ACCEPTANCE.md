# Acceptance run — USDC collateral, 1x short, weekly batch

Status: emulated-venue acceptance, 2026-12-15. This document records
what the end-to-end run proves and what it does not. It is not an
audit, not a deployment, and not a promise of return. No mainnet and
no real money are involved.

## Run

```bash
python3 simulation/simulate.py
forge test --match-contract AcceptanceV2Test
forge test
```

The acceptance contract is `test/AcceptanceV2.t.sol`. Its fixture uses
the approved package — 6-decimal dollar collateral, a 1x short target,
7-day epochs with a 1-hour cutoff, lazy settlement against the
emulated lazy-perp adapter, maker execution by deviation, and the
reconciliation gate. It explicitly enables a 50% insurance-fee split
and the proposed `q < 0.98` depeg deposit-pause threshold so those
mechanisms are exercised; enabling them in a test adopts neither as a
shipped default.

## Scenario

1. **Bootstrap epoch.** Two depositors queue US$ 90,000 and US$ 10,000.
   Queued escrow is not NAV. At the initial US$ 100 DOWN price and a
   0.10% fee they claim 899.1 and 99.9 DOWN; US$ 50 of fees is
   earmarked to insurance outside NAV, NAV is US$ 99,950, and the
   actual short reconciles to that 1x target.
2. **Weekly batch after BTC halves.** A new US$ 15,000 deposit and a
   90 DOWN redemption price in one batch near US$ 150 per DOWN. The
   resize rests on the maker ladder first: claims revert while it is
   pending, then release only after escalation, fill and
   reconciliation. No minted DOWN or payout reserve is stranded.
3. **Deviation inside the next epoch.** With a redemption and deposit
   already queued, BTC rises 6%. The deviation ladder resizes only the
   hedge; queued flows, supply, epoch order and the epoch clock do not
   move. The reference price moves only after the fill reconciles.
4. **Settlement during a depeg.** That epoch settles at `q = 0.87`.
   Requests queued before the depeg still settle. One redeemer takes
   the opt-in BTC exit and bears the fixture's 100 bps impact; the
   depositor receives the minted DOWN. Claims and reserves reconcile
   to zero afterwards.
5. **Pause and repeg.** In the following epoch, new deposit queueing
   pauses below the fixture threshold while redemption queueing and
   cancellation stay open. After `q` returns to 1, a new deposit
   queues, settles in the next weekly batch and claims normally.

Final conservation checks: no queued deposits remain, no claim payout
reserve remains, the vault holds no minted DOWN, total supply equals
the three users' balances, no maker order is pending, the accounting
gate passes, drift is inside the 100 bps band, and effective leverage
is within that band of exactly -1x. Vault cash and the emulated venue
margin both mark at `q` (margin is tracked in collateral units), so
the depeg epoch reconciles at 1x on the marked NAV; a real venue's
own margin marking during a depeg remains a post-v1.0 limit.

## Bug found by acceptance

The first acceptance run exposed a claim-pricing bug: settled claims
were recomputed at the claim-time collateral mark `q`, while the
aggregate DOWN mint and payout reserve had been booked at the
settlement-time `q`. If `q` fell after pricing, a redeemer could be
promised more collateral units than were reserved (and the reserve
accounting could underflow), while a depositor received less DOWN
than had been minted for the epoch. If `q` rose, the opposite legs
could exceed the mint or strand reserve value.

The epoch now records `collateralQ` at pricing, and both claim legs
use that struck mark. A later `q` move changes what a fixed payout is
worth — including how much BTC the opt-in exit swap returns — but it
never changes how many DOWN or collateral units the batch promised.
Settled claims also remain claimable if the later `q` reading goes
stale. `testAcceptanceClaimsFixedAtSettlementQ` pins this.

## Intelligence acceptance (council-adopted stop-only thresholds)

`test/AcceptanceIntelligenceV2.t.sol` walks the shipped opt-in
win-in-the-fall / stop-in-the-rise machine through seven weekly
epochs with user flows between batches, against the same emulated
venue. The fixture enables it with the simulation's
`combined_persistent` candidate thresholds supplied explicitly;
enabling them in a test adopts nothing — the vault ships disabled
(council thresholds only as the `adoptedIntelligenceParams()` view,
nothing enabled) and pure weekly -1x stays the default
promise. The walk pins composition, not single mechanisms: bootstrap
pure, enable at US$ 90k, BTC -10% take-profit cut to 0.75 resting on
the maker ladder while a deposit and a partial redemption queue, the
epoch-1 async batch settling those flows and resizing to the cut
exposure instead of restoring 1x, funding received then paid moving
the NAV by exactly its amount (credit is a bucket move), BTC -20%
cut to 0.50 with a redemption at the trough, a +15% V rebound zeroing
the short with DOWN worth more than at the start, a deposit settling
at zero exposure without reopening the short, +-5% sideways cranks
trading nothing, and the 4-week time re-entry starting a fresh 1x
cycle at the epoch-6 batch. Final conservation matches the run
above. What it does not prove: that the candidate thresholds are the
right ones, or anything about real price/funding paths — that
evidence is docs/REAL_HISTORY.md (2026-12-17), and it is why the
intelligence stays opt-in and off by default.

## Limits

- The venue, exit swap, oracles and collateral are emulated mocks.
  Real venue margin marking during a depeg, bridge/custody behaviour,
  liquidation, funding, order-book depth and sequencer failure remain
  post-v1.0 limits until a real adapter is chosen and tested.
- The depeg threshold (q < 0.98), default payout asset
  (stablecoin), deviation band (10%) and insurance split (25%) were
  adopted by the decision council on 2026-12-15
  (docs/OWNER_DECISIONS.md) and set at deploy; this run does not
  prove those values right on a real venue.
- This run does not replace an external audit, testnet operation,
  governance/timelock work, launch limits, or a legal review.

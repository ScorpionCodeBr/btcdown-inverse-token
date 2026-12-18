# Crank incentives — options measured, none adopted

Status: **decision material only.** Nothing here is implemented, no fee
or NAV charge is adopted, and there is no mainnet or real money. The
cranks stay permissionless and unpaid until the owner decides
otherwise. Numbers come from `simulation/crank_bounty.py` (run it;
`--check` runs its sanity asserts, `--remeasure` re-derives the call
counts from the committed history snapshot), which in turn cites
docs/REAL_HISTORY.md and docs/OWNER_DECISIONS.md #5.

## The problem

The vault only moves when somebody calls it. The weekly batch must be
settled, the 10% deviation crank is the intra-week margin defence, the
maker ladders need finalize/retry calls, and the opt-in stop-only
intelligence does nothing at all between cranks: its peak/trough
anchors, stops and re-entries exist only at cranked prices. All of
these calls are permissionless and none is paid. If nobody calls, the
pure design degrades to weekly-only — measured in REAL_HISTORY.md as
often similar on return but carrying the full intra-week leverage
drift toward the emulated liquidation boundary, with a negative worst
fall window — and the intelligence simply never fires. Liveness is
currently an assumption, not a mechanism.

## What was counted, and one correction

Per 26 weeks on real 2020–2026 history at 4h closes (335 overlapping
windows; REAL_HISTORY.md, re-measured exactly by `--remeasure`):

| Cadence | Median /26w | Max | Per 52 weeks |
|---|---:|---:|---:|
| Pure (weekly + deviation band) | 34 | 55 | 68 |
| Intelligence state calls only | 112 | — | 224 |
| Intelligence, state-only, whole vault | 142 | 262 | 284 |
| Intelligence naive (every 4h) | 1,096 | 1,111 | 2,192 |
| Weekly only, for reference | 26 | 26 | 52 |

The correction matters for budgeting: **112 is the intelligence
component, not the vault.** It counts only the intelligence calls that
move an anchor, change exposure or reset the cycle. The weekly settles
and deviation cranks still have to happen, and the median of the
per-window sum is 142, not 112. A pot sized on 112 is under-funded by
roughly a fifth before maker finalize/retry calls, which are in none
of these counts.

Gas is a chain price, not evidence. US$ 0.10 / 1 / 10 per paid crank
below are labelled sensitivity points for the *payment*, from a cheap
chain to an expensive one. Read as gas alone they are a break-even
floor: a bounty that motivates anyone must exceed the caller's cost,
and every figure scales linearly with the bounty actually chosen.

Annual bill in bps of NAV (median counts, 52 weeks):

| Payment | Cadence | US$/yr | US$ 10k | US$ 100k | US$ 1M | US$ 10M |
|---|---|---:|---:|---:|---:|---:|
| US$ 0.10 | pure | 6.80 | 6.80 | 0.68 | 0.07 | 0.01 |
| | intel state-only | 28.40 | 28.40 | 2.84 | 0.28 | 0.03 |
| | intel naive | 219.20 | 219.20 | 21.92 | 2.19 | 0.22 |
| US$ 1 | pure | 68.00 | 68.00 | 6.80 | 0.68 | 0.07 |
| | intel state-only | 284.00 | 284.00 | 28.40 | 2.84 | 0.28 |
| | intel naive | 2,192.00 | 2,192.00 | 219.20 | 21.92 | 2.19 |
| US$ 10 | pure | 680.00 | 680.00 | 68.00 | 6.80 | 0.68 |
| | intel state-only | 2,840.00 | 2,840.00 | 284.00 | 28.40 | 2.84 |
| | intel naive | 21,920.00 | 21,920.00 | 2,192.00 | 219.20 | 21.92 |

Three facts drive everything below. First, this is a **fixed cost sized
to the chain, not to NAV**, so it is trivial at scale and impossible
small: the same pure vault costs 680 bps/yr at US$ 10k on the expensive
sensitivity and 0.68 bps/yr at US$ 10M. Second, paying inert calls is
the one clearly wrong design — the naive cadence is about 7.7x the
state-only vault and 32x the pure design, and buys nothing, because a
keeper who skips exactly the inert bars replicates the path. Third,
the pure design is cheap in absolute dollars at every sensitivity,
which is why its answer can be simpler than the intelligence's.

Smallest vault carrying the median bill inside a budget:

| Payment | Cadence | ≤10 bps/yr | ≤50 bps/yr |
|---|---|---:|---:|
| US$ 0.10 | pure / intel state-only / naive | US$ 6,800 / 28.4k / 219.2k | US$ 1,360 / 5,680 / 43.8k |
| US$ 1 | pure / intel state-only / naive | US$ 68.0k / 284.0k / 2.19M | US$ 13.6k / 56.8k / 438.4k |
| US$ 10 | pure / intel state-only / naive | US$ 680.0k / 2.84M / 21.92M | US$ 136.0k / 568.0k / 4.38M |

## The eligibility rule every paid design needs first

Funding source is the easy half. What is *payable* decides whether the
pot buys liveness or spam, and it is the same for options (a)–(c):

- **Only a call that changes state is paid**, judged on-chain from the
  transition itself, never from a caller's claim: a due epoch actually
  settled, a deviation adjustment that was genuinely triggered, an
  exposure change or cycle reset, a finalize that completes a resting
  adjustment, a retry after a ladder has actually ended unfilled.
  Inert calls earn nothing and cost the caller gas, which is the spam
  defence.
- **Anchor ticks are the dangerous case.** 112 state calls were
  measured at 4h closes. A bounty for *every* new peak or trough would
  induce calls at every small new extreme, far more often than every
  4h — the bounty would manufacture the cadence it pays for, and none
  of the tables above would still hold. Anchor updates therefore need
  a materiality threshold (the anchor must move by at least a set
  amount since the last *paid* anchor) and/or a cooldown before they
  are payable at all. Either changes the simulated path, so the
  thresholds must be re-measured on the real-history engine before
  adoption; no threshold is proposed here as decided.
- **Caps limit payment, never the crank.** A per-period cap per action
  type bounds a runaway pot, but a single shared cap can be eaten by
  cheap anchor calls early in a violent week and leave nothing for the
  stop that matters. Exposure changes and deviation defence need their
  own reserved bucket that anchor payments cannot touch.
- **An empty pot never blocks anything.** Payment is
  `min(bounty, pot)`, credited after the transition succeeds, and the
  crank succeeds identically at zero. Crediting a pull-payment ledger
  rather than transferring inside the crank also means a collateral
  token that refuses a particular caller can never revert liveness.
- **Races are benign, losers are not paid.** The first valid call makes
  the transition; later calls find nothing due and earn nothing.
  Searchers front-running a bounty, or bidding it away in priority
  fees, still deliver the crank — liveness is what was bought, not
  fairness among keepers. Eligibility must use the same guarded oracle
  snapshot as the transition itself, so there is no second price to
  manipulate.

## The options

### (a) Fixed bounty from a pre-funded pot

A budget is deposited up front, earmarked outside NAV like the
insurance fund, and pays a fixed amount per eligible transition. One
year up front, median counts (stress = two worst measured halves back
to back, never observed as a year, a ceiling not a forecast):

| Payment | Pure median / stress | Intel state-only median / stress |
|---|---|---|
| US$ 0.10 | US$ 6.80 / 11.00 | US$ 28.40 / 52.40 |
| US$ 1 | US$ 68.00 / 110.00 | US$ 284.00 / 524.00 |
| US$ 10 | US$ 680.00 / 1,100.00 | US$ 2,840.00 / 5,240.00 |

Simplest to build and to reason about, no drag on holders, no
dependence on flow that may not exist, and the subsidy is explicit and
disclosed rather than hidden in NAV. Weaknesses: it is finite, somebody
must refill it and decide the bounty size, and a fixed bounty is
exactly wrong-sized during gas spikes — which correlate with the
volatile weeks when deviation defence and stops matter most. A bounty
set with headroom over normal gas, plus the reserved priority bucket,
mitigates but does not remove that. On a small vault on an expensive
chain it also does not make the vault economical; it only moves an
uneconomical bill from holders to the sponsor, and should be labelled
that way.

### (b) A slice of mint/redemption fees

Fees are 10 bps per leg. Insurance already takes 25% of them
(OWNER_DECISIONS.md #5), so at most 75% — 7.5 bps of gross flow — is
left, and taking all of it leaves nothing compounding in NAV. A 25%
crank slice, the same size as insurance, is 2.5 bps of flow. At the
flow examples already used in that decision: 10%-of-NAV gross flow a
week yields 52.0 bps NAV/yr of fees (insurance 13.0, a 25% crank slice
13.0, 26.0 left in NAV; everything insurance does not take would be
39.0), and 25% a week yields 130.0 (32.5 / 32.5 / 65.0; ceiling 97.5).

Set against the bill, this only closes at scale *and* with flow. At
US$ 1 per crank the state-only intelligence costs 28.40 bps/yr on a
US$ 100k vault, so a 25% slice at 10% weekly flow (13.0 bps) covers
less than half, and even 25% weekly flow (32.5 bps) barely covers it;
the required gross flow is 11.36x NAV a year, against 5.2x for 10% a
week. On a US$ 1M vault the same bill is 2.84 bps/yr and needs only
1.14x NAV of flow. The pure design at US$ 1 needs 2.72x NAV on US$ 100k
and 0.27x on US$ 1M. On the expensive sensitivity every required flow
is ten times larger: state-only intelligence at US$ 10 needs 11.36x NAV
even on a US$ 1M vault with a 25% slice.

Worse than the arithmetic is the timing. Fee income is procyclical and
optional: a new vault has no flow yet, a quiet or losing vault may have
almost none, and cranks are needed most in violent weeks that may
follow months of no flow. Fees can *refill* a pot; they cannot be the
only thing standing between the vault and an unfired stop. Raiding the
insurance slice instead is rejected outright — it is the only buffer
between a venue loss and holder NAV, and it accrues slowly already.

### (c) A NAV drip into a crank pot

Charge NAV a fixed bps/yr, accumulating in the pot. The bps tables
above are already the required drip, which exposes the mismatch: the
bill is fixed in dollars and the drip is proportional to NAV. A flat
10 bps/yr drip yields US$ 10/yr on a US$ 10k vault, US$ 100 on US$ 100k,
US$ 1,000 on US$ 1M and US$ 10.0k on US$ 10M; 50 bps/yr yields five
times that. So one drip rate is useless on a small vault and a
pointless permanent drag on a large one, unless the pot is capped and
the drip pauses while the pot is full — in which case it is really a
slow automatic refill of option (a), and should be designed and
disclosed as that. It is the only option that is autonomous without
flow or a sponsor, which is its real merit at scale. It is also a
visible, permanent charge on holders for a cost that, for the pure
design, is tens of dollars a year; and NAV itself swings hard in this
product, so accrual is fastest after falls and slowest after the rises
that needed the cranks. Any drip needs time-weighted accrual, a pot
cap, and a pause-when-full rule, or deposits and NAV swings become
ways to game it.

### (d) Gas reimbursement plus margin — not recommended

Paying the caller their actual gas plus a percentage sounds exact and
is the most abusable design here. The contract cannot observe the true
all-in cost: gas used is only known at the end, the refund itself
burns gas, some chains charge a data component the contract never
sees, and converting native-token gas into collateral needs another
price to trust. What it *can* observe is manipulable — a caller can
burn extra gas inside the call, choose an inflated priority fee (which
may be rebated to them by whoever builds the block), and time calls
into high-basefee blocks, turning a liveness bounty into a gas-burning
subsidy. Capping it by benchmarked gas units and a basefee ceiling
fixes most of that, but the result is a fixed bounty with extra
machinery, extra oracle surface and extra failure modes. If gas
volatility must be tracked, adjusting a fixed bounty by a capped,
slow-moving basefee reference is the safer version of the same idea —
and still more complexity than the pure design's bill justifies.

### (e) Pay nobody — natural incentives, and where they fail

Some calls already have an interested party. A due weekly settle is
wanted by everyone queued in that epoch, who cannot claim until it
happens. A large holder defending their own position, or a redeemer
who wants the hedge resized before their batch prices, may crank the
deviation band. An operator-run keeper is the usual quiet answer.

It fails exactly where it matters. The deviation crank in a fast rise
protects all holders and is owed by none of them — a classic free-rider
call, needed when gas is spiking and small holders are absent. Anchor
updates benefit nobody in particular and nobody at all until a later
stop depends on them, so an unpaid intelligence will have stale
anchors and will not follow the measured path; that is not a cheaper
version of the backtest, it is a different, unmeasured product. An
operator keeper reintroduces a single point of liveness failure and a
trust assumption the permissionless design was meant to avoid, and its
silence is indistinguishable from abandonment. Unpaid is defensible
only for the pure design, only where queued users demonstrably settle
their own epochs, and even there the deviation crank is the hole.

## Recommendation (technical, not adopted)

**Pure design, the shipped default: a pre-funded fixed bounty, option
(a), and nothing permanent.** Pay the deviation crank, maker
finalize/retry progress, and a settle that is actually due (a short
grace period can let queued users do it free first). The whole median
year is US$ 6.80 / 68.00 / 680.00 across the sensitivities, US$ 11.00 /
110.00 / 1,100.00 at stress counts. Imposing a NAV drip or carving up
fees forever to fund that is more mechanism, more drag and more
disclosure than the bill is worth. Refill is an explicit, visible
decision, and an empty pot degrades to today's unpaid behaviour rather
than breaking anything.

**Intelligence: do not pay for it in its current shape.** First
re-measure anchor materiality/cooldown rules on the real-history
engine, because a per-tick bounty invalidates the counts it would be
sized from, and because REAL_HISTORY.md already found the intelligence
can miss the fall — paying keepers does not fix that, it only makes an
unproven path reliably executed. If it is enabled after that, fund it
the same way (pre-funded pot, reserved bucket for exposure changes),
and only where the table says it fits: at US$ 1 per crank it needs
roughly a US$ 284.0k vault to stay inside 10 bps/yr, at US$ 10 roughly
US$ 2.84M. Below that, on an expensive chain, the honest answer is to
leave it off. A capped fee-slice or drip *refill* becomes worth
discussing only at scale with observed flow, not before.

**Never:** pay inert calls, reimburse self-reported gas, raid the
insurance fund, or let an empty pot, a cap, or a failed token transfer
block a crank.

## What would change in the contract, if adopted (sketch only)

Earmarked crank-pot units outside NAV, accounted like the insurance
fund; a permissionless pot deposit; per-action bounty amounts and
per-period payment caps set within hard ceilings; a reserved bucket for
deviation and exposure changes; last-paid-anchor and cooldown state if
anchors are ever payable; eligibility derived inside each transition
from the before/after state under the same oracle snapshot; payment
credited to a pull-payment ledger after the transition, `min(bounty,
pot)`, never reverting; events for funding, payment, cap exhaustion
and dry-pot cranks so liveness is auditable from logs. Tests would have
to prove, at minimum: inert calls earn zero, the second caller in a
race earns zero, caps stop payment and not the crank, a dry pot changes
no behaviour, anchor spam cannot drain the priority bucket, and NAV and
insurance accounting are untouched by the pot. None of this exists
today.

## Whose decision is what

The owner's: whether to pay at all, spending or sponsoring a pot, the
bounty size, any fee slice or NAV charge (that is holders' money), the
chain and therefore the real gas regime, enabling the intelligence,
and the refill policy. Technical, once those are chosen: eligibility
from transitions, caps and reserved buckets, pull payments, dry-pot
behaviour, and the tests above.

Honest limits: gas here is labelled sensitivity, not a quote from any
chain; counts are historical medians at 4h closes with maker
finalize/retry, gas spikes, keeper infrastructure, failed races and
bounty-induced calls all excluded; overlapping windows are not
independent samples. No return is promised to holders or keepers, and
nothing here is a step toward mainnet or real money without its own
express decision.

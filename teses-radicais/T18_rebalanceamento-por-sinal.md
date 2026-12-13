# T18 — Signal-based rebalancing (rebalanceamento por sinal)

**Status:** radical thesis, local only. Not decided, not implemented, no
GitHub upload, no mainnet, no real money. Simulation:
`simulation/sim_t18_sinal.py` (stdlib only, run it to reproduce every
number below). No return, audit, or partnership is promised.

> **Resumo em PT-BR (5 linhas):**
> T18: o vault só rebalanceia quando o momentum de 7 dias do BTC passa de 5% (10% na variante estrita), com backstop de 14 dias.
> Em mercado lateral quieto ela quase não rebalanceia e evita o decaimento (30 dias a ±2%: NAV −0,06% vs −2,06% diário).
> Mas o sinal de 5% dispara demais: 136 vezes num ano simulado, −4,00%/ano de custo — pior que o pacote semanal (−1,55%/ano).
> Em oscilação, 11 de 12 disparos foram whipsaw; num salto de +45% em um dia, o NAV fica em US$ 49.500 com ou sem sinal.
> Veredito misto: vale como experimento, não como adoção — o próximo passo é o backtest em histórico real, não mais ajuste em caminho toy.

## 1. The thesis

Today the vault rebalances on a clock (daily, or hourly in high
volatility) and Tese 3 adds a deviation trigger (rebalance when the price
moves 5% from the reference). Both pay the settlement cost on a schedule
or on a level. T18 asks: what if the vault only rebalances when a simple,
transparent signal says a big move is likely or in progress — and stays
still on quiet days?

The difference from Tese 3 matters. A deviation trigger is a **level**
rule: it fires whenever the price is far from the anchor, including on a
pure oscillation that will revert. Momentum is a **direction** rule: in a
mean-reverting oscillation the 7-day return stays near zero, so the
signal does **not** fire — the vault rides the linear formula and, if the
price returns to the anchor, pays no decay at all. In a trend, momentum
grows and the signal fires, locking in the daily compounding that makes
the token gain in a crash and re-anchoring before the next leg of a rally.

The thesis is therefore not "rebalance less" in general. It is
"rebalance when the market is trending, sit still when it is
mean-reverting" — and the simulation below tests exactly where that
distinction holds and where it breaks.

## 2. The signal

Primary signal (T18), computed from daily closes only, nothing
black-box:

```
m7(d) = P_d / P_{d-7} - 1          7-day momentum
FIRE if |m7(d)| >= 5%              a trend is running, either way
BACKSTOP: fire if >= 14 days since the last rebalance
```

Variants measured alongside it:

| Variant | Rule | Why it exists |
|---|---|---|
| T18-S (strict) | \|m7\| >= 10%, backstop 14d | Fewer fires, less whipsaw, more lag |
| T18-V (vol) | T18 + v7 >= 4%/day, v7 = population std of the last 7 daily returns | Rebalance when the volatility regime turns loud |
| T18-B30 | T18 with a 30-day backstop | Cheaper backstop, longer un-rebalanced periods |

The 5% / 10% thresholds and the 14-day backstop were chosen **a priori**,
not fitted by grid search. The variants exist to show the threshold
matters, not to pick a winner after seeing the results. No parameter
search was done, and none should be done on toy paths — that would be
overfitting to hand-built data.

Why a backstop at all? Without one, a long quiet stretch could leave the
vault un-rebalanced for months, and the liquidation boundary is
per-period: the longer the period, the larger the move that can
accumulate inside it. The backstop caps the period at 14 days. It does
not make the vault safe — a +50% move inside 14 days still liquidates
the 2x short (see §6.3).

## 3. Engine and conventions

Same conventions as `simulate.py`: NAV0 = US$ 90,000, DOWN0 = US$ 100,
BTC P0 = US$ 90,000, supply 900 DOWN for 1 deposited BTC. Between
rebalances the NAV follows the project's formula, identical for the wBTC
2x design and the USDC 1x design (Tese 11):

```
NAV(P) = NAV_anchor * (2 - P / P_anchor)
```

A rebalance resets the anchor to the current price and pays one
settlement: **0.03% of the NAV at the start of the day** (USDC 1x,
Hyperliquid maker 0.015%/side — the §10 package) or 0.06% (wBTC 2x).
Funding is **zero** in every run: the point is to isolate the signal,
not to re-price funding. Liquidation: within one period a rise of +50%
from the anchor liquidates the 2x short (wBTC, C1) and +100%
liquidates the 1x short (USDC). The check uses daily closes only —
intraday moves between closes are unmodelled, exactly as in
`simulate.py`.

Comparison baseline: the USDC weekly package — one maker settlement a
week, 0.03% each, `(1 - 0.0003)**52 - 1 = -1.55%/year` of execution
cost only. Every scheme below is also compared against daily and weekly
fixed rebalancing and against "none" (never rebalance) on the same
paths.

## 4. Results

Nine paths. T18-A/B/C/D reuse the price paths of scenarios 3, 18, 23
and 4. T18-H/I are seeded pseudo-random years (reproducible, still toy).
All numbers verified by running `simulation/sim_t18_sinal.py`
(exit 0, reference-example asserts pass: −50% day → NAV US$ 135,000;
+50% day → US$ 45,000; +100% day → US$ 0).

### 4.1 Master table (USDC maker cost, 0.03%/settlement)

Final NAV from US$ 90,000. "Rebal" = number of settlements.
"Drag/yr" = annualized execution drag; for the 10–30-day paths it is an
extrapolation from a short window, not a measurement — only the two
365-day paths measure a year directly.

| Path | Scheme | Rebal | Cost US$ | Final NAV | NAV chg | Drag/yr | Peak track err vs daily |
|---|---|---|---|---|---|---|---|
| A: ±10% sideways, 10d | daily | 10 | 247.01 | 81,860.93 | −9.04% | — | — |
| | weekly | 1 | 27.00 | 88,334.18 | −1.85% | −1.09% | +7.91% |
| | **T18 (5%)** | 4 | 101.62 | 86,651.52 | −3.72% | −4.29% | +5.85% |
| | T18-S (10%) | 2 | 53.50 | 88,305.27 | −1.88% | −2.17% | +7.87% |
| | none | 0 | 0.00 | 90,000.00 | 0.00% | 0.00% | +9.94% |
| B: ±2% sideways, 30d | daily | 30 | 794.06 | 88,149.45 | −2.06% | — | — |
| | weekly | 4 | 106.83 | 89,751.03 | −0.28% | −1.45% | +1.82% |
| | **T18 (5%)** | 2 | 52.91 | 89,947.09 | −0.06% | −0.73% | +2.04% |
| | T18-B30 | 1 | 26.46 | 89,973.54 | −0.03% | −0.36% | +2.07% |
| | none | 0 | 0.00 | 90,000.00 | 0.00% | 0.00% | +2.10% |
| C: ±5% sideways, 30d | daily | 30 | 760.67 | 83,027.91 | −7.75% | — | — |
| | weekly | 4 | 105.00 | 89,037.59 | −1.07% | −1.45% | +7.24% |
| | **T18 (5%)** | 12 | 322.03 | 89,234.07 | −0.85% | −4.29% | +7.47% |
| | T18-S (10%) | 2 | 51.29 | 89,948.71 | −0.06% | −0.73% | +8.34% |
| | T18-V (vol) | 24 | 613.41 | 84,377.72 | −6.25% | −8.39% | +1.63% |
| | none | 0 | 0.00 | 90,000.00 | 0.00% | 0.00% | +8.40% |
| D: crash −10%/day, 10d | daily | 10 | 429.69 | 232,800.96 | +158.67% | — | — |
| | weekly | 1 | 39.65 | 174,017.22 | +93.35% | −1.09% | +25.25% |
| | **T18 (5%)** | 4 | 175.57 | 182,082.98 | +102.31% | −4.29% | +21.79% |
| | none | 0 | 0.00 | 148,618.94 | +65.13% | 0.00% | +36.16% |
| H: seeded year, σ=2%/day | daily | 365 | 12,987.07 | 154,004.00 | +71.12% | — | — |
| (BTC −54.93%) | weekly | 52 | 1,959.38 | 167,572.55 | +86.19% | −1.55% | +9.00% |
| | **T18 (5%)** | 136 | 5,113.91 | 168,770.43 | +87.52% | **−4.00%** | +9.63% |
| | T18-S (10%) | 39 | 1,499.57 | 163,906.58 | +82.12% | **−1.16%** | +6.63% |
| | none | 0 | 0.00 | 139,437.34 | +54.93% | 0.00% | +13.41% |
| I: seeded year, regimes | daily | 365 | 13,891.57 | 75,927.51 | −15.64% | — | — |
| (BTC −14.81%) | weekly | 52 | 1,844.69 | 56,287.81 | −37.46% | −1.55% | +27.43% |
| | **T18 (5%)** | 146 | 5,778.31 | 82,406.14 | −8.44% | **−4.29%** | +8.65% |
| | T18-S (10%) | 83 | 3,242.29 | 84,825.70 | −5.75% | **−2.46%** | +11.72% |
| | none | 0 | 0.00 | 103,329.39 | +14.81% | 0.00% | +36.83% |

Consistency check: the daily rows reproduce the gross scenarios minus
the settlements — e.g. path A daily 81,860.93 vs scenario 3 gross
82,110.34 (−8.77%), the gap being the ten 0.03% settlements; path D
daily 232,800.96 vs scenario 4 gross 233,436.82, same reason.

### 4.2 Where the signal wins

- **Quiet sideways (path B, ±2%, 30 days).** The 5% momentum trigger
  never fires — the 7-day return never reaches 5% — so T18 rebalances
  only on the backstop (days 14 and 28): 2 settlements, US$ 52.91,
  final NAV US$ 89,947.09 (−0.06%), against weekly's 4 settlements and
  US$ 89,751.03 (−0.28%) and daily's US$ 88,149.45 (−2.06%). Drag
  −0.73%/year vs weekly's −1.45%/year (30-day extrapolation). This is
  the thesis working as intended: in a quiet market the vault sits
  still, pays almost nothing, and avoids nearly all decay.
- **Trends (paths D, H, I).** In the crash (D) T18 ends at +102.31%
  against weekly's +93.35% — it catches more of the compounding than
  the calendar scheme, because it rebalances once the trend is
  confirmed. In the regime year (I) T18 ends at −8.44% against weekly's
  −37.46% and daily's −15.64%: weekly is punished hardest in the rally
  leg, because the linear formula over a whole week loses more than
  daily steps (weekly factor per rally week 2 − 1.03^7 = 0.77 vs daily
  0.97^7 = 0.81, compounding to ≈0.32 vs ≈0.40 over the 30-day rally).
  The signal rebalances often during trends and rarely between them,
  which is the right shape — but see §6 for what it costs.

### 4.3 Where the signal loses on cost

The headline comparison against the USDC weekly package (−1.55%/year):

- **T18 (5%) does not beat weekly on cost anywhere it was measured
  over a year: −4.00%/year (path H) and −4.29%/year (path I),
  against −1.55%/year weekly.** It fires 136 and 146 times a year —
  roughly every 2.5 days. A 5% 7-day momentum threshold is too
  sensitive for a market that moves ~2% a day: the 7-day return of a
  random walk with σ=2%/day has a standard deviation of
  2%×√7 ≈ 5.3%, so |m7| ≥ 5% happens about a third of the time, and
  once it fires it keeps firing while the move stays inside the window
  (clustering, §6.4).
- **T18-S (10%) beats weekly on cost in the random-walk year
  (−1.16%/year, 39 fires) but not in the regime year (−2.46%/year,
  83 fires).** The strict threshold helps in quiet noise and hurts
  less in trends, but the regime year still fires more than weekly
  because trends keep the window above 10% for weeks.
- **T18-B30 (30-day backstop)** barely changes anything (−3.85% and
  −4.11%/year): the backstop is not what drives the fire count — the
  momentum trigger is.

## 5. Cost vs the USDC weekly package, in one table

Execution drag only, USDC maker 0.03%/settlement. The two 365-day
paths are direct annual measurements; the short paths are
extrapolations and are marked (e).

| Scheme | Path H (random-walk year) | Path I (regime year) | Path B ±2% (e) | Path C ±5% (e) |
|---|---|---|---|---|
| Weekly (package baseline) | −1.55%/yr | −1.55%/yr | −1.45%/yr | −1.45%/yr |
| T18 (mom 5%) | −4.00%/yr | −4.29%/yr | −0.73%/yr | −4.29%/yr |
| T18-S (mom 10%) | −1.16%/yr | −2.46%/yr | −0.73%/yr | −0.73%/yr |
| T18-V (mom 5% + vol) | −4.00%/yr | −4.29%/yr | −0.73%/yr | −8.39%/yr |

Reading: the signal's cost advantage exists only in quiet regimes and
only with the strict threshold. In any year with real trends, the
5% signal costs ~2.6× the weekly package. Its value, where it has
one, is tracking (final NAV in trends), not cost.

## 6. Failure modes, quantified

### 6.1 Whipsaw: the signal fires and the price comes back

Definition used in the script: a rebalance is whipsawed if the 7-day
move that triggered it has (almost) fully reversed 3 days later — the
price 3 days after the fire is back within ±2% of the price 7 days
before the fire. Fires in the last 3 days of a path cannot be
evaluated and are not counted, so short paths undercount.

- **Path C (±5% sideways, 30 days): 11 of 12 T18 fires whipsawed.**
  The 7-day momentum on a 2-day alternating path *is* the oscillation:
  m7 reads +5% on every odd day (price 94,500 vs 90,000 seven days
  earlier) and the signal fires on every swing. Each fire locks in a
  slice of decay and pays a settlement. T18 ends at US$ 89,234.07
  (−0.85%) against T18-S's US$ 89,948.71 (−0.06%) — the strict
  threshold ignores the ±5% oscillation entirely and only fires on the
  backstop. A momentum signal cannot distinguish a periodic oscillation
  from a trend using price alone over a 7-day window. That is a
  structural limit of the signal, not a tuning problem.
- **Path E (single +8% spike, then back):** T18 fires on day 7, at the
  top of the spike (NAV US$ 82,800 after the +8% day), anchors there,
  and the price reverts to US$ 90,000 the next day. Final NAV
  US$ 88,877.66 (−1.25%) against US$ 90,000.00 for never rebalancing:
  **the whipsaw cost of one false fire is US$ 1,122.34 (1.25% of NAV)**,
  including the backstop settlement on day 14. T18-S (10%) does not
  fire on the +8% spike at all and ends at US$ 89,973.00 (−0.03%).
- **Seeded years:** 9 of 136 T18 fires whipsawed in path H, 8 of 146
  in path I; T18-S 10 of 39 and 5 of 83. The whipsaw *rate* is lower
  for the 5% signal, but its fire *count* is far higher, so the
  absolute number of wasted settlements is comparable.

### 6.2 Lag: the signal arrives after the move

The 7-day window is blind for the first 6 days of any trend — there is
no 7-day return to read yet.

- **Path D (crash, −10%/day): first T18 fire on day 7, six days after
  the trend started.** On that day the signal NAV is US$ 136,913.63
  against daily's US$ 175,049.99 — **−21.79% behind**, the compounding
  of six un-rebalanced crash days that daily captured and the signal
  missed. Final: T18 +102.31% vs daily +158.67%. The lag is the price
  of the window: a shorter window (e.g. 3-day momentum) would fire
  earlier and whipsaw more — the trade-off is inherent, and this thesis
  does not resolve it.
- **Path F (slow rally, +3%/day from day 7): first fire on day 8, one
  day after the trend started** (m7 crosses 5% on the second +3% day),
  NAV on that day US$ 84,492.81 vs daily US$ 84,476.41 (+0.02%). Lag
  is negligible when the trend starts with moves large enough to cross
  the threshold quickly — and large when it starts with a crash the
  window cannot yet see.

### 6.3 Ambush: a single-day jump cannot be foreseen

**Path G (flat, then +45% in one day): the NAV on the jump day is
US$ 49,500 under daily rebalancing and US$ 49,500 under the signal —
identical.** A backward-looking signal cannot prevent a move that
happens inside one day; it can only react to it. T18 then fires on
7 consecutive days (m7 stays at +45% while the jump sits inside the
window — stale momentum, §6.4), paying US$ 115.98 against weekly's
US$ 27.00, for a final NAV of US$ 49,384.02 vs weekly's US$ 49,473.00
and never-rebalancing's US$ 49,500.00. The signal adds cost and
nothing else on this path.

The general point: **T18 does not change the C1 liquidation boundary
at all.** The boundary is per-period (+50% for the 2x short, +100%
for the 1x short), and the signal only changes how long a period
lasts. A +50% day liquidates the vault under every scheme in this
document, including daily — the move happens before any rebalance can
respond. The backstop caps the period at 14 days, but a fast 14-day
rally can still cross +50% inside one period. No signal based on past
prices fixes this; only Tese 7 (deleverage near zero) or the USDC
package's 1x short (boundary ≈ +100%) moves the boundary itself.

### 6.4 Clustering and stale momentum: the signal fires in bursts

Once |m7| crosses the threshold, it stays crossed while the triggering
move remains inside the 7-day window — so the signal fires on
consecutive days until the window clears. Measured: 7 fires in 14 days
on path F (a 5-day rally), 7 consecutive fires after the single jump
on path G, 136 fires in the random-walk year. There is no cooldown in
the signal as defined. A minimum gap between signal rebalances (e.g.
2–3 days) or a "fire only if the anchor itself moved" rule would cut
the clustering — untested here, listed as a refinement in §9.

### 6.5 The volatility trigger (T18-V) is worse everywhere it differs

Adding v7 ≥ 4%/day to the 5% momentum signal changes nothing on the
seeded years (identical results — realized vol at σ=2%/day essentially
never reaches 4%) and is actively harmful on the loud toy paths: path C
fires 24 times in 30 days (v7 ≈ 4.76% every day), 21 whipsawed, final
NAV US$ 84,377.72 (−6.25%) against T18's US$ 89,234.07 (−0.85%);
path E fires 8 times, 5 whipsawed. A realized-volatility trigger as
defined here is just "rebalance daily whenever the market is loud" —
it pays daily costs in exactly the regime where rebalancing also locks
in the most decay. **Verdict on the variant: discard.** If a vol
component is ever revisited, it should gate momentum (e.g. require
|m7| large *relative to* v7), not fire on its own.

## 7. The structural insight: what rebalancing buys

The tables show a pattern worth stating plainly, because it decides
how to read every number above. The less a scheme rebalances, the more
its final NAV depends on the **final price only** (the linear formula
`NAV = NAV0·(2 − P/P0)` is path-independent); the more it rebalances,
the more the **path** matters, through volatility decay. That is why
"none" wins on final NAV in both seeded years (path H: +54.93%,
exactly the mirror of BTC's −54.93%; path I: +14.81%, the mirror of
−14.81%) while paying no decay and no cost at all.

"None" is not a recommendation. It wins the final-NAV column by
betting the vault's life on no +50% move ever happening inside one
very long period. In path I it survives only because the crash came
before the rally, so the rally peaked below the day-0 anchor — luck of
the ordering, not safety. Rebalancing — daily, weekly, or by signal —
is what buys survival against the liquidation cliff, and the decay and
the settlement cost are the price of that survival. The signal's job
is to buy survival more cheaply than the calendar does. On the
evidence here, the 5% signal does not; the 10% signal sometimes does.

## 8. What T18 does NOT fix

- **C1 (liquidation boundary).** Unchanged — see §6.3. The boundary is
  per-period; the signal changes period length, not the boundary.
- **C2 (fee model).** The signal reduces settlement count in quiet
  regimes, which helps the flow-vs-time mismatch, but it does not
  create a time-based revenue. Tese 9 is still needed.
- **C3/C4/M4/M7.** Borrow fee, single-source oracle, maker→taker
  fallback, and the missing Hyperliquid adapter are untouched. The
  simulation assumes every signal rebalance executes instantly at the
  close at maker fees — the M4 fallback (taker after a missed fill)
  is not in this model, and in a gap the signal's rebalance is exactly
  the order most likely to miss its fill.
- **M5 (lazy settlement).** Orthogonal: T18 decides *when* to settle,
  Tese 1 decides *how much* to settle. The two compose — a signal
  trigger with lazy settlement would pay less per fire — but that
  combination is not simulated here.
- **M8/M9.** Funding is zero in all runs (real funding correlates with
  the price path and would change the numbers); no real BTC history
  was used.

## 9. Honest limits

Read before quoting any number in this document:

1. **Every path is a toy.** Hand-built alternations (±2/±5/±10%) or a
   seeded Gaussian random walk (σ=2%/day, seeds 20261211/20261212).
   **No real BTC history was used.** This is finding M9 of the
   adversarial review, still open. A threshold that looks good here
   proves nothing about real markets — the regime year (I) and the
   random-walk year (H) already disagree with each other on whether
   the 10% signal beats weekly on cost.
2. **Thresholds were chosen a priori, not fitted.** The 5%/10%
   thresholds and the 14-day backstop were picked before running, and
   no grid search was performed. The variants show the threshold
   matters; they do not identify an optimal one.
3. **Daily closes only.** The liquidation check cannot see intraday
   spikes that close lower, and the signal reads closes, not intraday
   prices. A +50% intraday spike that closes at +20% is invisible
   here and would still liquidate the short.
4. **Funding is zero.** The 2026 funding rate (≈ +0.03%/day of NAV at
   2x, 20.1% of hours negative) is a separate leg and is not in these
   numbers. Funding correlates with the price path (M8), so adding it
   would change the trend-path results, not just shift them.
5. **Execution is assumed instant at maker fees.** No async gap, no
   failed fill, no taker fallback, no keeper fee, no USDC→wBTC swap
   cost. Every settlement in this document is the cheap case.
6. **Annualized drags on 10–30-day paths are extrapolations**, not
   measurements. Only paths H and I measure a full year.
7. **One seeded year each.** The random-walk year is a single draw
   from a Gaussian generator with zero drift and no fat tails — no
   March 2020, no 2021 bull run, no volatility clustering. A different
   seed would give different numbers; the qualitative findings
   (threshold sensitivity, whipsaw on periodic paths, clustering,
   ambush) are structural, the exact drags are not.

## 10. What it would need to advance

Decision points for the project owner (o responsável pelo projeto) — nothing here is
decided:

1. **Real-history backtest first (M9).** Before any threshold is
   trusted, run the signal (5% and 10%, backstop 14d) on real daily
   BTC closes 2020–2026, with costs, funding, and the +50%
   liquidation boundary — the same backtest the adversarial review
   demands for the whole project. If the signal does not beat weekly
   batching on real history, drop it. Toy tuning must stop here.
2. **Threshold and backstop, if the backtest supports it.** The
   evidence here points to the strict variant (10%) over the primary
   (5%), and to a cooldown between signal fires to kill the
   clustering (§6.4) — but both choices must come from the backtest,
   not from this document.
3. **On-chain feasibility.** A keeper implementing T18 needs 7 days of
   price history on-chain (oracle reads or a TWAP — which is Tese 8's
   territory) and a rule the contract can check cheaply. Momentum over
   closes is computable, but it adds state and gas to every keeper
   check, and the signal's daily evaluation must not become a new
   keeper-exploit surface (cf. the keeper gap in Tese 4).
4. **Composition with the rest of the plan.** T18 is a trigger rule; it
   composes with the USDC package (cheaper settlements, boundary
   ≈ +100%) and with Tese 1 (lazy settlement: pay less per fire), and
   it competes with Tese 3's deviation trigger (a level rule — the two
   would need one combined policy, not two triggers firing
   independently). None of those combinations is simulated here.

## 11. Verdict

Mixed, and the mix is the finding. The signal idea is sound in the
regime it was designed for — quiet, mean-reverting markets, where it
rebalances twice a month instead of thirty times and ends a 30-day
±2% sideways stretch at −0.06% against daily's −2.06% — and it tracks
trends better than the weekly calendar (crash +102.31% vs +93.35%;
regime year −8.44% vs −37.46%). But the primary 5% threshold is too
sensitive for a 2%-a-day market: 136–146 fires a year, −4.00% to
−4.29%/year of execution drag, ~2.6× the weekly package it was meant
to beat. The strict 10% variant fixes the cost on one seeded year and
not the other. And three failure modes are structural, not tunable:
a momentum signal cannot tell a periodic oscillation from a trend
(11 of 12 fires whipsawed at ±5%), it is blind for the first 6 days
of any trend (−21.79% behind daily on day 7 of the crash), and it
cannot foresee a single-day jump (NAV US$ 49,500 with or without the
signal after a +45% day).

**Recommendation: do not adopt T18 as written. Keep it as a
candidate trigger and let the real-history backtest (M9) decide
whether the strict variant survives contact with actual BTC — that
backtest, not more toy tuning, is the next step.**

---

*Local-only radical thesis, 2026-12-11. Simulation:
`simulation/sim_t18_sinal.py`. No personal data. No upload, no deploy,
no real money.*

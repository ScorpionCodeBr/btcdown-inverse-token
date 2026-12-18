# Real-history evidence — the adopted design replayed on 2020–2026

Measured 2026-12-17 with `simulation/real_history.py` (committed data
snapshot in `simulation/data/`, engine pinned by
`simulation/test_real_history.py`). Before this, the intelligence had
only been measured on seeded synthetic GBM, and that model omitted
the vault's 10% deviation crank — its baseline was not the shipped
vault. Synthetic numbers stay labelled emulation in
docs/INTELLIGENCE.md; the numbers below are the market evidence, and
where they disagree with the emulation, these win.

## Method (and what it cannot see)

BTCUSDT spot 4h closes 2020-01-01..2026-11-30 (15,154 bars), 7,578
real settled 8h perpetual funding payments (a major venue's public
archive — a **proxy** for the design venue's funding, which has no
multi-year archive; the forward register below uses the design
venue's own). Rules faithful to the contract: weekly batch, 10%
deviation crank, exact `adoptedIntelligenceParams()` for stop-only,
crank every 4h. Costs: mint and redemption 10 bps each, maker 1.5 bps
on every traded delta (stress column 9.5 bps = taker + 5 bps
slippage). Excluded and named: gas and the unpaid permissionless
cranks (fixed costs; `no_crank` shows weekly-only liveness),
intra-4h gaps and intra-bar liquidation (invisible at 4h closes —
with the 10% cash buffer the emulated liquidation boundary is about
+81% with no top-up, docs/CALIBRATION.md, not the model's +100%
zero), maker non-fills, depeg, venue insolvency. Historical, not a
forecast. Overlapping windows are not independent samples.

Further limits, named rather than hidden (the engine's docstring is
the full list): a maker fill is assumed instant at the bar close,
while the shipped ladder rests, reprices and can escalate or cancel,
so real fills lag the close and may differ in price; the oracle gates
(stale or >1% divergent prices pausing a crank) never fire here; spot
closes stand in for the BTC oracle and the perp mark, so basis and
stablecoin depeg are absent from the price series; funding inside a
bar (the forward hourly register) is applied on the bar-close
notional, not the hourly mark; mint/redemption fees are charged in
full to this holder, although on-chain they accrue to NAV except the
insurance split, and batch netting can shrink the traded delta — both
make this holder's costs conservative; dust deltas (an absolute US$
floor) depend on AUM and are not modelled; the cash buffer does not
scale the short, it only moves the liquidation boundary, which stays
invisible at closes.

## The owner's criterion, answered with numbers

**Does it gain net when BTC falls? The pure design: yes, in every
window measured.** Rolling 26-week windows where BTC fell ≥20%
(66 windows, BTC median −40.0%): pure median **+44.7%**, worst
**+2.6%**, positive **100%**, never dead. Calendar 2022 (BTC −64.7%):
**+100.7%**. The 2021-11..2022-11 bear (BTC −75.8%): **+167.3%**.
2026 to Nov 30 (BTC −33.9%): **+28.7%**.

**Does the stop-only intelligence improve that? In the median fall
slightly (+47.9%), in the tail it can ruin the trade.** Its worst
fall window **loses 18.9% while BTC falls ≥20%**; the 2021-05..07
crash pays **+6.4% instead of +56.7%** pure (rebound stops exit,
re-entry lags the renewed fall); the full bear pays +118.0% instead
of +167.3%; 2026 pays +13.4% instead of +28.7%. What it buys is real
too: rise windows (164, BTC median +53.3%) lose a median **−33.5%
instead of −41.5%**, worst −77.0% instead of −84.6%, and the
2020-03 crash-and-rebound finishes **+3.9% instead of −22.4%**. It
is path insurance with a fat, regime-dependent premium — not a free
improvement, and judged strictly by "net profit when BTC falls" the
pure design is the more reliable earner. That is why the intelligence
ships **opt-in and off by default**, and this evidence says keep it
that way until the forward reading says otherwise. Thresholds were
NOT re-tuned on this history: tuning stops on the same data that
judges them is overfitting, and the forward register exists to judge
the adopted values honestly.

**Sideways is the bleed, quantified.** 105 windows (BTC median
−0.5%): pure median **−11.5% per 26 weeks**, positive only 24%;
stop-only −8.7%. Path decay plus costs eat roughly a tenth of NAV
per half year of chop even though funding was mostly received. A
holder who cannot say why BTC should fall in their holding window
should not hold this. **Buy-and-hold over the full history is
−97.7% pure / −90.4% stop-only** (BTC +704%): DOWN is a tactical
fall instrument, never a savings asset, and no document here may
imply otherwise.

**Crank liveness matters less than feared, except for safety.**
Weekly-only (`no_crank`) often matches or beats weekly+band on
return (bear +187.7% vs +167.3% — fewer whipsaw resizes), but it
carries the full intra-week leverage drift toward the ~+81%
liquidation boundary and its worst fall window is negative (−1.1%).
The band is margin defence, not alpha; the stops simply do not fire
if nobody cranks, and cranks are unpaid — an open incentive gap, not
a solved one.

Costs are not the story: the stress column (9.5 bps/delta) moves
results by roughly 1–4 points. Funding and path shape are the story.
Correction, 2026-12-17, before any forward reading: the engine was
not charging the opening 1x delta or the closing delta at redemption,
although the adapter charges every fill. Both are charged now (and
the redemption bar no longer resizes before closing); the numbers
above are the corrected run — they moved by at most a few tenths of
a point and no verdict changed. The forward engine is this same
`run`, so the pre-fixed criterion is judged with all NAV-scaling
costs, as written.

Correction, 2026-12-18, also before any forward reading: an
independent audit of the engine found that funding settlement stamps
carry millisecond jitter past the hour, so about half the settlements
were applied a bar late, on the resized notional (a jittered
entry/exit settlement could be wrongly received or dropped); that
weekly epochs were counted by bar index while the snapshot has one
missing 4h bar (2020-02-19), shifting every later epoch the contract
would not shift; that the intelligence crank was double-counted on
batch bars, where the settlement itself steps the state machine; and
three smaller defects (a near-dead NAV could go negative-quantity
instead of dead, the deviation band did not use the contract's
floored bps, and resize targets were post-fee where the contract
freezes them pre-fee). All are fixed, each pinned by a test in
`simulation/test_real_history.py`, and the numbers above are the
corrected run. No verdict changed: the pure design is still positive
in 100% of fall windows, stop-only can still miss a fall, sideways
still bleeds. The largest single window movement was the worst
sideways pure window, −38.4% to −36.3%; headline medians moved by
tenths. Thresholds were not re-tuned — the correction fixes the
measurement, never the rules being measured, and it landed before
the first forward reading, so no reading was judged by the old
engine.

**The unpaid-crank gap, counted.** Per 26 weeks on this history the
pure design transacts a median 34 times (max 55; weekly settles plus
deviation cranks that actually fire), weekly-only 26. The intelligence
as simulated cranks every 4h: median 1,096 calls, of which a median
112 actually move an anchor, change exposure or reset the cycle — a
keeper skipping exactly the inert bars replicates the path, one who
skips a state bar changes the anchors, and nobody is paid either way.
Maker ladders can add finalize/retry calls per resize. Gas itself is
a chain price, not evidence here; as labelled sensitivity only, at
US$ 1 per transaction the naive intelligence cadence costs about
US$ 1,096 per 26 weeks (110 bps of a US$ 100k vault, 11 bps of US$ 1M)
against about US$ 34 pure, and at US$ 0.10 a tenth of that. Small
vaults cannot carry a 4h keeper on an expensive chain; the pure
design barely notices. **Liquidation distance at closes:** the worst
4h close in any window, before that bar's crank, was 1.40x effective
leverage / +16.6% since the last resize with the band cranked, and
1.90x / +31.0% weekly-only — both far from the ~+81% emulated
liquidation boundary, at closes. Intra-4h extremes, gaps and a real
venue's margin rules remain invisible here and are not claimed.
What paying these cranks could look like is measured, option by
option, in docs/CRANK_INCENTIVES.md — a design study only, nothing
adopted; whether to pay at all is the owner's decision.

## Forward measurement (calendar time, not backtest)

`simulation/forward_measurement.py`, register started 2026-12-17,
append-only, design venue's own hourly settled funding, no proxy.
Readings fixed in advance: **2027-01-14** (4 weeks, sanity only),
**2027-03-11** (12 weeks), **2027-06-17** (26 weeks — the reading
that counts). Criterion: in a fall window the pure design must finish
net positive after all NAV-scaling costs; stop-only is kept only if
it surrenders no more than 10 points of the pure fall gain while
saving at least 5 points in a rise; a sideways window is reported as
the bleed it is. Weeks that have not passed will not be faked. Each
dated reading is sliced at its pre-fixed date, so reading late never
adds calendar to the window being judged, and gaps in either series
(price bars or hourly funding settlements) are warned about and left
unfilled — a missing hour is never silently treated as a zero rate
without saying so.

## Full output

Reproduce: `python3 simulation/real_history.py` (committed snapshot)
or `--fetch` to refresh from the public sources. Calendar years,
named episodes and rolling windows print in full; the headline tables
above are copied from the corrected 2026-12-18 run.

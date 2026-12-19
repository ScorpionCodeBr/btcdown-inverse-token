#!/usr/bin/env python3
"""Win-in-the-fall / stop-in-the-rise triggers vs pure weekly -1x (V2).

EMULATION, not market evidence and not a return promise: BTC paths are
synthetic hourly GBM with fixed seeds and stated drift/volatility, plus
hand-built deterministic paths. No real price, funding or venue data.
Funding is an explicit scenario parameter (annual rate received by the
short when positive, paid when negative), never a forecast.

Question (owner criterion, 2026-12-15): can internal intelligence make
DOWN profit net of costs while BTC falls, stop out on a reversal so the
profit is not handed back, and stay quiet sideways -- and what does that
insurance cost in whipsaw and in a continued fall, measured against the
adopted pure weekly-batch -1x (USDC collateral, 1x short)?

Model: NAV0 = 1. Between trades qty is fixed, so NAV moves with the
short. A trade sets qty = exposure * NAV / P and pays maker 1.5 bps on
the traded delta notional (taker = 3x fees). Funding accrues hourly on
the actual short notional. Every strategy resets exposure to 1x at the
weekly batch (the adopted cadence) and re-anchors its reference/trough
there; triggers only act intra-epoch. No trigger fires inside the quiet
band, so sideways paths trade only at the weekly batch.

Strategies (exposure = target short notional / NAV):
- pure_weekly: exposure always 1 (baseline, the adopted design).
- tp_only: take-profit steps as BTC falls from the epoch reference:
  -10% -> 0.75, -20% -> 0.50, -30% -> 0.25 (locks profit, gives up
  further fall gains; never re-adds intra-epoch).
- stop_only: adverse stop as BTC rises from the epoch reference:
  +10% -> 0.50, +20% -> 0; plus reversal stop: rebound +7.5% from the
  epoch trough after a fall of at least 10% -> 0.50, +15% -> 0.
- combined: tp_only + stop_only (the candidate intelligence).
- combined_wide: TP -15% -> 0.50, -30% -> 0.25; adverse +15% -> 0;
  reversal +10% from trough (after -15%) -> 0. Fewer, later trades.
- combined_tight: TP -5% -> 0.75, -10% -> 0.50, -20% -> 0.25;
  adverse +5% -> 0.50, +10% -> 0; reversal +5% (after -5%) -> 0.
  Earlier protection, more whipsaw expected.

Regimes (26 weeks, vol 60%/yr, 60 seeded paths each, trigger crank 4-hourly):
fall (drift -80%/yr), rise (+80%/yr), sideways (0), whipsaw (drift
alternates +-160%/yr every week, so each weekly reset re-enters just
before the turn). Metrics: mean/median final NAV return, 10th pct,
mean max NAV drawdown, trades, fees (bps of NAV0). Deterministic paths
pin the intuition without seed noise.
"""
import numpy as np

SEED = 20261215
PATHS = 60
STEP_H = 4  # trigger crank every 4h on regime paths
WEEKS = 26
HOURS = WEEKS * 168
VOL = 0.60
MAKER_BPS = 1.5
FUNDING_ANN = 0.10  # received by the short; sensitivity printed at -10%/0

# (fall_from_ref, exposure) steps, checked in order, exposure only falls
STRATEGIES = {
    "pure_weekly": dict(tp=[], adverse=[], reversal=None),
    "tp_only": dict(tp=[(0.10, 0.75), (0.20, 0.50), (0.30, 0.25)],
                    adverse=[], reversal=None),
    "stop_only": dict(tp=[], adverse=[(0.10, 0.50), (0.20, 0.0)],
                      reversal=(0.10, [(0.075, 0.50), (0.15, 0.0)])),
    "combined": dict(tp=[(0.10, 0.75), (0.20, 0.50), (0.30, 0.25)],
                     adverse=[(0.10, 0.50), (0.20, 0.0)],
                     reversal=(0.10, [(0.075, 0.50), (0.15, 0.0)])),
    "combined_wide": dict(tp=[(0.15, 0.50), (0.30, 0.25)],
                          adverse=[(0.15, 0.0)],
                          reversal=(0.15, [(0.10, 0.0)])),
    "combined_tight": dict(tp=[(0.05, 0.75), (0.10, 0.50), (0.20, 0.25)],
                           adverse=[(0.05, 0.50), (0.10, 0.0)],
                           reversal=(0.05, [(0.05, 0.0)])),
}


def run_path(prices, cfg, funding_ann=FUNDING_ANN, step_h=1):
    nav, qty, p_ref, trough, exposure = 1.0, 1.0, prices[0], prices[0], 1.0
    nav_ref = 1.0  # NAV at last trade; NAV = nav_ref + qty*(p_trade - p)
    p_trade = prices[0]
    fees = trades = 0.0
    peak, max_dd = 1.0, 0.0
    fund_h = funding_ann * step_h / (365 * 24)
    for h, p in enumerate(prices[1:], start=1):
        nav = nav_ref + qty * (p_trade - p)
        nav += qty * p * fund_h  # short receives positive funding
        nav_ref, p_trade = nav, p  # fold funding into the anchor
        if nav <= 0:
            return -1.0, 1.0, trades, fees
        peak = max(peak, nav)
        max_dd = max(max_dd, 1.0 - nav / peak)
        trough = min(trough, p)
        weekly = h % (168 // step_h) == 0
        target = exposure
        if weekly:
            target, p_ref, trough = 1.0, p, p
        else:
            for fall, exp in cfg["tp"]:
                if p <= p_ref * (1 - fall):
                    target = min(target, exp)
            for rise, exp in cfg["adverse"]:
                if p >= p_ref * (1 + rise):
                    target = min(target, exp)
            if cfg["reversal"]:
                min_fall, steps = cfg["reversal"]
                if trough <= p_ref * (1 - min_fall):
                    for rebound, exp in steps:
                        if p >= trough * (1 + rebound):
                            target = min(target, exp)
        if target != exposure or weekly:
            delta = target * nav - qty * p
            fee = abs(delta) * MAKER_BPS / 10_000
            if abs(delta) > 1e-12:
                trades += 1
                fees += fee
                nav -= fee
            qty, exposure = target * nav / p, target
            nav_ref, p_trade = nav, p
    return nav - 1.0, max_dd, trades, fees


def run_path_persistent(prices, cfg, funding_ann=FUNDING_ANN, step_h=1):
    """Combined triggers with state persisting across weekly batches.

    The weekly batch resizes to the *current* target exposure instead of
    restoring 1x. Cycle state: entry price, peak since entry, trough
    since peak. Exposure only falls intra-cycle, except two re-entries:
    trend resumption (new trough 2% below the trough that preceded a
    reversal cut restores the take-profit-step exposure for the current
    fall) and a 4-week time re-entry after any cut (a fresh cycle at
    the then price, decided at a weekly batch). A completed V (price
    back at the cycle peak after a >=10% fall and a reversal cut) also
    starts a fresh cycle. This is the candidate on-chain state machine;
    thresholds are parameters, not adopted values.
    """
    nav, exposure = 1.0, 1.0
    qty, nav_ref, p_trade = 1.0, 1.0, prices[0]
    entry = peak = trough = prices[0]
    cut_trough = None      # trough in force when a reversal cut fired
    cut_week = None        # week index of the last cut (time re-entry)
    fees = trades = 0.0
    peak_nav, max_dd = 1.0, 0.0
    fund_h = funding_ann * step_h / (365 * 24)
    steps_per_week = 168 // step_h
    for h, p in enumerate(prices[1:], start=1):
        nav = nav_ref + qty * (p_trade - p) + qty * p * fund_h
        nav_ref, p_trade = nav, p
        if nav <= 0:
            return -1.0, 1.0, trades, fees
        peak_nav = max(peak_nav, nav)
        max_dd = max(max_dd, 1.0 - nav / peak_nav)
        peak = max(peak, p)
        trough = min(trough, p)
        week = h // steps_per_week
        weekly = h % steps_per_week == 0
        fall = 1.0 - trough / peak
        target = exposure
        for f, exp in cfg["tp"]:
            if p <= peak * (1 - f):
                target = min(target, exp)
        for rise, exp in cfg["adverse"]:
            if p >= entry * (1 + rise):
                target = min(target, exp)
        if cfg["reversal"]:
            min_fall, steps = cfg["reversal"]
            if fall >= min_fall:
                for rebound, exp in steps:
                    if p >= trough * (1 + rebound) and exp < target:
                        target = exp
                        cut_trough = trough
        # Re-entries (only ever raise exposure back toward a rule level).
        if cut_trough is not None and p <= cut_trough * 0.98:
            tp_level = 1.0
            for f, exp in cfg["tp"]:
                if p <= peak * (1 - f):
                    tp_level = min(tp_level, exp)
            target = max(target, tp_level)
            cut_trough = None
        fresh_cycle = False
        if weekly and exposure < 1.0 and cut_week is not None \
                and week - cut_week >= 4:
            fresh_cycle = True
        if cut_trough is not None and fall >= 0.10 and p >= peak:
            fresh_cycle = True
        if fresh_cycle:
            entry = peak = trough = p
            cut_trough = cut_week = None
            target = 1.0
        if target < exposure:
            cut_week = week
        if target != exposure or weekly:
            delta = target * nav - qty * p
            if abs(delta) > 1e-12:
                fee = abs(delta) * MAKER_BPS / 10_000
                trades += 1
                fees += fee
                nav -= fee
            qty, exposure = target * nav / p, target
            nav_ref, p_trade = nav, p
    return nav - 1.0, max_dd, trades, fees


def regime_paths(drift_ann, alternating=False):
    rng = np.random.default_rng(SEED + int(abs(drift_ann) * 100)
                                + (7 if alternating else 0)
                                + (1 if drift_ann > 0 else 0))
    sigma_h = VOL / np.sqrt(365 * 24)
    drift_h = drift_ann / (365 * 24)
    shocks = rng.normal(0.0, sigma_h, size=(PATHS, HOURS))
    if alternating:
        week = np.arange(HOURS) // 168
        sign = np.where(week % 2 == 0, 1.0, -1.0)
        shocks += (drift_h - 0.5 * sigma_h**2) * sign
    else:
        shocks += drift_h - 0.5 * sigma_h**2
    prices = np.exp(np.cumsum(shocks, axis=1))
    return np.hstack([np.ones((PATHS, 1)), prices])


def deterministic():
    """Hand-built hourly paths (geometric interpolation between anchors)."""
    def path(anchors):  # anchors: (week, price multiple)
        pts = [(int(w * 168), p) for w, p in anchors]
        out = []
        for (h0, p0), (h1, p1) in zip(pts, pts[1:], strict=False):
            out.extend(np.exp(np.linspace(np.log(p0), np.log(p1),
                                          h1 - h0, endpoint=False)))
        out.append(pts[-1][1])
        return np.array(out)
    return {
        "fall-40%_then_rebound+67%_net0": path([(0, 1), (4, 0.6), (8, 1.0)]),
        "fall-40%_continued_to-60%": path([(0, 1), (4, 0.6), (8, 0.4)]),
        "rise+40%_then_flat": path([(0, 1), (4, 1.4), (8, 1.4)]),
        "sideways_sine_+-5%": 1 + 0.05 * np.sin(
            np.arange(8 * 168 + 1) / 168 * 2 * np.pi),
        "whipsaw_+-8%_weekly": path(
            [(w, 1.08 if w % 2 else 1.0) for w in range(9)]),
    }


def main():
    print("Intelligence triggers vs pure weekly -1x — EMULATED paths")
    print(f"(seeded GBM, vol {VOL:.0%}, {PATHS} paths x {WEEKS} weeks "
          f"hourly, maker {MAKER_BPS} bps on delta, funding "
          f"{FUNDING_ANN:+.0%}/yr received by short; taker = 3x fees).")
    runners = {n: (lambda row, cfg, f=FUNDING_ANN, sh=STEP_H:
                   run_path(row, cfg, f, sh)) for n in STRATEGIES}
    for n in ("combined", "combined_wide", "stop_only"):
        runners[n + "_persistent"] = (
            lambda row, cfg, f=FUNDING_ANN, sh=STEP_H:
            run_path_persistent(row, cfg, f, sh))
    regimes = [("fall drift -80%/yr", regime_paths(-0.80)),
               ("rise drift +80%/yr", regime_paths(0.80)),
               ("sideways drift 0", regime_paths(0.0)),
               ("whipsaw +-160%/yr weekly", regime_paths(1.60, True))]
    for label, paths in regimes:
        print(f"\n{label}:  (BTC median final "
              f"{np.median(paths[:, -1]) - 1:+.1%})")
        print("  strategy       | mean ret | med ret | p10 ret | "
              "maxDD | trades | fees bps")
        for name, runner in runners.items():
            cfg = STRATEGIES[name.replace("_persistent", "")]
            res = [runner(row[::STEP_H], cfg) for row in paths]
            ret = np.array([r[0] for r in res])
            print(f"  {name:15} | {ret.mean():+8.1%} | "
                  f"{np.median(ret):+7.1%} | {np.percentile(ret, 10):+7.1%} | "
                  f"{np.mean([r[1] for r in res]):5.1%} | "
                  f"{np.mean([r[2] for r in res]):6.1f} | "
                  f"{np.mean([r[3] for r in res]) * 10_000:7.2f}")
    print("\nDeterministic paths (8 weeks, funding +10%/yr): final NAV ret")
    for label, prices in deterministic().items():
        row = "  ".join(
            f"{name} {run_path(prices, cfg)[0]:+.1%}"
            for name, cfg in STRATEGIES.items())
        row += "  " + "  ".join(
            f"{n}_persistent "
            f"{run_path_persistent(prices, STRATEGIES[n])[0]:+.1%}"
            for n in ("combined", "combined_wide", "stop_only"))
        print(f"  {label:34} BTC {prices[-1] - 1:+.0%} | {row}")
    print("\nFunding sensitivity, sideways regime, combined vs pure "
          "(mean ret):")
    paths = regimes[2][1]
    for f in (-0.10, 0.0, 0.10):
        vals = {n: np.mean([run_path(r[::STEP_H], STRATEGIES[n], f, STEP_H)[0] for r in paths])
                for n in ("pure_weekly", "combined")}
        print(f"  funding {f:+.0%}/yr: pure {vals['pure_weekly']:+.2%}  "
              f"combined {vals['combined']:+.2%}")
    print("\nRead: triggers are path insurance, not alpha. Under zero-drift")
    print("GBM no trigger rule creates expected profit; it trades continued-")
    print("fall upside and whipsaw fees for reversal/adverse protection.")


if __name__ == "__main__":
    main()

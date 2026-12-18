#!/usr/bin/env python3
"""What would paying BTCDOWN's permissionless cranks cost?

No network, no forecast, no chain price.  This is arithmetic on call
counts already measured on real 2020-2026 history, crossed with
labelled sensitivity values for the all-in payment per transaction.

Sources
-------
* Call counts: docs/REAL_HISTORY.md, "The unpaid-crank gap, counted"
  (measured 2026-12-17, corrected 2026-12-18, by simulation/real_history.py on 4h closes,
  rolling 26-week windows).  Pure design: median 34 transactions per
  26 weeks, max 55; weekly-only 26; the stop-only intelligence as
  simulated cranks a median 1,096 times in total, of which a median
  112 intelligence calls actually move an anchor, change exposure or
  reset the cycle.
* One correction to how those numbers are usually quoted, re-measured
  from the same engine (``--remeasure`` below reproduces it): 112 is
  the intelligence *component* only.  The whole vault, cranking only
  when something changes state (weekly settles + deviation cranks +
  state-changing intelligence calls, median of the per-window sum),
  transacts a median 142 times per 26 weeks (max 262).  Budgeting 112
  would under-fund the vault, so both rows are printed and 142 is the
  operational one.
* Fees: mint and redemption 10 bps each (docs/REAL_HISTORY.md);
  insurance takes 25% of those fees (docs/OWNER_DECISIONS.md #5).

Conventions and limits
----------------------
* "Per year" is two 26-week halves (52 weeks), not a calendar claim.
* US$ 0.10 / 1 / 10 per transaction are sensitivity points for the
  *payment* per paid crank, not prices of any chain.  If the number is
  read as gas alone, a bounty that motivates anyone must exceed it, so
  the tables are then a break-even floor and every figure scales
  linearly with the bounty actually chosen.
* Counts are the simulated cadence at 4h closes.  Maker ladders can
  add finalize/retry calls per resize (not counted), and a bounty paid
  for every anchor tick could make keepers call far more often than
  every 4h -- see docs/CRANK_INCENTIVES.md.  Medians are medians of
  overlapping windows, not independent samples and not a promise.
* "Flow" is gross fee-bearing mint plus redemption volume.  A holder
  who mints and later redeems contributes both legs.

Usage:  python3 simulation/crank_bounty.py [--check] [--remeasure]
``--check`` runs the sanity asserts only.  ``--remeasure`` re-derives
the call counts from simulation/real_history.py and its committed
data snapshot (takes seconds, still no network) instead of trusting
the constants above.
"""

import sys

# --- measured call counts per 26 weeks (see Sources) -------------------
# name: (median, max or None, what it is)
SCENARIOS = {
    "pure (weekly+band)": (34, 55, "shipped default, triggers only"),
    "intel state calls only": (112, None, "intelligence component, NOT whole vault"),
    "intel state-only vault": (142, 262, "weekly+deviation+state intel (operational)"),
    "intel naive 4h": (1096, 1111, "every 4h call, inert ones included"),
}
WEEKLY_ONLY = 26            # per 26 weeks, docs/REAL_HISTORY.md
HALVES_PER_YEAR = 2         # 52 weeks
VAULTS = (10_000, 100_000, 1_000_000, 10_000_000)
TX_PAYMENTS = (0.10, 1.00, 10.00)   # labelled sensitivity, not a chain price
FEE_BPS = 10.0              # mint and redemption, each leg
INSURANCE_SHARE = 0.25      # of fees, docs/OWNER_DECISIONS.md #5
# Crank slices of fees worth pricing: a quarter (same size as insurance,
# half the fee still left in NAV) and the ceiling (everything insurance
# does not take -- nothing left in NAV).
CRANK_FEE_SHARES = (0.25, 1.0 - INSURANCE_SHARE)
BPS = 10_000.0


def annual_calls(per_26w):
    return per_26w * HALVES_PER_YEAR


def annual_cost(per_26w, tx_payment):
    return annual_calls(per_26w) * tx_payment


def bps_per_year(per_26w, tx_payment, vault):
    return annual_cost(per_26w, tx_payment) / vault * BPS


def min_vault(per_26w, tx_payment, budget_bps):
    """Smallest vault whose annual crank bill fits in budget_bps of NAV."""
    return annual_cost(per_26w, tx_payment) * BPS / budget_bps


def required_flow(per_26w, tx_payment, crank_share):
    """Gross annual mint+redemption flow (US$) whose crank fee slice
    exactly pays the annual crank bill.  Independent of vault size;
    express it against NAV to judge whether it is plausible."""
    return annual_cost(per_26w, tx_payment) / (FEE_BPS / BPS * crank_share)


def drip_budget(vault, drip_bps):
    return vault * drip_bps / BPS


def money(x):
    if x >= 1_000_000:
        return f"US$ {x / 1e6:,.2f}M"
    if x >= 10_000:
        return f"US$ {x / 1e3:,.1f}k"
    return f"US$ {x:,.2f}"


def check():
    # The quoted history numbers, re-derived: docs/REAL_HISTORY.md says
    # the naive cadence at US$ 1/tx is about US$ 1,096 per 26 weeks,
    # 110 bps of a US$ 100k vault and 11 bps of US$ 1M (per 26 weeks).
    assert SCENARIOS["intel naive 4h"][0] * 1.00 == 1096
    assert round(1096 / 100_000 * BPS) == 110
    assert round(1096 / 1_000_000 * BPS) == 11
    # 112 is a component: the operational state-only vault must exceed it,
    # and must exceed the pure design; naive must exceed everything.
    assert (SCENARIOS["pure (weekly+band)"][0]
            < SCENARIOS["intel state calls only"][0]
            < SCENARIOS["intel state-only vault"][0]
            < SCENARIOS["intel naive 4h"][0])
    # Insurance plus the ceiling crank slice is the whole fee, no more.
    assert INSURANCE_SHARE + CRANK_FEE_SHARES[-1] == 1.0
    # Inverses really invert.
    for per_26w, _, _ in SCENARIOS.values():
        for tx in TX_PAYMENTS:
            for budget in (10, 50):
                v = min_vault(per_26w, tx, budget)
                assert abs(bps_per_year(per_26w, tx, v) - budget) < 1e-9
            for share in CRANK_FEE_SHARES:
                flow = required_flow(per_26w, tx, share)
                assert abs(flow * FEE_BPS / BPS * share
                           - annual_cost(per_26w, tx)) < 1e-6
    # Linearity the document relies on: 10x the payment, 10x the bill;
    # 10x the vault, a tenth of the bps.
    assert annual_cost(34, 10.0) == 10 * annual_cost(34, 1.0)
    assert abs(bps_per_year(142, 1.0, 100_000)
               - 10 * bps_per_year(142, 1.0, 1_000_000)) < 1e-9
    # OWNER_DECISIONS #5 cross-check: 10%-of-NAV weekly flow at 10 bps,
    # 25% to insurance, is ~13 bps of NAV a year to the fund.
    fees_bps = 0.10 * 52 * FEE_BPS
    assert round(fees_bps * INSURANCE_SHARE) == 13
    print("check: all sanity asserts pass")


def remeasure():
    """Re-derive the counts from the committed snapshot (no network)."""
    import os
    import statistics
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import real_history as r

    prices, funding = r.load()
    n = 26 * r.STEPS_PER_WEEK
    pure, intel = [], []
    for s in range(0, len(prices) - n, r.STEPS_PER_WEEK):
        sl = prices[s:s + n + 1]
        pure.append(r.run(sl, funding))
        intel.append(r.run(sl, funding, intelligence=True))
    total = lambda x: (x["weekly_settles"] + x["deviation_cranks"]
                       + x["intelligence_cranks"])
    state = lambda x: (x["weekly_settles"] + x["deviation_cranks"]
                       + x["intelligence_state_cranks"])
    got = {
        "pure (weekly+band)": (statistics.median(map(total, pure)),
                               max(map(total, pure))),
        "intel state calls only": (
            statistics.median(x["intelligence_state_cranks"] for x in intel),
            None),
        "intel state-only vault": (statistics.median(map(state, intel)),
                                   max(map(state, intel))),
        "intel naive 4h": (statistics.median(map(total, intel)),
                           max(map(total, intel))),
    }
    print(f"re-measured on {len(pure)} overlapping 26-week windows:")
    for name, (med, mx) in got.items():
        want_med, want_max, _ = SCENARIOS[name]
        print(f"  {name:24} median {med:.0f}  max "
              f"{'-' if mx is None else mx}")
        assert med == want_med, (name, med, want_med)
        assert mx == want_max, (name, mx, want_max)
    print("  constants in this file match the engine exactly")


def main():
    if "--remeasure" in sys.argv:
        remeasure()
        return
    check()
    if "--check" in sys.argv:
        return

    print("\nMeasured call counts (docs/REAL_HISTORY.md; 4h closes, "
          "overlapping\n26-week windows).  Weekly-only would be "
          f"{WEEKLY_ONLY} per 26 weeks.")
    for name, (med, mx, what) in SCENARIOS.items():
        print(f"  {name:24} median {med:5d}/26w  max "
              f"{'-':>5}" if mx is None else
              f"  {name:24} median {med:5d}/26w  max {mx:5d}", end="")
        print(f"  = {annual_calls(med):5d}/yr   {what}")

    print("\n== Annual bill in bps of NAV, by vault size ==")
    print("Payment per paid crank is labelled sensitivity, not a chain "
          "price.\nRead a row as: this is also the NAV drip (bps/yr) "
          "that would fund it.")
    for tx in TX_PAYMENTS:
        print(f"\n  US$ {tx:,.2f} per paid crank")
        print(f"    {'scenario':24} {'US$/yr':>10} " +
              " ".join(f"{money(v):>11}" for v in VAULTS))
        for name, (med, _, _) in SCENARIOS.items():
            print(f"    {name:24} {annual_cost(med, tx):10,.2f} " +
                  " ".join(f"{bps_per_year(med, tx, v):10.2f}b"
                           for v in VAULTS))

    print("\n== Smallest vault that carries the bill inside a budget ==")
    for tx in TX_PAYMENTS:
        print(f"\n  US$ {tx:,.2f} per paid crank")
        print(f"    {'scenario':24} {'<=10 bps/yr':>14} {'<=50 bps/yr':>14}")
        for name, (med, _, _) in SCENARIOS.items():
            print(f"    {name:24} {money(min_vault(med, tx, 10)):>14} "
                  f"{money(min_vault(med, tx, 50)):>14}")

    print("\n== One year pre-funded, up front ==")
    print("Median = two median halves.  Stress = two worst measured "
          "halves back\nto back, which was never observed as a year; it "
          "is a ceiling, not\na forecast.  Maker finalize/retry calls "
          "are in neither.")
    for tx in TX_PAYMENTS:
        print(f"\n  US$ {tx:,.2f} per paid crank")
        for name, (med, mx, _) in SCENARIOS.items():
            stress = "-" if mx is None else money(annual_cost(mx, tx))
            print(f"    {name:24} median {money(annual_cost(med, tx)):>12}"
                  f"   stress {stress:>12}")

    print("\n== Paying from mint/redemption fees instead ==")
    print(f"Fees are {FEE_BPS:.0f} bps per leg; insurance already takes "
          f"{INSURANCE_SHARE:.0%}, so at\nmost {CRANK_FEE_SHARES[-1]:.0%} "
          "of the fee (7.5 bps of flow) is left, and taking all\nof it "
          "leaves nothing compounding in NAV.  A 25% crank slice is "
          "2.5 bps\nof flow, the same size as insurance.")
    for weekly in (0.10, 0.25):
        fees = weekly * 52 * FEE_BPS
        print(f"  At {weekly:.0%}-of-NAV gross flow a week "
              f"(the OWNER_DECISIONS #5 examples):\n"
              f"    fees {fees:.1f} bps NAV/yr = insurance "
              f"{fees * INSURANCE_SHARE:.1f} + crank slice at 25% "
              f"{fees * 0.25:.1f} + left in NAV {fees * 0.50:.1f};\n"
              f"    giving cranks everything insurance does not take "
              f"would be {fees * 0.75:.1f} bps/yr.")
    print("\n  Gross annual flow whose fee slice exactly pays the bill, "
          "as a\n  multiple of NAV (x NAV/yr; 5.2x is 10% of NAV every "
          "week):")
    for tx in TX_PAYMENTS:
        for share in CRANK_FEE_SHARES:
            print(f"\n  US$ {tx:,.2f}/crank, cranks get {share:.0%} of fees")
            print(f"    {'scenario':24} {'flow US$/yr':>13} " +
                  " ".join(f"{money(v):>11}" for v in VAULTS))
            for name, (med, _, _) in SCENARIOS.items():
                flow = required_flow(med, tx, share)
                print(f"    {name:24} {flow:13,.0f} " +
                      " ".join(f"{flow / v:10.2f}x" for v in VAULTS))

    print("\n== What a flat NAV drip buys ==")
    for drip in (10, 50):
        print(f"  {drip} bps/yr drip: " + ", ".join(
            f"{money(v)} vault -> {money(drip_budget(v, drip))}/yr"
            for v in VAULTS))
    print("  Compare with the US$/yr column above: a drip is a permanent "
          "drag\n  sized to NAV, while the crank bill is a fixed cost "
          "sized to the\n  chain, so the same drip is useless on a small "
          "vault and wasteful\n  on a large one unless the pot is capped "
          "and the drip pauses when full.")

    print("\nNot in any number above: maker finalize/retry calls, gas "
          "spikes in\nthe volatile weeks when stops matter most, keeper "
          "infrastructure and\nfailed races for the same bounty, and any "
          "extra calls a per-anchor\nbounty would itself induce.  "
          "Historical counts, not a forecast.")


if __name__ == "__main__":
    main()

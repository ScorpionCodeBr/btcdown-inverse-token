#!/usr/bin/env python3
"""T60 -- Denomination drift: the US$ 100 unit does not stay US$ 100.

Question: the initial DOWN price (US$ 100) is an arbitrary unit
choice, but no thesis prices where that unit drifts. A daily -1x
token compounds: with BTC rising g per day the DOWN price scales
by (1-g) per day (before costs), so a secular BTC rise grinds the
unit toward cents, and a secular fall inflates it toward
thousands. Costs alone (BTC flat) also grind it down. The unit
price is economically irrelevant on-chain (18 decimals, fractional
mint/redeem), but it is not irrelevant at the edges: a fixed
US$ 0.01 tick is 0.01% of price at US$ 100 and 10% at US$ 0.10;
minimum tickets and display/rounding conventions assume a sane
unit. Fixing it after the fact is the hard part: an ERC-20 cannot
split/reverse-split balances held everywhere (pools, lending
markets T38, allowances) without a migration or a rebasing token,
and a migration strands whoever does not move (the T59 ghost,
created on purpose). The cheap decisions are ex ante: the initial
price (each 10x buys a fixed number of days of drift), a declared
redenomination band/trigger, or an explicit "never split, the
unit is whatever it is" clause.

Model: DOWN0 = US$ 100, daily factor (1-g) for constant BTC daily
return g, gross of funding/fees except the drag rows. Drag grades
are from the repo: 0.18%/day (full daily taker settlement,
scenario 8) and 0.30%/day (full cost stack, scenario 19); the
section-10 package at -1.55%/year is shown for contrast. Tick
US$ 0.01 is illustrative (no venue tick is quoted in the repo).
Constant-g paths are hand paths, no real history (M9). Stdlib
only. Self-checks at the end. Writes results_t60_denominacao.csv.
"""

import csv
import math
import os

PRICE0 = 100.0
TICK = 0.01


def row(key, caso, preco, dias, extra=0.0):
    return {
        "key": key,
        "caso": caso,
        "preco_down_usd": round(preco, 4),
        "dias": round(dias, 1),
        "extra": round(extra, 4),
    }


def days_to(target, daily_factor, start=PRICE0):
    return math.log(target / start) / math.log(daily_factor)


def main():
    rows = [row("T60-A", "inicio", PRICE0, 0)]
    # Secular BTC rise: price after 365 days, extra = BTC multiple.
    for key, g in (("T60-B", 0.002), ("T60-C", 0.005),
                   ("T60-D", 0.01), ("T60-E", 0.02)):
        rows.append(row(key, f"BTC +{g:.1%}/dia por 365 dias",
                        PRICE0 * (1 - g) ** 365, 365,
                        extra=(1 + g) ** 365))
    # Days for the unit to grind to US$ 1 / US$ 0.10.
    for key, g, target in (("T60-F", 0.005, 1.0), ("T60-G", 0.01, 1.0),
                           ("T60-H", 0.01, 0.10), ("T60-I", 0.02, 1.0)):
        rows.append(row(key, f"BTC +{g:.1%}/dia ate US$ {target:.2f}",
                        target, days_to(target, 1 - g)))
    # Secular BTC fall: unit inflates; days to US$ 10,000.
    for key, g in (("T60-J", -0.005), ("T60-K", -0.01)):
        rows.append(row(key, f"BTC {g:.1%}/dia por 365 dias",
                        PRICE0 * (1 - g) ** 365, 365,
                        extra=(1 + g) ** 365))
    rows.append(row("T60-L", "BTC -1.0%/dia ate US$ 10000",
                    10_000.0, days_to(10_000.0, 1.01)))
    # Cost drag alone, BTC flat: taker settlement / full stack /
    # section-10 package (-1.55%/year as a daily factor).
    for key, d, label in (("T60-M", 0.0018, "arrasto 0.18%/dia 365d"),
                          ("T60-N", 0.0030, "arrasto 0.30%/dia 365d")):
        rows.append(row(key, label, PRICE0 * (1 - d) ** 365, 365))
    rows.append(row("T60-O", "arrasto 0.30%/dia ate US$ 1",
                    1.0, days_to(1.0, 1 - 0.0030)))
    pkg_daily = 1 - (1 - 0.0155) ** (1 / 365)
    rows.append(row("T60-P", "pacote -1.55%/ano por 365 dias",
                    PRICE0 * (1 - pkg_daily) ** 365, 365))
    # Fixed tick as % of price (extra = tick pct).
    for key, p in (("T60-Q", 100.0), ("T60-R", 10.0),
                   ("T60-S", 1.0), ("T60-T", 0.10)):
        rows.append(row(key, f"tick 0.01 a preco {p:.2f} pct",
                        p, 0, extra=100.0 * TICK / p))
    # Initial price choice: days to US$ 1 at BTC +1%/day.
    for key, start in (("T60-U", 10.0), ("T60-V", 100.0),
                       ("T60-W", 1000.0)):
        rows.append(row(key, f"inicio US$ {start:.0f} ate US$ 1 a +1%/dia",
                        1.0, days_to(1.0, 0.99, start=start)))
    # Reverse split 100:1 at price 1 restores 100, supply /100;
    # split 100:1 at price 10,000 restores 100, supply x100.
    # extra = supply factor.
    rows.append(row("T60-X", "reverse split 100:1 a US$ 1",
                    100.0, 0, extra=0.01))
    rows.append(row("T60-Y", "split 100:1 a US$ 10000",
                    100.0, 0, extra=100.0))

    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    assert abs(by["T60-C"]["preco_down_usd"] - 16.0481) < 0.001
    assert abs(by["T60-C"]["extra"] - 6.1747) < 0.001
    assert abs(by["T60-D"]["preco_down_usd"] - 2.5518) < 0.001
    assert abs(by["T60-E"]["preco_down_usd"] - 0.0627) < 0.001
    assert abs(by["T60-F"]["dias"] - 918.7) < 0.1
    assert abs(by["T60-G"]["dias"] - 458.2) < 0.1
    assert abs(by["T60-H"]["dias"] - 687.3) < 0.1
    assert abs(by["T60-I"]["dias"] - 227.9) < 0.1
    assert abs(by["T60-J"]["preco_down_usd"] - 617.4653) < 0.001
    assert abs(by["T60-K"]["preco_down_usd"] - 3778.3434) < 0.001
    assert abs(by["T60-L"]["dias"] - 462.8) < 0.1
    assert abs(by["T60-M"]["preco_down_usd"] - 51.8097) < 0.001
    assert abs(by["T60-N"]["preco_down_usd"] - 33.3989) < 0.001
    assert abs(by["T60-O"]["dias"] - 1532.8) < 0.1
    assert abs(by["T60-P"]["preco_down_usd"] - 98.45) < 0.001
    assert by["T60-Q"]["extra"] == 0.01
    assert by["T60-S"]["extra"] == 1.0
    assert by["T60-T"]["extra"] == 10.0
    # Each 10x of initial price buys the same days of drift
    assert abs((by["T60-V"]["dias"] - by["T60-U"]["dias"])
               - (by["T60-W"]["dias"] - by["T60-V"]["dias"])) < 0.2
    assert abs(by["T60-U"]["dias"] - 229.1) < 0.1
    assert abs(by["T60-W"]["dias"] - 687.3) < 0.1
    assert by["T60-X"]["preco_down_usd"] == 100.0
    assert by["T60-Y"]["preco_down_usd"] == 100.0

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t60_denominacao.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print("self-checks OK ->", out)


if __name__ == "__main__":
    main()

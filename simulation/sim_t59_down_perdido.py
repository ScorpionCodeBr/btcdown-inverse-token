#!/usr/bin/env python3
"""T59 — Lost DOWN (ghost supply): trapped NAV nobody benefits from.

Question: every thesis so far prices losses on the backing or the
hedge; none prices the holder losing the DOWN itself (lost key,
dead holder, forgotten wallet). Lost BTC benefits remaining holders
through scarcity. Lost DOWN does not: the published price is
NAV / totalSupply and the ghost stays in totalSupply, so the price
does not move; and mint-at-NAV caps any secondary scarcity premium
at the mint price plus fee. The ghost share of NAV is simply
trapped, it follows the NAV as BTC moves, and it blocks the
full-redemption orphan sweep forever (that sweep only fires at
totalSupply == 0), so a vault whose active holders all left keeps
a 2x short on trapped NAV and keeps paying keeper fixed costs.

The design question is whether DOWN should have an inactivity
sweep (burn/transfer balances dormant for X years to remaining
holders or to insurance). That releases the trapped value but
confiscates the merely-dormant cold wallet, makes every holder
pay periodic liveness-proof gas (regressive on small balances),
and needs a timer rule that dust cannot reset.

Model: NAV0 = 90,000, supply 900 DOWN at US$ 100, BTC flat unless
stated, gross of mint/redeem fees except where stated. Lost-share
grades 1/5/10/25% of supply, annual loss-rate grades
0.1/0.5/1.0% of active supply, keeper fixed cost F = US$ 5/50 per
weekly lot (grades from T53) and liveness-proof gas F = US$ 5 are
illustrative, no source in the repo -- the true lost share is
unobservable by construction (lost and dormant look identical
on-chain). Inheritance, social recovery and legal escheat are out.
Stdlib only. Self-checks at the end.
Writes results_t59_down_perdido.csv.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0
PRICE0 = NAV0 / SUPPLY          # 100
MAX_FEE = 0.0010                # MAX_FEE_BPS = 10 in BTCDownVault


def row(key, caso, preso, float_ativo, preco, extra=0.0):
    return {
        "key": key,
        "caso": caso,
        "nav_preso_usd": round(preso, 2),
        "float_ativo_usd": round(float_ativo, 2),
        "preco_down_usd": round(preco, 4),
        "extra_usd": round(extra, 4),
        "preso_pct_nav0": round(100.0 * preso / NAV0, 4),
    }


def main():
    rows = []
    rows.append(row("T59-A", "normal sem perda", 0, NAV0, PRICE0))
    # Lost share lambda of supply: trapped = lambda * NAV, published
    # price unmoved (ghost stays in totalSupply), active float
    # shrinks; published NAV overstates float by 1/(1-lambda).
    for key, lam in (("T59-B", 0.01), ("T59-C", 0.05),
                     ("T59-D", 0.10), ("T59-E", 0.25)):
        rows.append(row(key, f"perdido {lam:.0%} do supply",
                        lam * NAV0, (1 - lam) * NAV0, PRICE0,
                        extra=NAV0 / ((1 - lam) * NAV0)))  # overstate x
    # Trapped value follows the NAV: lambda=10%, BTC -50% / +50%
    # in one period (NAV 135,000 / 45,000, reference example).
    rows.append(row("T59-F", "perdido 10% BTC-50%",
                    0.10 * 135_000, 0.90 * 135_000, 150.0))
    rows.append(row("T59-G", "perdido 10% BTC+50%",
                    0.10 * 45_000, 0.90 * 45_000, 50.0))
    # Scarcity premium cap: mint at NAV + max fee caps secondary.
    rows.append(row("T59-H", "teto premio escassez mint+taxa",
                    0.10 * NAV0, 0.90 * NAV0,
                    PRICE0 * (1 + MAX_FEE)))
    # All active holders redeem (gross): remaining NAV = trapped,
    # supply = ghost 90 DOWN, price still 100, orphan sweep never
    # fires (totalSupply > 0), short stays 2x trapped NAV.
    rows.append(row("T59-I", "ativos resgatam todos fantasma fica",
                    0.10 * NAV0, 0, PRICE0, extra=2 * 0.10 * NAV0))
    # Ghost vault keeper fixed cost: weekly lot F (T53 grades)
    # against trapped NAV 9,000; extra = years to deplete at F=50
    # pace (linear, BTC flat, proportional costs ignored).
    for key, f in (("T59-J", 5.0), ("T59-K", 50.0)):
        annual = 52 * f
        rows.append(row(key, f"vault fantasma keeper F={f:.0f}/semana",
                        0.10 * NAV0, 0, PRICE0, extra=annual))
    # Accumulation: annual loss rate r on active supply, 10 years,
    # supply and NAV flat: ghost share = 1 - (1-r)^10.
    for key, r in (("T59-L", 0.001), ("T59-M", 0.005),
                   ("T59-N", 0.01)):
        ghost = 1 - (1 - r) ** 10
        rows.append(row(key, f"perda {r:.1%}/ano por 10 anos",
                        ghost * NAV0, (1 - ghost) * NAV0, PRICE0))
    # Inactivity sweep, lambda=10%: to remaining holders the price
    # jumps 100 -> 100/(1-lambda); to insurance the price stays and
    # the fund gains the trapped value (extra = insurance gain).
    rows.append(row("T59-O", "sweep inatividade p/ restantes 10%",
                    0, NAV0, PRICE0 / 0.90, extra=0.10 * NAV0))
    rows.append(row("T59-P", "sweep inatividade p/ seguro 10%",
                    0, 0.90 * NAV0, PRICE0, extra=0.10 * NAV0))
    # False positive: dormant-but-alive holder swept loses it all.
    rows.append(row("T59-Q", "dormente vivo varrido perde tudo",
                    0, NAV0, PRICE0 / 0.90, extra=-0.10 * NAV0))
    # Liveness proof gas F=5 (T53 grade) as % of balance: extra =
    # cost pct x100 stored as USD on a 100-unit scale is confusing;
    # store the pct in extra_usd and label it in the case text.
    for key, bal in (("T59-R", 100.0), ("T59-S", 10_000.0)):
        rows.append(row(key, f"prova de vida F=5 saldo {bal:.0f} pct",
                        0, bal, PRICE0, extra=100.0 * 5.0 / bal))

    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    # Trapped = lambda * NAV; price never moves from loss alone
    assert by["T59-B"]["nav_preso_usd"] == 900.0
    assert by["T59-C"]["nav_preso_usd"] == 4_500.0
    assert by["T59-D"]["nav_preso_usd"] == 9_000.0
    assert by["T59-E"]["nav_preso_usd"] == 22_500.0
    assert by["T59-E"]["float_ativo_usd"] == 67_500.0
    assert abs(by["T59-E"]["extra_usd"] - 1.3333) < 0.001
    for k in ("T59-B", "T59-C", "T59-D", "T59-E"):
        assert by[k]["preco_down_usd"] == 100.0
    # Trapped follows NAV (reference example -50% / +50%)
    assert by["T59-F"]["nav_preso_usd"] == 13_500.0
    assert by["T59-G"]["nav_preso_usd"] == 4_500.0
    # Scarcity cap = mint price + 10 bps
    assert by["T59-H"]["preco_down_usd"] == 100.10
    # Active exit leaves exactly the trapped NAV, short 2x it
    assert by["T59-I"]["nav_preso_usd"] == 9_000.0
    assert by["T59-I"]["float_ativo_usd"] == 0.0
    assert by["T59-I"]["extra_usd"] == 18_000.0
    # Ghost keeper: 52*5=260/yr (2.8889% of 9,000), 52*50=2,600
    assert by["T59-J"]["extra_usd"] == 260.0
    assert by["T59-K"]["extra_usd"] == 2_600.0
    assert abs(9_000.0 / 2_600.0 - 3.4615) < 0.001  # years at F=50
    # Accumulation 1%/yr x 10y: 1-0.99^10 = 9.5618% of NAV
    assert abs(by["T59-N"]["preso_pct_nav0"] - 9.5618) < 0.001
    assert abs(by["T59-N"]["nav_preso_usd"] - 8_605.61) < 0.01
    assert by["T59-L"]["nav_preso_usd"] < by["T59-M"]["nav_preso_usd"]
    # Sweep to remaining: price 111.1111, gain = trapped 9,000
    assert abs(by["T59-O"]["preco_down_usd"] - 111.1111) < 0.001
    assert by["T59-O"]["extra_usd"] == 9_000.0
    assert by["T59-P"]["preco_down_usd"] == 100.0
    assert by["T59-P"]["extra_usd"] == 9_000.0
    assert by["T59-Q"]["extra_usd"] == -9_000.0
    # Liveness proof regressivity: 5% on US$100, 0.05% on US$10k
    assert by["T59-R"]["extra_usd"] == 5.0
    assert by["T59-S"]["extra_usd"] == 0.05

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t59_down_perdido.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print("self-checks OK ->", out)


if __name__ == "__main__":
    main()

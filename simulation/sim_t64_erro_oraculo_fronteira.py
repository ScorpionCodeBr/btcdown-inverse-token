#!/usr/bin/env python3
"""T64 -- Oracle error inside the 1% band, amplified near the frontier.

Question: the vault accepts a primary price up to 1% away from the
secondary (``MAX_DIVERGENCE_BPS = 100``, strict) and prices mint,
redeem and rebalance off the primary. NAV = NAV0 * (2 - P/P0), so a
1% price error is a NAV error of x/(2-x) percent, where x = P/P0:
1% at the anchor, 3% at x=1.5, 19% at x=1.9, and a false terminal
NAV=0 once x >= 2/1.01. How much does flow extract, what does a
rebalance at the wrong print crystallize, and how tight would the
band have to be to cap the NAV error?

Model: NAV0 = US$ 90,000 at P0 = US$ 90,000, supply 900 DOWN.
The secondary is taken as the true price; the primary sits exactly
on the accepted band edge (factor 1.01 either way). Redeem grades
f = 10% / 100% of supply, mint grade US$ 9,000 of true value,
redeem fee 10 bps. Hand arithmetic, stdlib only, no real history
(M9). Self-checks at the end. Writes
results_t64_erro_oraculo_fronteira.csv.
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
BAND = 1.01          # accepted divergence edge (100 bps, strict >)
FEE_BPS = 10


def nav_true(x):
    return NAV0 * max(0.0, 2.0 - x)


def nav_read(x, overstated):
    """NAV priced off the primary at the band edge."""
    x_read = x * BAND if overstated else x / BAND
    return NAV0 * max(0.0, 2.0 - x_read)


def amplification(x):
    """NAV relative error per 1% of price error: x/(2-x)."""
    return x / (2.0 - x)


def redeem_payout_true_value(x, f):
    """True USD value paid to redeeming fraction f of supply when
    the primary understates the price (NAV overstated): BTC out is
    f*NAV_read/P_read, worth f*NAV_read*P_true/P_read = f*NAV_read
    * BAND at the true price."""
    return f * nav_read(x, overstated=False) * BAND


def mint_profit(x, true_value):
    """Profit of depositing `true_value` USD of BTC when the primary
    overstates the price (NAV understated, deposit credited at the
    read price). Exact share accounting, gross of the mint fee."""
    p_true = P0 * x
    p_read = p_true * BAND
    credited = true_value / p_true * p_read     # USD credited
    supply = 900.0
    price_per_down = nav_read(x, overstated=True) / supply
    minted = credited / price_per_down
    post_true_nav = nav_true(x) + true_value
    return minted / (supply + minted) * post_true_nav - true_value


def row(key, caso, valor, extra=0.0):
    return {"key": key, "caso": caso,
            "valor_usd": round(valor, 6), "extra": round(extra, 6)}


def main():
    rows = []
    grades = (0.5, 1.0, 1.05, 1.15, 1.5, 1.75, 1.9, 1.99)
    # (a) Amplification and NAV error at the band edge, per x grade.
    for i, x in enumerate(grades):
        err_pct = amplification(x) * 1.0   # % of NAV per 1% price error
        rows.append(row(f"T64-A{i+1}",
                        f"x={x}: erro de NAV p/ erro de preco de 1% "
                        f"(extra=amplificacao x/(2-x))",
                        nav_true(x) * err_pct / 100.0, amplification(x)))
    # (b) Redeem extraction, f=10%, primary understated: extra over
    # fair is f*NAV0*0.02 = US$ 180 at every x (payout true value
    # f*NAV0*(2.02-x) vs fair f*NAV0*(2-x)); what grows is the share
    # of the remaining true NAV it represents.
    for i, x in enumerate((1.0, 1.5, 1.9, 1.99)):
        extra = redeem_payout_true_value(x, 0.10) - 0.10 * nav_true(x)
        rows.append(row(f"T64-B{i+1}",
                        f"resgate f=10% em x={x}: extracao US$ "
                        f"(extra=% do NAV verdadeiro)",
                        extra, 100.0 * extra / nav_true(x)))
    # (c) Full redemption at x=1.99 pays true value above the whole
    # true NAV; the shortfall comes out of backing/insurance.
    payout_full = redeem_payout_true_value(1.99, 1.0)
    rows.append(row("T64-C1",
                    "resgate f=100% em x=1,99: valor verdadeiro pago "
                    "(extra=NAV verdadeiro)",
                    payout_full, nav_true(1.99)))
    # (d) Redeem fee cover at x=1.5, f=10%: fee on the payout vs
    # the extraction.
    payout = redeem_payout_true_value(1.5, 0.10)
    fee = payout * FEE_BPS / 10_000.0
    rows.append(row("T64-D1",
                    "taxa de resgate 10 bps sobre o payout x=1,5 f=10% "
                    "(extra=extracao/taxa)",
                    fee, 180.0 / fee))
    # (e) Mint side (only reachable while the circuit breaker is
    # open, x <= 1.15 vs the breaker anchor): US$ 9,000 deposit,
    # primary overstated.
    for i, x in enumerate((1.0, 1.15)):
        rows.append(row(f"T64-E{i+1}",
                        f"mint US$ 9.000 em x={x}: lucro do depositante "
                        f"(extra=NAV lido)",
                        mint_profit(x, 9_000.0),
                        nav_read(x, overstated=True)))
    # (f) Rebalance crystallizes the read NAV: permanent error at
    # x=1.9 both ways, and the resized short (2x read NAV).
    for i, over in enumerate((True, False)):
        rows.append(row(f"T64-F{i+1}",
                        f"rebalance em x=1,9 preco "
                        f"{'superestimado' if over else 'subestimado'}: "
                        f"NAV cristalizado (extra=erro vs verdadeiro)",
                        nav_read(1.9, over),
                        nav_read(1.9, over) - nav_true(1.9)))
    # (g) False terminal: read NAV hits 0 at x_true = 2/1.01 while
    # the true NAV is still positive; a rebalance there stores
    # NAV=0 with supply > 0 (irreversible in the current contract).
    x_false = 2.0 / BAND
    rows.append(row("T64-G1",
                    "morte falsa: x verdadeiro minimo p/ NAV lido zero "
                    "(extra=NAV verdadeiro nesse x)",
                    x_false, nav_true(x_false)))
    # (h) Masked death: x_true=2 (true NAV 0), primary understated
    # reads NAV > 0; redeeming pays out of backing/insurance.
    rows.append(row("T64-H1",
                    "morte mascarada x=2: NAV lido (extra=payout "
                    "verdadeiro f=100%)",
                    nav_read(2.0, overstated=False),
                    redeem_payout_true_value(2.0, 1.0)))
    # (i) Band needed to cap the NAV error at 1%: (2-x)/x percent.
    for i, x in enumerate((1.5, 1.75, 1.9, 1.99)):
        rows.append(row(f"T64-I{i+1}",
                        f"banda p/ erro de NAV <=1% em x={x} (% de "
                        f"divergencia, extra=banda atual/necessaria)",
                        100.0 * (2.0 - x) / x / 100.0 * 1.0,
                        1.0 / ((2.0 - x) / x)))

    for r in rows:
        print(f"{r['key']:<8} {r['caso']:<58} {r['valor_usd']:>14,.4f}  extra={r['extra']:.4f}")

    # Self-checks (hand values).
    assert abs(amplification(1.0) - 1.0) < 1e-12
    assert abs(amplification(1.5) - 3.0) < 1e-12
    assert abs(amplification(1.9) - 19.0) < 1e-9
    assert abs(amplification(1.05) - 1.05 / 0.95) < 1e-12
    for x in (0.5, 1.0, 1.5, 1.9, 1.99):
        extra = redeem_payout_true_value(x, 0.10) - 0.10 * nav_true(x)
        assert abs(extra - 180.0) < 1e-6, (x, extra)
    assert abs(payout_full - 2_700.0) < 1e-6
    assert abs(nav_true(1.99) - 900.0) < 1e-9
    assert abs(nav_read(1.9, True) - 7_290.0) < 1e-6
    assert abs(nav_read(1.9, False) - 10_693.0693) < 1e-3
    assert abs(x_false - 1.980198) < 1e-6
    assert abs(nav_true(x_false) - 1_782.1782) < 1e-3
    assert abs(nav_read(2.0, False) - 1_782.1782) < 1e-3
    assert abs(redeem_payout_true_value(2.0, 1.0) - 1_800.0) < 1e-6
    assert mint_profit(1.0, 9_000.0) > 0
    assert mint_profit(1.15, 9_000.0) > mint_profit(1.0, 9_000.0)
    print("self-checks OK")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t64_erro_oraculo_fronteira.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["key", "caso", "valor_usd", "extra"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

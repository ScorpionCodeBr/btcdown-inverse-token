#!/usr/bin/env python3
"""T66 -- Rebalance flow feedback: the vault trades with the move.

Question: T43 priced market impact as a cost per trade. It did not
price the loop: the rebalance delta itself is pro-cyclical. When BTC
rises the vault must BUY to cover part of the short; when BTC falls
it must SELL more short. The delta trade, in USD at the new price,
is exactly

    |trade| = k * NAV0 * |r|

with k = 4 in the base design (BTC collateral + 2x short: short qty
goes 2*NAV0/P0 -> 2*NAV0*(2-x)/(x*P0), x = 1+r, so the USD delta is
4*NAV0*r) and k = 2 in the section-10 package (USDC collateral + 1x
short: USD delta 2*NAV0*r). If trading a fraction phi of ADV moves
the price by eta*phi (linear impact, eta grades illustrative, no
source in repo -- measuring is M4), the total move r satisfies

    r = r0 + eta * k * NAV * r / ADV
    r = r0 / (1 - g),   g = eta * k * NAV / ADV

so every exogenous move is amplified by A = 1/(1-g), the exogenous
rally that kills the vault (r = +100%) falls to r0 = 1 - g, and the
volatility drag scales with A**2. At g >= 1 the linear model has no
fixed point: that is model breakdown (cascade until NAV zero,
liquidation or flow stops), not an infinite price.

Grades: ADV = US$ 2bn/day (T43 grade), eta = 0.05/0.10/0.20 (trading
10% of ADV moves price 0.5%/1%/2%), NAV grades US$ 90k..900M.
Stress grade: ADV/4 and eta = 0.20 (thin, jumpy book). Slicing into
n tranches divides g by n ONLY if impact fully decays between
slices; permanent impact makes slicing useless -- both bounds are
stated, neither is measured. Hand arithmetic, stdlib only.
Self-checks at the end. Writes results_t66_realimentacao_fluxo.csv.
"""

import csv
import os

NAV0 = 90_000.0
ADV = 2_000_000_000.0     # T43 grade, illustrative
K_BASE = 4.0              # BTC collateral + 2x short
K_PKG = 2.0               # section-10 package: USDC + 1x short


def trade_usd(nav, r, k):
    """USD delta trade at rebalance after total move r (signed:
    positive = sell more short after a fall, negative = buy cover
    after a rally; magnitude k*NAV*|r|)."""
    return -k * nav * r


def g_factor(nav, eta, k, adv=ADV):
    return eta * k * nav / adv


def amplification(nav, eta, k, adv=ADV):
    g = g_factor(nav, eta, k, adv)
    if g >= 1.0:
        return float("inf")
    return 1.0 / (1.0 - g)


def critical_nav(eta, k, adv=ADV):
    """NAV where g = 1 (linear model loses its fixed point)."""
    return adv / (eta * k)


def nav_cap_for_amplification(a_max, eta, k, adv=ADV):
    """Largest NAV keeping amplification <= a_max."""
    return (1.0 - 1.0 / a_max) * adv / (eta * k)


def kill_rally_r0(nav, eta, k, adv=ADV):
    """Exogenous rally r0 that feedback pushes to r = +100%."""
    return 1.0 - g_factor(nav, eta, k, adv)


def row(key, caso, valor, extra=0.0):
    return {"key": key, "caso": caso,
            "valor_usd": round(valor, 6), "extra": round(extra, 6)}


def main():
    rows = []
    # (a) Delta trade size at NAV0 = US$ 90k, base vs package.
    for i, r in enumerate((0.50, -0.50, 0.10, -0.10)):
        rows.append(row(f"T66-A{i+1}",
                        f"r={r:+.0%}: trade delta base US$ (sinal: "
                        f"-=compra p/ cobrir; extra=pacote §10)",
                        trade_usd(NAV0, r, K_BASE),
                        trade_usd(NAV0, r, K_PKG)))
    # (b) Amplification by NAV grade, eta=0.10, base (extra=package).
    for i, nav in enumerate((90_000.0, 9e6, 90e6, 900e6)):
        rows.append(row(f"T66-B{i+1}",
                        f"NAV US$ {nav:,.0f}: amplificacao A base "
                        f"(eta=0,10; extra=pacote §10)",
                        amplification(nav, 0.10, K_BASE),
                        amplification(nav, 0.10, K_PKG)))
    # (c) eta sensitivity at NAV = US$ 900M, base (extra=g).
    for i, eta in enumerate((0.05, 0.10, 0.20)):
        rows.append(row(f"T66-C{i+1}",
                        f"NAV 900M eta={eta}: amplificacao A base "
                        f"(extra=g)",
                        amplification(900e6, eta, K_BASE),
                        g_factor(900e6, eta, K_BASE)))
    # (d) Critical NAV and caps, eta=0.10 (extra=package).
    rows.append(row("T66-D1",
                    "NAV critico g=1 eta=0,10 base US$ "
                    "(extra=pacote §10)",
                    critical_nav(0.10, K_BASE),
                    critical_nav(0.10, K_PKG)))
    for i, a_max in enumerate((1.01, 1.05)):
        rows.append(row(f"T66-D{i+2}",
                        f"teto de NAV p/ A<={a_max} eta=0,10 base US$ "
                        f"(extra=pacote §10)",
                        nav_cap_for_amplification(a_max, 0.10, K_BASE),
                        nav_cap_for_amplification(a_max, 0.10, K_PKG)))
    # (e) Exogenous rally that kills (r0), eta=0.10, base
    # (extra=package).
    for i, nav in enumerate((90e6, 900e6)):
        rows.append(row(f"T66-E{i+1}",
                        f"NAV US$ {nav:,.0f}: rally exogeno que mata "
                        f"r0 base (extra=pacote §10)",
                        kill_rally_r0(nav, 0.10, K_BASE),
                        kill_rally_r0(nav, 0.10, K_PKG)))
    # (f) Volatility-drag multiplier A**2 at NAV grades, eta=0.10
    # base (extra=A).
    for i, nav in enumerate((90e6, 900e6)):
        a = amplification(nav, 0.10, K_BASE)
        rows.append(row(f"T66-F{i+1}",
                        f"NAV US$ {nav:,.0f}: multiplicador do arrasto "
                        f"A^2 base (extra=A)",
                        a * a, a))
    # (g) Slicing at NAV=900M, eta=0.10 base, full decay between
    # slices (extra=A sem fatiar). Permanent impact: no gain.
    for i, n in enumerate((2, 5, 10)):
        g = g_factor(900e6, 0.10, K_BASE) / n
        rows.append(row(f"T66-G{i+1}",
                        f"NAV 900M fatiar em {n}: A c/ decaimento total "
                        f"(extra=A sem fatiar)",
                        1.0 / (1.0 - g),
                        amplification(900e6, 0.10, K_BASE)))
    # (h) Stress book: ADV/4, eta=0.20, base (extra=g; A=inf means
    # no fixed point in the linear model).
    for i, nav in enumerate((90e6, 900e6)):
        a = amplification(nav, 0.20, K_BASE, adv=ADV / 4.0)
        rows.append(row(f"T66-H{i+1}",
                        f"stress ADV/4 eta=0,20 NAV US$ {nav:,.0f}: "
                        f"A base (extra=g; 999=sem ponto fixo)",
                        a if a != float("inf") else 999.0,
                        g_factor(nav, 0.20, K_BASE, adv=ADV / 4.0)))

    for r in rows:
        print(f"{r['key']:<8} {r['caso']:<58} {r['valor_usd']:>14,.4f}  extra={r['extra']:.4f}")

    # Self-checks (hand values).
    # Delta identity: r=+50% base buys 2*NAV0 of cover; package 1*NAV0.
    assert abs(trade_usd(NAV0, 0.50, K_BASE) + 180_000.0) < 1e-9
    assert abs(trade_usd(NAV0, -0.50, K_BASE) - 180_000.0) < 1e-9
    assert abs(trade_usd(NAV0, 0.50, K_PKG) + 90_000.0) < 1e-9
    # Qty cross-check base: q0=2 BTC at 90k; r=+50% q1=2*45k/135k.
    q0, q1 = 2.0, 2.0 * 45_000.0 / 135_000.0
    assert abs((q1 - q0) * 135_000.0 - trade_usd(NAV0, 0.50, K_BASE)) < 1e-6
    # Amplification hand values.
    assert abs(amplification(90e6, 0.10, K_BASE) - 1.0 / 0.982) < 1e-12
    assert abs(amplification(900e6, 0.10, K_BASE) - 1.0 / 0.82) < 1e-12
    assert abs(amplification(900e6, 0.20, K_BASE) - 1.5625) < 1e-12
    assert abs(critical_nav(0.10, K_BASE) - 5e9) < 1e-3
    assert abs(nav_cap_for_amplification(1.05, 0.10, K_BASE)
               - 238_095_238.095238) < 1e-3
    assert abs(kill_rally_r0(900e6, 0.10, K_BASE) - 0.82) < 1e-12
    # Package halves g at every NAV.
    assert abs(g_factor(900e6, 0.10, K_PKG)
               - g_factor(900e6, 0.10, K_BASE) / 2.0) < 1e-15
    # Stress 900M has no fixed point; 90M amplifies ~1.168x.
    assert amplification(900e6, 0.20, K_BASE, adv=ADV / 4.0) == float("inf")
    assert abs(amplification(90e6, 0.20, K_BASE, adv=ADV / 4.0)
               - 1.0 / 0.856) < 1e-12
    print("self-checks OK")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t66_realimentacao_fluxo.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["key", "caso", "valor_usd", "extra"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

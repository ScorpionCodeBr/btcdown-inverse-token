#!/usr/bin/env python3
"""T62 -- Secondary liquidity: who pays for the AMM exit, and how much?

Question: mint/redeem at NAV (0.05-0.1% fee) is the primary exit, but
holders will also expect a secondary market (T40 prices the discount,
not the liquidity provider). A constant-product DOWN/USDC pool makes
the LP systematically sell DOWN as it appreciates (BTC falls) and buy
it as it depreciates (BTC rises) -- the LP is short the inverse move.
This prices (a) impermanent loss vs holding for the canonical moves,
(b) the trade size at which AMM slippage equals the redemption fee
(i.e. when the secondary market stops beating redemption), (c) the
pool depth needed for a large exit under that fee, and (d) the fee
volume an LP needs to break even on IL.

Model: pool of 450 DOWN at US$ 100 + US$ 45,000 USDC (US$ 90,000
total, same scale as the NAV example). Constant product, arbitrage
keeps pool price at NAV. IL(r) = 2*sqrt(r)/(1+r) - 1 for price ratio
r. Sell of dx DOWN: average-price discount = dx/(x+dx). Fee tiers
0.05/0.30/1.00% are illustrative grades, no venue quoted. Hand paths,
no real history (M9). Stdlib only. Self-checks at the end.
Writes results_t62_liquidez_amm.csv.
"""

import csv
import math
import os

X0 = 450.0          # DOWN in pool
Y0 = 45_000.0       # USDC in pool
P0 = Y0 / X0        # 100


def pool_value(price):
    k = X0 * Y0
    x = math.sqrt(k / price)
    y = math.sqrt(k * price)
    return 2.0 * y, x, y  # value = x*price + y = 2y


def hold_value(price):
    return X0 * price + Y0


def il(price):
    r = price / P0
    return 2.0 * math.sqrt(r) / (1.0 + r) - 1.0


def sell_discount(dx, x=X0):
    return dx / (x + dx)


def row(key, caso, valor, extra=0.0):
    return {"key": key, "caso": caso,
            "valor_usd": round(valor, 4), "extra": round(extra, 4)}


def main():
    rows = []
    # (a) IL for canonical DOWN prices (BTC -50% -> 150, +50% -> 50,
    # decayed sideways 91.23 from scenario 3, deep decay 10).
    for i, p in enumerate((150.0, 50.0, 91.23, 10.0, 200.0)):
        v, x, y = pool_value(p)
        rows.append(row(f"T62-A{i+1}",
                        f"LP vs hold, DOWN a US$ {p:.2f} (IL {il(p)*100:.2f}%)",
                        v - hold_value(p), il(p) * 100))
    # (b) Sell sizes vs redemption fee 0.10%: discount in %.
    for i, usd in enumerate((45.0, 450.0, 900.0, 9_000.0)):
        dx = usd / P0
        rows.append(row(f"T62-B{i+1}",
                        f"venda de US$ {usd:,.0f} no pool (desconto %)",
                        usd * sell_discount(dx), sell_discount(dx) * 100))
    # (c) Pool depth (DOWN side, US$) so a US$ 9,000 exit discounts
    # at most 0.10%: dx/(x+dx) <= 0.001 -> x >= 999*dx.
    dx = 9_000.0 / P0
    x_needed = 999.0 * dx
    rows.append(row("T62-C1",
                    "pool (lado DOWN, US$) p/ saida de US$ 9.000 a <=0,10%",
                    x_needed * P0, x_needed * P0 / 90_000.0))
    # (d) Fee volume to offset IL at DOWN=50 (loss L) per fee tier:
    # volume = L / fee. As multiple of pool value (90k).
    loss = hold_value(50.0) - pool_value(50.0)[0]
    for i, fee in enumerate((0.0005, 0.003, 0.01)):
        vol = loss / fee
        rows.append(row(f"T62-D{i+1}",
                        f"volume p/ cobrir IL (DOWN 50) a taxa {fee*100:.2f}%",
                        vol, vol / 90_000.0))
    # (e) Protocol-owned liquidity: insurance fund 5% of NAV = 4,500
    # seeding half a pool; its IL share at DOWN=50, and what fraction
    # of the fund that is.
    share = 4_500.0 / 90_000.0
    rows.append(row("T62-E1",
                    "IL da fatia do seguro (5% NAV) no pool, DOWN a 50",
                    share * (pool_value(50.0)[0] - hold_value(50.0)),
                    share * loss / 4_500.0 * 100))

    for r in rows:
        print(f"{r['key']:<8} {r['caso']:<58} {r['valor_usd']:>14,.2f}  extra={r['extra']:.4f}")

    # Self-checks (hand values).
    assert abs(P0 - 100.0) < 1e-9
    assert abs(il(150.0) * 100 + 2.0204) < 1e-3, il(150.0)
    assert abs(il(50.0) * 100 + 5.7191) < 1e-3, il(50.0)
    assert abs(pool_value(150.0)[0] - 110_227.04) < 0.5
    assert abs(hold_value(150.0) - 112_500.0) < 1e-9
    assert abs(pool_value(50.0)[0] - 63_639.61) < 0.5
    assert abs(sell_discount(0.45) - 0.000999) < 1e-6  # US$45 ~ 0.10%
    assert abs(sell_discount(90.0) * 100 - 16.6667) < 1e-3
    assert abs(x_needed * P0 - 8_991_000.0) < 1.0
    assert abs(loss - 3_860.39) < 0.5
    print("self-checks OK")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t62_liquidez_amm.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["key", "caso", "valor_usd", "extra"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

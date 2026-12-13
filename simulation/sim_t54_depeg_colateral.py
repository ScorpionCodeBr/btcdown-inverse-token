#!/usr/bin/env python3
"""T54 — Collateral depeg x BTC move: amplification and run sign flip.

Question: RISKS.md section 6 says wBTC can depeg from BTC, and T45
priced a 10% wBTC discount with BTC FLAT (NAV 90k -> 81k). Nobody
priced the interaction: the short is on real BTC, the collateral is
the wrapped asset, and the published NAV uses the BTC/USD oracle,
which cannot see the wBTC/BTC ratio at all (both BTC feeds agree,
divergence = 0, the >1% pause never trips).

Balance sheet at the anchor (contract design, short 2x):
  collateral 1 wBTC, short 2 BTC, P0 = 90,000, published NAV 90,000.
  NAV_pub(P)    = 180,000 - P
  equity_true   = (1-d)*P + 2*(P0-P) = NAV_pub - d*P
The shortfall is d*P: it SHRINKS in a crash and GROWS in a rally,
while NAV_pub does the opposite, so the impairment fraction
d*P/NAV_pub is amplified exactly when the vault is weakest.
Equity hits zero at P = 2*P0/(1+d), before the published +100%.

Redemption is paid in wBTC units at the published rate, so the
redeemer takes an effective haircut of d -- but the impairment is
d*P/NAV_pub. Redeeming fraction f extracts
  f * ((1-d)*NAV_pub - equity_true) = f*d*(P - NAV_pub),
which is positive (run pays) iff P > NAV_pub, i.e. iff BTC rose
since the anchor, zero flat, and negative in a crash (the redeemer
subsidises those who stay). The run incentive flips sign with the
BTC direction -- unlike T42/T49, where it does not.

Mint side: depositing wBTC bought at (1-d) credits the full
published value; selling the minted DOWN at the published price
extracts d per nominal dollar (minus the 0.10% mint fee). Holding
to a repeg captures the same d from the wBTC seller, not from the
other holders. Redeeming immediately extracts nothing (wBTC back).

Package comparison (section 10, USDC collateral, short 1x): the
depeg loss is d*90,000 fixed in dollars, independent of P. Same d,
opposite profile: wBTC collateral loses less in a crash, more in a
rally; crossover at P = P0.

d grades 1/5/10/25% are illustrative stress grades with NO source
in the repo (scenario 25's -13% is USDC, not wBTC; measuring the
wBTC/BTC basis history is M4/M9). Funding/settle/venue margin are
out (T51); this is balance-sheet arithmetic. Stdlib only.
Self-checks at the end. Writes results_t54_depeg_colateral.csv.
"""

import csv
import os

P0 = 90_000.0
NAV0 = 90_000.0
FEE = 0.001          # mint fee 0.10% (contract default)
FLOW = 0.10          # flow fraction of supply / of NAV


def nav_pub(p):
    return 180_000.0 - p


def equity_wbtc(p, d):
    return nav_pub(p) - d * p


def equity_usdc(p, d):
    return nav_pub(p) - d * NAV0


def boundary_wbtc(d):
    # equity = 0 -> P = 2*P0/(1+d); return % rise from P0
    return 100.0 * (2.0 / (1.0 + d) - 1.0)


def boundary_usdc(d):
    # NAV_pub = d*NAV0 -> P = 180,000 - d*90,000
    return 100.0 * ((180_000.0 - d * NAV0) / P0 - 1.0)


def row(key, caso, d, r, equity_fn, boundary_fn, extracao=0.0):
    p = P0 * (1.0 + r)
    pub = nav_pub(p)
    eq = equity_fn(p, d)
    short = pub - eq
    return {
        "key": key,
        "caso": caso,
        "depeg_pct": round(100.0 * d, 2),
        "btc_move_pct": round(100.0 * r, 2),
        "btc_usd": round(p, 2),
        "nav_publicado_usd": round(pub, 2),
        "equity_real_usd": round(eq, 2),
        "shortfall_usd": round(short, 2),
        "shortfall_pct_nav_pub": round(100.0 * short / pub, 4) if pub else "",
        "fronteira_morte_pct": round(boundary_fn(d), 4),
        "extracao_fluxo_usd": round(extracao, 2),
    }


def redeem_extraction(d, r, f=FLOW):
    """Early redeemer of fraction f, paid in wBTC units at pub rate,
    minus their pro-rata share of true equity."""
    p = P0 * (1.0 + r)
    return f * ((1.0 - d) * nav_pub(p) - equity_wbtc(p, d))


def mint_extraction(d, nominal=FLOW * NAV0):
    """Buy wBTC at (1-d), mint (fee 0.10%), sell DOWN at published."""
    return nominal * (1.0 - FEE) - nominal * (1.0 - d)


def main():
    W, U = equity_wbtc, equity_usdc
    rows = [
        row("T54-A", "sem depeg BTC parado", 0.0, 0.0, W, boundary_wbtc),
        row("T54-B", "wBTC d=10% BTC parado", 0.10, 0.0, W, boundary_wbtc),
        row("T54-C", "wBTC d=10% BTC -50%", 0.10, -0.50, W, boundary_wbtc),
        row("T54-D", "wBTC d=10% BTC +50%", 0.10, 0.50, W, boundary_wbtc),
        row("T54-E", "wBTC d=10% BTC +90%", 0.10, 0.90, W, boundary_wbtc),
        row("T54-F", "wBTC d=1% BTC parado", 0.01, 0.0, W, boundary_wbtc),
        row("T54-G", "wBTC d=5% BTC parado", 0.05, 0.0, W, boundary_wbtc),
        row("T54-H", "wBTC d=25% BTC parado", 0.25, 0.0, W, boundary_wbtc),
        row("T54-I", "resgate 10% d=10% BTC +50%", 0.10, 0.50, W,
            boundary_wbtc, redeem_extraction(0.10, 0.50)),
        row("T54-J", "resgate 10% d=10% BTC -50%", 0.10, -0.50, W,
            boundary_wbtc, redeem_extraction(0.10, -0.50)),
        row("T54-K", "resgate 10% d=10% BTC parado", 0.10, 0.0, W,
            boundary_wbtc, redeem_extraction(0.10, 0.0)),
        row("T54-L", "mint 10% d=10% vende a pub", 0.10, 0.0, W,
            boundary_wbtc, mint_extraction(0.10)),
        row("T54-M", "USDC pacote d=10% BTC +50%", 0.10, 0.50, U,
            boundary_usdc),
        row("T54-N", "USDC pacote d=10% BTC -50%", 0.10, -0.50, U,
            boundary_usdc),
        row("T54-O", "mint 10% d=1% vende a pub", 0.01, 0.0, W,
            boundary_wbtc, mint_extraction(0.01)),
    ]
    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    # Reference example untouched at d=0
    assert nav_pub(45_000.0) == 135_000.0 and nav_pub(135_000.0) == 45_000.0
    assert by["T54-A"]["equity_real_usd"] == 90_000.0
    # Flat d=10% reproduces T45's flat number: 81,000, shortfall 10%
    assert by["T54-B"]["equity_real_usd"] == 81_000.0
    assert by["T54-B"]["shortfall_pct_nav_pub"] == 10.0
    # Interaction: shortfall = d*P, impairment amplified in a rally
    assert by["T54-C"]["equity_real_usd"] == 130_500.0   # 135k - 4.5k
    assert abs(by["T54-C"]["shortfall_pct_nav_pub"] - 3.3333) < 1e-3
    assert by["T54-D"]["equity_real_usd"] == 31_500.0    # 45k - 13.5k
    assert by["T54-D"]["shortfall_pct_nav_pub"] == 30.0
    # +90%: published still positive, true equity already negative
    assert by["T54-E"]["nav_publicado_usd"] == 9_000.0
    assert by["T54-E"]["equity_real_usd"] == -8_100.0
    # Death boundary 2/(1+d)-1: d=1% -> +98.02%, 10% -> +81.82%, 25% -> +60%
    assert abs(by["T54-F"]["fronteira_morte_pct"] - 98.0198) < 1e-3
    assert abs(by["T54-B"]["fronteira_morte_pct"] - 81.8182) < 1e-3
    assert by["T54-H"]["fronteira_morte_pct"] == 60.0
    # Run sign flip: extraction = f*d*(P - NAV_pub)
    assert by["T54-I"]["extracao_fluxo_usd"] == 900.0
    assert by["T54-J"]["extracao_fluxo_usd"] == -900.0
    assert by["T54-K"]["extracao_fluxo_usd"] == 0.0
    # Mint extraction at d=10%, 10% of NAV nominal, net of 0.10% fee
    assert by["T54-L"]["extracao_fluxo_usd"] == 891.0
    # A 1% mint-pause threshold caps the same flow at US$ 81 net
    assert by["T54-O"]["extracao_fluxo_usd"] == 81.0
    # Package USDC: fixed-dollar loss, crossover at P0
    assert by["T54-M"]["equity_real_usd"] == 36_000.0    # 45k - 9k
    assert by["T54-M"]["shortfall_pct_nav_pub"] == 20.0
    assert by["T54-N"]["equity_real_usd"] == 126_000.0   # 135k - 9k
    assert by["T54-M"]["fronteira_morte_pct"] == 90.0
    # wBTC loses more than USDC in a rally, less in a crash (same d)
    assert by["T54-D"]["shortfall_usd"] > by["T54-M"]["shortfall_usd"]
    assert by["T54-C"]["shortfall_usd"] < by["T54-N"]["shortfall_usd"]

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t54_depeg_colateral.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("T54 collateral depeg x BTC move (shortfall = d*P)")
    for r in rows:
        print(f"{r['key']} {r['caso']:<34} pub US$ "
              f"{r['nav_publicado_usd']:>10,.2f}  real US$ "
              f"{r['equity_real_usd']:>10,.2f}  shortfall "
              f"{r['shortfall_pct_nav_pub']:>7}%  fronteira "
              f"+{r['fronteira_morte_pct']:.2f}%  fluxo US$ "
              f"{r['extracao_fluxo_usd']:>8,.2f}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()

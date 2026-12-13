#!/usr/bin/env python3
"""T56 — Ancillary rights on the backing: fork / airdrop / points.

Question: every thesis prices losses on the backing (depeg T54,
issuer freeze T55, impairment T42) and T22 prices deliberate
collateral yield. Nobody prices an accidental GAIN attached to the
backing: a fork of the underlying BTC, an airdrop or points to the
vault address, a distribution on the venue margin account. The
design has no rule for who owns it -- holders pro-rata in NAV, the
insurance fund, whoever redeems/mints around the snapshot, or the
custodian/venue keeping it. An uncounted windfall is a positive
impairment: the published price is wrong in the other direction,
and flows around the counting date transfer it between cohorts
(the mirror image of T42's run).

Model (BTC flat, anchor balance; grades illustrative, no source):
  published NAV = 90,000, supply 900 DOWN at US$ 100.
  W = windfall value (1/10/25% of NAV grades; no fork/airdrop
  value, pass-through policy or venue term is in the repo -- M4).
  Fair price if counted pro-rata: 100 * (1 + W/NAV).

Cases: counted pro-rata; uncounted with redeem 10/50/90% at the
published 100 (redeemer leaves the windfall to stayers: stayer
price ((1-f)*NAV + W) / ((1-f)*supply)); mint 10/50% at 100
before a FIXED W is counted (minter dilutes incumbents' windfall);
mint before the snapshot when W is PROPORTIONAL to the enlarged
balance (no dilution -- the distinction decides whether mint
timing games exist); counted at face but illiquid (50% haircut:
published 110, true 105, redeem at 110 extracts); custodian/
venue keeps W (holders get 0); W allocated to insurance (price
stays 100, buffer W/NAV covers shortfall beyond the +100%
frontier up to +(100 + 100*W/NAV)%); pro-rata in-kind claim
(ex-windfall 100 + 10 claim, no race); W arriving after NAV zero
(revives price to W/supply if holders own it).

Transfer column = flow actor's gain vs fair pro-rata (negative =
actor subsidises the other side). Whether any candidate
collateral/venue actually passes fork/airdrop rights through,
and under what terms, is M4 verification, not asserted here.
Tax, claim cost/deadline mechanics and secondary premium (T40)
are out. Stdlib only. Self-checks at the end. Writes
results_t56_direitos_acessorios.csv.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0
PRICE0 = NAV0 / SUPPLY


def fair_price(w):
    return (NAV0 + w) / SUPPLY


def redeem_uncounted(f, w):
    """Redeem fraction f of supply at published 100, W stays.
    Returns (stayer price, redeemer gain vs fair)."""
    stayer = ((1.0 - f) * NAV0 + w) / ((1.0 - f) * SUPPLY)
    gain = f * SUPPLY * (PRICE0 - fair_price(w))
    return stayer, gain


def mint_fixed(m, w):
    """Mint m USD at 100 before fixed W is counted.
    Returns (price after counting, minter gain vs cash in)."""
    new_down = m / PRICE0
    price = (NAV0 + m + w) / (SUPPLY + new_down)
    return price, new_down * price - m


def row(key, caso, w, pub, fica, transferencia, equity=None):
    return {
        "key": key,
        "caso": caso,
        "windfall_usd": round(w, 2),
        "preco_publicado_usd": round(pub, 4),
        "preco_real_quem_fica_usd": round(fica, 4),
        "transferencia_fluxo_usd": round(transferencia, 2),
        "equity_real_usd": round(
            equity if equity is not None else NAV0 + w, 2),
    }


def main():
    w10 = 0.10 * NAV0
    rows = [row("T56-A", "sem windfall", 0.0, 100.0, 100.0, 0.0)]
    # Counted pro-rata: price 110, no transfer
    rows.append(row("T56-B", "W=10% contado pro-rata", w10,
                    fair_price(w10), fair_price(w10), 0.0))
    # Uncounted, redeem at published 100
    for key, f in [("T56-C", 0.10), ("T56-D", 0.50), ("T56-E", 0.90)]:
        stayer, gain = redeem_uncounted(f, w10)
        rows.append(row(key, f"W=10% nao contado resgate {int(f*100)}%",
                        w10, 100.0, stayer, gain))
    # Mint before fixed W is counted
    for key, m in [("T56-F", 0.10 * NAV0), ("T56-G", 0.50 * NAV0)]:
        price, gain = mint_fixed(m, w10)
        rows.append(row(key, f"mint {int(m/NAV0*100)}% antes W fixo 10%",
                        w10, 100.0, price, gain,
                        equity=NAV0 + m + w10))
    # Mint before snapshot, W proportional to enlarged balance:
    # W grows with the mint, incumbents keep 110, transfer zero
    m = 0.10 * NAV0
    w_prop = 0.10 * (NAV0 + m)
    price_prop = (NAV0 + m + w_prop) / (SUPPLY + m / PRICE0)
    rows.append(row("T56-H", "mint 10% antes snapshot W proporcional",
                    w_prop, 100.0, price_prop, 0.0,
                    equity=NAV0 + m + w_prop))
    # Counted at face, 50% illiquidity haircut: published 110,
    # true 105; redeem 10% at 110 paid from liquid NAV
    true_w = 0.50 * w10
    paid = 0.10 * SUPPLY * fair_price(w10)
    stayer_true = (NAV0 - paid + true_w) / (0.90 * SUPPLY)
    gain = 0.10 * SUPPLY * (fair_price(w10) - fair_price(true_w))
    rows.append(row("T56-I", "W=10% face haircut 50% resgate 10%",
                    w10, fair_price(w10), stayer_true, gain,
                    equity=NAV0 + true_w))
    # Custodian/venue keeps W
    rows.append(row("T56-J", "venue/custodiante fica com W=10%", w10,
                    100.0, 100.0, -w10, equity=NAV0))
    # W to insurance: price 100, buffer 10% of NAV; frontier with
    # insurance covering shortfall: +(100+10)% = +110%
    rows.append(row("T56-K", "W=10% p/ seguro (fronteira +110%)", w10,
                    100.0, 100.0, 0.0))
    # Pro-rata in-kind claim: 100 ex + 10 claim = 110, no race
    rows.append(row("T56-L", "claim in-kind pro-rata W=10%", w10,
                    100.0, fair_price(w10), 0.0))
    # W=25% uncounted, redeem 50%
    w25 = 0.25 * NAV0
    stayer, gain = redeem_uncounted(0.50, w25)
    rows.append(row("T56-M", "W=25% nao contado resgate 50%", w25,
                    100.0, stayer, gain))
    # W=1% fixed, mint 10% before counting
    w1 = 0.01 * NAV0
    price, gain = mint_fixed(0.10 * NAV0, w1)
    rows.append(row("T56-N", "mint 10% antes W fixo 1%", w1,
                    100.0, price, gain, equity=NAV0 + 0.10 * NAV0 + w1))
    # W arrives after NAV zero (terminal): holders revive to 10
    rows.append(row("T56-O", "W=10% apos NAV zero (holders)", w10,
                    0.0, w10 / SUPPLY, 0.0, equity=w10))

    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    assert by["T56-A"]["preco_real_quem_fica_usd"] == 100.0
    # Counted: 99,000 / 900 = 110
    assert by["T56-B"]["preco_publicado_usd"] == 110.0
    assert by["T56-B"]["equity_real_usd"] == 99_000.0
    # Uncounted redeem: stayer 111.1111 / 120 / 200, redeemer
    # forgoes 900 / 4,500 / 8,100 vs fair 110
    assert by["T56-C"]["preco_real_quem_fica_usd"] == 111.1111
    assert by["T56-C"]["transferencia_fluxo_usd"] == -900.0
    assert by["T56-D"]["preco_real_quem_fica_usd"] == 120.0
    assert by["T56-D"]["transferencia_fluxo_usd"] == -4_500.0
    assert by["T56-E"]["preco_real_quem_fica_usd"] == 200.0
    assert by["T56-E"]["transferencia_fluxo_usd"] == -8_100.0
    # Mint before fixed W: 108,000/990 = 109.0909, gain 818.18;
    # mint 50%: 144,000/1,350 = 106.6667, gain 3,000
    assert by["T56-F"]["preco_real_quem_fica_usd"] == 109.0909
    assert abs(by["T56-F"]["transferencia_fluxo_usd"] - 818.18) < 0.01
    assert by["T56-G"]["preco_real_quem_fica_usd"] == 106.6667
    assert by["T56-G"]["transferencia_fluxo_usd"] == 3_000.0
    # Proportional W: no dilution, price stays 110, W = 9,900
    assert by["T56-H"]["windfall_usd"] == 9_900.0
    assert by["T56-H"]["preco_real_quem_fica_usd"] == 110.0
    assert by["T56-H"]["transferencia_fluxo_usd"] == 0.0
    # Haircut: published 110, true stayer (90,000-9,900+4,500)/810
    # = 104.4444, redeemer extracts 450 vs true fair 105
    assert by["T56-I"]["preco_publicado_usd"] == 110.0
    assert by["T56-I"]["preco_real_quem_fica_usd"] == 104.4444
    assert by["T56-I"]["transferencia_fluxo_usd"] == 450.0
    # Venue keeps: holders lose the whole 9,000 vs counted
    assert by["T56-J"]["transferencia_fluxo_usd"] == -9_000.0
    assert by["T56-J"]["equity_real_usd"] == 90_000.0
    # Insurance / in-kind: no flow transfer
    assert by["T56-K"]["transferencia_fluxo_usd"] == 0.0
    assert by["T56-K"]["preco_real_quem_fica_usd"] == 100.0
    assert by["T56-L"]["preco_real_quem_fica_usd"] == 110.0
    # W=25% redeem 50%: fair 125, stayer 150, forgoes 11,250
    assert by["T56-M"]["preco_real_quem_fica_usd"] == 150.0
    assert by["T56-M"]["transferencia_fluxo_usd"] == -11_250.0
    # W=1% mint 10%: 99,900/990 = 100.9091, gain 81.82
    assert by["T56-N"]["preco_real_quem_fica_usd"] == 100.9091
    assert abs(by["T56-N"]["transferencia_fluxo_usd"] - 81.82) < 0.01
    # After NAV zero: 9,000/900 = 10 revival if holders own it
    assert by["T56-O"]["preco_publicado_usd"] == 0.0
    assert by["T56-O"]["preco_real_quem_fica_usd"] == 10.0
    # Insurance frontier arithmetic: shortfall at rally r>100%
    # is NAV*(r-1); W=10% NAV covers r up to 110%
    assert abs(NAV0 * 0.10 - w10) < 1e-9

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t56_direitos_acessorios.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("T56 ancillary rights on the backing (fork/airdrop/points)")
    for r in rows:
        print(f"{r['key']} {r['caso']:<42} W US$ "
              f"{r['windfall_usd']:>9,.2f}  pub US$ "
              f"{r['preco_publicado_usd']:>7,.2f}  fica US$ "
              f"{r['preco_real_quem_fica_usd']:>7,.2f}  transf US$ "
              f"{r['transferencia_fluxo_usd']:>9,.2f}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()

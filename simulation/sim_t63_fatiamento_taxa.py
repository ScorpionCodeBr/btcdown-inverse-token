#!/usr/bin/env python3
"""T63 -- Fee splitting: the redeem fee floors to zero in satoshis.

Question: the mint fee is charged in DOWN (18 decimals) but the
redeem fee is charged in wBTC (8 decimals), both with floor
division ``fee = gross * bps // 10_000``. At 10 bps (0.10%) any
redemption with gross < 1,000 sats pays fee 0. Splitting a large
redemption into 999-sat chunks makes it fee-free. How much does
that save, when does it pay after gas, and what does the ceil fix
cost the smallest holder?

Model: BTC US$ 90,000 (1 sat = US$ 0.0009), fee grades 10 bps and
5 bps (the whitepaper 0.05-0.10% range), gas-per-extra-call grades
are illustrative (no venue quoted). Hand arithmetic, stdlib only.
Self-checks at the end. Writes results_t63_fatiamento_taxa.csv.
"""

import csv
import math
import os

BTC = 90_000.0
SAT_USD = BTC / 1e8          # 0.0009
BPS_DENOM = 10_000


def fee_floor(gross_sats, bps):
    return gross_sats * bps // BPS_DENOM


def fee_ceil(gross_sats, bps):
    return -(-gross_sats * bps // BPS_DENOM)


def max_fee_free_chunk(bps):
    # largest gross with gross*bps < 10_000
    return (BPS_DENOM - 1) // bps


def row(key, caso, valor, extra=0.0):
    return {"key": key, "caso": caso,
            "valor_usd": round(valor, 6), "extra": round(extra, 6)}


def main():
    rows = []
    # (a) Fee-free chunk at 10 bps and 5 bps, and its USD value.
    for i, bps in enumerate((10, 5)):
        chunk = max_fee_free_chunk(bps)
        rows.append(row(f"T63-A{i+1}",
                        f"maior fatia sem taxa a {bps} bps (sats / US$)",
                        chunk * SAT_USD, chunk))
    # (b) Redeeming 1 BTC gross: single fee vs split into 999-sat
    # chunks (fee-free) and 1,999-sat chunks (1 sat fee each).
    gross = 100_000_000
    single_fee = fee_floor(gross, 10)
    rows.append(row("T63-B1", "taxa resgate unico de 1 BTC a 10 bps (US$)",
                    single_fee * SAT_USD, single_fee))
    for i, chunk in enumerate((999, 1999)):
        n = math.ceil(gross / chunk)
        fees = (n - 1) * fee_floor(chunk, 10) + \
            fee_floor(gross - (n - 1) * chunk, 10)
        rows.append(row(f"T63-B{i+2}",
                        f"resgate 1 BTC em fatias de {chunk} sats: "
                        f"taxa total US$ (extra=n fatias)",
                        fees * SAT_USD, n))
    # (c) Break-even gas per extra call: saving / extra calls.
    n999 = math.ceil(gross / 999)
    saving = single_fee * SAT_USD
    rows.append(row("T63-C1",
                    "gas de equilibrio por chamada extra (US$)",
                    saving / (n999 - 1), n999 - 1))
    # (d) Gas grades: total gas cost of the 999-sat split.
    for i, gas in enumerate((0.0001, 0.001, 0.01)):
        rows.append(row(f"T63-D{i+1}",
                        f"custo de gas do fatiamento a US$ {gas}/chamada",
                        gas * n999, saving - gas * n999))
    # (e) Mint asymmetry: smallest deposit (1 sat) at DOWN US$ 100
    # mints gross DOWN in wei; its fee in wei is far from zero, and
    # splitting a mint saves < 1 wei of DOWN per extra call.
    gross_down_wei = int(SAT_USD / 100 * 1e18)
    rows.append(row("T63-E1",
                    "deposito minimo 1 sat: DOWN bruto (extra=wei), "
                    "taxa wei em valor US$",
                    (gross_down_wei * 10 // BPS_DENOM) / 1e18 * 100,
                    gross_down_wei))
    # (f) Ceil fix: fee on a 999-sat chunk becomes 1 sat; splitting
    # 1 BTC then pays MORE than the single redemption. Minimum
    # redeemable gross rises from 1 to 2 sats (1 fee + 1 out).
    rows.append(row("T63-F1",
                    "com teto (ceil): taxa da fatia de 999 sats (US$)",
                    fee_ceil(999, 10) * SAT_USD, fee_ceil(999, 10)))
    rows.append(row("T63-F2",
                    "com teto: taxa total do fatiamento de 1 BTC (US$)",
                    n999 * SAT_USD, n999))
    # (g) Rounding dust left in the vault per redemption (< 1 sat):
    # 100,000 redemptions leave at most / on uniform average.
    rows.append(row("T63-G1",
                    "poeira de arredondamento, 100 mil resgates: "
                    "maximo US$ (extra=media uniforme)",
                    100_000 * SAT_USD, 50_000 * SAT_USD))

    for r in rows:
        print(f"{r['key']:<8} {r['caso']:<58} {r['valor_usd']:>14,.4f}  extra={r['extra']:.4f}")

    # Self-checks (hand values).
    assert max_fee_free_chunk(10) == 999
    assert max_fee_free_chunk(5) == 1999
    assert fee_floor(999, 10) == 0 and fee_floor(1000, 10) == 1
    assert abs(999 * SAT_USD - 0.8991) < 1e-9
    assert single_fee == 100_000 and abs(saving - 90.0) < 1e-9
    assert n999 == 100_101, n999
    assert abs(saving / (n999 - 1) - 0.000899) < 1e-6
    assert gross_down_wei == 9_000_000_000_000
    assert fee_ceil(999, 10) == 1 and fee_ceil(100_000_000, 10) == 100_000
    assert fee_ceil(1, 10) == 1 and fee_floor(0, 10) == 0
    assert fee_ceil(12345, 0) == 0  # zero fee stays zero under ceil
    print("self-checks OK")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t63_fatiamento_taxa.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["key", "caso", "valor_usd", "extra"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

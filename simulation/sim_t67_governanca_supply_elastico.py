#!/usr/bin/env python3
"""T67 -- Governance on an elastic, redeemable supply: votes for rent.

Question: Phase 3 plans "governance with timelock" (whitepaper
section 11) but never says WHICH token votes. If DOWN itself votes,
the supply is elastic and every token is redeemable at NAV, so
voting power is not bought -- it is RENTED. To hold a fraction q of
the post-mint supply an attacker mints

    m = q / (1 - q) * S        (S = existing supply)

depositing q/(1-q) * NAV of BTC, votes, and redeems. With BTC flat
the round trip costs only the mint+redeem fees: at the 10 bps cap,
loss = D * (1 - (1-f)**2) ~ 0.20% of the deposit D. A majority
(q = 50%) needs a deposit equal to the whole NAV but costs ~0.20%
of NAV, not 50% of NAV. A flash loan removes even the capital:
borrow the BTC, mint, vote, redeem, repay in one transaction, if
the snapshot reads current balances.

Defenses priced here: (i) timelock alone -- if redeem is allowed
while execution waits, the attacker exits before execution and the
cost is unchanged; (ii) lock through execution -- the attacker
carries -1x exposure on the deposit for the lock (a +10% BTC day
costs 10% of the deposit; the sideways decay paths of scenarios
3 and 18 cost 8.77% / 1.17%); (iii) time-weighted power
(balance * min(days held, 30)/30) against seasoned holders;
(iv) quorum -- with 10% turnout and no quorum, minting just over
the turnout wins; a 20%-of-supply quorum raises the mint floor.
Buying a majority in the secondary market at NAV costs NAV/2 --
and that cost HALVES after a +50% BTC day (NAV 45k), exactly when
the vault is wounded: control is cheapest in the stress state.

Grades: NAV0 = US$ 90,000, supply 900 DOWN at US$ 100 (reference
example), fee f = 10 bps per side (invariant cap; 5 bps shown),
flash-loan fee 9 bps illustrative grade, no source in repo.
Hand arithmetic, stdlib only. Self-checks at the end.
Writes results_t67_governanca_supply_elastico.csv.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0            # DOWN at US$ 100
FEE = 0.0010              # 10 bps per side, invariant cap
FLASH_FEE = 0.0009        # 9 bps, illustrative grade, no source


def mint_deposit(q, nav=NAV0):
    """USD deposit to mint a fraction q of the post-mint supply."""
    return q / (1.0 - q) * nav


def round_trip_cost(deposit, fee=FEE):
    """Fee loss minting then redeeming with BTC flat: the mint fee
    is taken in DOWN, the redeem fee in BTC, so the holder keeps
    (1-f)**2 of the deposit's value."""
    return deposit * (1.0 - (1.0 - fee) ** 2)


def buy_majority_cost(nav):
    """Secondary-market majority at NAV (ignores the T40 discount
    band and price impact of buying half the float)."""
    return nav / 2.0


def sideways_factor(swing, cycles):
    """DOWN factor over `cycles` 2-day round trips: BTC +swing then
    back to start. Day 1 DOWN x (1-swing); day 2 BTC returns
    -swing/(1+swing), DOWN x (1 + swing/(1+swing))."""
    return ((1.0 - swing) * (1.0 + swing / (1.0 + swing))) ** cycles


def time_weighted_share(days, cap=30.0):
    """Attacker share minting a bare majority (900 new vs 900
    seasoned) when power = balance * min(days, cap)/cap and the
    existing holders are fully seasoned."""
    atk = SUPPLY * min(days, cap) / cap
    return atk / (atk + SUPPLY)


def row(key, caso, valor, extra=0.0):
    return {"key": key, "caso": caso,
            "valor_usd": round(valor, 6), "extra": round(extra, 6)}


def main():
    rows = []
    # (a) Buying a majority at NAV, by vault state (extra = NAV).
    for i, (label, nav) in enumerate((
            ("BTC -50% (NAV 135k)", 135_000.0),
            ("base (NAV 90k)", 90_000.0),
            ("BTC +50% (NAV 45k)", 45_000.0),
            ("BTC +90% (NAV 9k)", 9_000.0))):
        rows.append(row(f"T67-A{i+1}",
                        f"comprar maioria {label} US$ (extra=NAV)",
                        buy_majority_cost(nav), nav))
    # (b) Minting to fraction q: deposit (extra = round-trip fee
    # cost at 10 bps/side, BTC flat).
    for i, q in enumerate((0.10, 0.25, 0.50)):
        d = mint_deposit(q)
        rows.append(row(f"T67-B{i+1}",
                        f"mint p/ {q:.0%} do supply pos-mint: deposito "
                        f"US$ (extra=custo ida-e-volta 10bps/lado)",
                        d, round_trip_cost(d)))
    # (c) Majority round trip at 5 bps/side; flash-loan variant
    # (extra = deposit, capital never owned).
    d = mint_deposit(0.50)
    rows.append(row("T67-C1",
                    "maioria mint+resgate a 5bps/lado: custo US$ "
                    "(extra=deposito)",
                    round_trip_cost(d, 0.0005), d))
    rows.append(row("T67-C2",
                    "maioria via flash loan (9bps grade): custo US$ "
                    "(extra=deposito emprestado)",
                    round_trip_cost(d) + FLASH_FEE * d, d))
    # (d) Lock through execution: P&L on the majority deposit
    # (extra = % of deposit). Unhedged -1x exposure.
    rows.append(row("T67-D1",
                    "lock maioria, BTC +10% no lock: perda US$ "
                    "(extra=% deposito)", 0.10 * d, 0.10))
    rows.append(row("T67-D2",
                    "lock maioria, BTC -10% no lock: ganho US$ "
                    "(extra=% deposito)", 0.10 * d, 0.10))
    f3 = sideways_factor(0.10, 5)     # scenario 3 path, 10 days
    rows.append(row("T67-D3",
                    "lock maioria 10d lateral +-10% (cen.3): perda "
                    "US$ (extra=fator DOWN)", d * (1.0 - f3), f3))
    f18 = sideways_factor(0.02, 15)   # scenario 18 path, 30 days
    rows.append(row("T67-D4",
                    "lock maioria 30d lateral +-2% (cen.18): perda "
                    "US$ (extra=fator DOWN)", d * (1.0 - f18), f18))
    # (e) Timelock only, redeem allowed during the wait: cost is
    # the plain round trip whatever the delay (extra = delay days).
    rows.append(row("T67-E1",
                    "timelock 7d c/ resgate livre: custo maioria US$ "
                    "(extra=dias)", round_trip_cost(d), 7.0))
    # (f) Time-weighted power (cap 30d) vs seasoned holders:
    # attacker share minting a bare majority (extra = mint needed
    # in DOWN to exceed seasoned power at that age).
    for i, days in enumerate((1.0, 7.0, 30.0)):
        rows.append(row(f"T67-F{i+1}",
                        f"poder ponderado dia {days:.0f}: share do "
                        f"mint-majoritario (extra=DOWN p/ superar)",
                        time_weighted_share(days),
                        SUPPLY * 30.0 / days))
    # (g) Low turnout: 10% of supply votes (90 DOWN). No quorum:
    # mint just over turnout. Quorum 20% of post-mint supply:
    # mint floor m = 0.20/0.80 * S (extra = round-trip cost).
    for i, (label, m_down) in enumerate((
            ("sem quorum, turnout 10%: mint 91 DOWN", 91.0),
            ("quorum 20% supply: mint 225 DOWN", 225.0))):
        dep = m_down * NAV0 / SUPPLY
        rows.append(row(f"T67-G{i+1}",
                        f"{label}: deposito US$ (extra=custo i-e-v)",
                        dep, round_trip_cost(dep)))

    for r in rows:
        print(f"{r['key']:<8} {r['caso']:<58} {r['valor_usd']:>14,.4f}  extra={r['extra']:.4f}")

    # Self-checks (hand values).
    assert abs(mint_deposit(0.50) - 90_000.0) < 1e-9
    assert abs(mint_deposit(0.10) - 10_000.0) < 1e-9
    assert abs(mint_deposit(0.25) - 30_000.0) < 1e-9
    assert abs(round_trip_cost(90_000.0) - 179.91) < 1e-9
    assert abs(round_trip_cost(90_000.0, 0.0005) - 89.9775) < 1e-9
    assert abs(buy_majority_cost(45_000.0) - 22_500.0) < 1e-9
    # Scenario 3 ends DOWN 91.23 from 100; scenario 18 -1.17%.
    assert abs(sideways_factor(0.10, 5) - 0.912337) < 1e-6
    assert abs(sideways_factor(0.02, 15) - 0.988300) < 1e-6
    assert abs(time_weighted_share(1.0) - 30.0 / 930.0) < 1e-12
    assert abs(time_weighted_share(30.0) - 0.50) < 1e-12
    # Quorum floor: 225 / (900 + 225) = 20%.
    assert abs(225.0 / 1125.0 - 0.20) < 1e-12
    print("self-checks OK")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t67_governanca_supply_elastico.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["key", "caso", "valor_usd", "extra"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()

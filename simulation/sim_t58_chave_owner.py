#!/usr/bin/env python3
"""T58 — Compromised owner key: extraction ceiling vs destruction ceiling.

Question: WHITEPAPER.md section 11 lists the single-key owner's
powers (pause, set fees, set limits, set keeper, rebalance, manage
the insurance fund; planned path multisig -> governance with
timelock) but nobody prices what a compromised key can actually
take. Reading the contracts, the powers split in two: EXTRACTION
(value the attacker pockets) is capped low -- setVault is locked
after the first set (no unbacked mint), MAX_FEE_BPS = 10 caps fees
and fees accrue to remaining holders, not the owner, so the only
direct drain is withdrawInsurance, bounded by the insurance
balance -- while DESTRUCTION (holder loss with no attacker gain)
is uncapped: pause + renounceOwnership locks the whole NAV,
emergencyCloseAndPause kills the delta, and owner rebalance is
unguarded (the keeper guard does not apply to the owner).

Model: NAV0 = 90,000, supply 900 DOWN at US$ 100, BTC flat unless
stated. Insurance grades 1/5/10% of NAV, secondary discount grades
10/25% (pause buyback) and 90% (permanent lock recovery),
settlement cost 0.24% of NAV (midpoint of the 0.20-0.28% full-
settlement range in WHITEPAPER.md section 11 / contract header;
whether a no-move owner rebalance re-settles the full notional on
a real adapter is M4 verification -- the burn rows are conditional
on it). Grades are illustrative, no source in the repo. Extortion,
external short positions and legal recovery are out. Stdlib only.
Self-checks at the end. Writes results_t58_chave_owner.csv.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0
MAX_FEE = 0.0010        # MAX_FEE_BPS = 10 in BTCDownVault
SETTLE_COST = 0.0024    # midpoint of 0.20-0.28% per full settlement


def row(key, caso, extracao, perda, nav):
    return {
        "key": key,
        "caso": caso,
        "extracao_usd": round(extracao, 2),
        "perda_holder_usd": round(perda, 2),
        "nav_restante_usd": round(nav, 2),
        "extracao_pct_nav": round(100.0 * extracao / NAV0, 4),
        "perda_pct_nav": round(100.0 * perda / NAV0, 4),
    }


def main():
    rows = []
    rows.append(row("T58-A", "normal sem comprometimento", 0, 0, NAV0))
    # Direct drain: withdrawInsurance, bounded by insurance balance.
    # Published NAV does not move; holders lose the buffer.
    for key, pct in (("T58-B", 0.01), ("T58-C", 0.05), ("T58-D", 0.10)):
        ins = NAV0 * pct
        rows.append(row(key, f"drena seguro {pct:.0%} do NAV",
                        ins, ins, NAV0))
    # setVault locked after first set: unbacked mint reverts.
    rows.append(row("T58-E", "setVault travado mint sem lastro",
                    0, 0, NAV0))
    # Fee endgame: fees at the 10 bps cap, other 90% redeem, fee
    # stays for remaining holders; attacker sole remaining captures
    # it (via redeem + orphan sweep to insurance + withdraw).
    fee_capture = 0.90 * NAV0 * MAX_FEE
    rows.append(row("T58-F", "taxa 10bps fim de jogo captura fee alheio",
                    fee_capture, fee_capture, NAV0))
    # Pause + buy the secondary discount, unpause, redeem.
    # Buy 10% of supply at discount d, redeem gross 9,000 minus
    # 0.10% redeem fee.
    for key, d in (("T58-G", 0.10), ("T58-H", 0.25)):
        gross = 0.10 * NAV0
        profit = gross * d - gross * MAX_FEE
        rows.append(row(key, f"pause compra 10% desconto {d:.0%}",
                        profit, gross * d, NAV0 - gross + gross * MAX_FEE))
    # Destruction: pause + renounceOwnership locks the NAV forever;
    # secondary recovery grade 10% of NAV.
    rows.append(row("T58-I", "pause+renounce trava NAV p/ sempre",
                    0, 0.90 * NAV0, NAV0))
    # emergencyCloseAndPause kills the delta (like the T57 gap):
    # BTC -50% delivers 90,000 vs 135,000 target; +50% windfall.
    rows.append(row("T58-J", "emergencyClose BTC-50% delta morto",
                    0, 45_000, NAV0))
    rows.append(row("T58-K", "emergencyClose BTC+50% windfall",
                    0, -45_000, NAV0))
    # Owner rebalance burn, conditional on each call re-settling
    # the full notional at 0.24% of NAV (M4 to verify no-op case).
    for key, n, label in (("T58-L", 70, "rebalance owner 10/dia 7d"),
                          ("T58-M", 30, "rebalance owner 1/dia 30d")):
        nav = NAV0 * (1.0 - SETTLE_COST) ** n
        rows.append(row(key, label, 0, NAV0 - nav, nav))
    # Mitigations. Timelock 7d on withdrawInsurance with redemption
    # open: attacker still takes the fund after expiry, but holders
    # exit first paying only the 0.10% redeem fee.
    rows.append(row("T58-N", "timelock saque 7d holder sai antes",
                    0.05 * NAV0, NAV0 * MAX_FEE, 0))
    # Multisig 2-of-3 gating value powers: one key extracts zero.
    rows.append(row("T58-O", "multisig 2-de-3 uma chave so",
                    0, 0, NAV0))

    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    # Drain equals the insurance grade; NAV published unchanged
    assert by["T58-B"]["extracao_usd"] == 900.0
    assert by["T58-C"]["extracao_usd"] == 4_500.0
    assert by["T58-D"]["extracao_usd"] == 9_000.0
    assert by["T58-C"]["nav_restante_usd"] == NAV0
    # Locked setVault: zero unbacked mint
    assert by["T58-E"]["extracao_usd"] == 0.0
    # Fee endgame: 0.90 * 90,000 * 0.10% = 81
    assert by["T58-F"]["extracao_usd"] == 81.0
    # Pause buyback: 10% discount -> 900 - 9 fee = 891;
    # 25% -> 2,250 - 9 = 2,241; seller loses the full discount
    assert by["T58-G"]["extracao_usd"] == 891.0
    assert by["T58-H"]["extracao_usd"] == 2_241.0
    assert by["T58-H"]["perda_holder_usd"] == 2_250.0
    # Pause+renounce: zero extraction, 90% of NAV lost at the
    # 10% secondary-recovery grade
    assert by["T58-I"]["extracao_usd"] == 0.0
    assert by["T58-I"]["perda_holder_usd"] == 81_000.0
    # Delta killed: -50% misses 45,000 of target; +50% windfall
    assert by["T58-J"]["perda_holder_usd"] == 45_000.0
    assert by["T58-K"]["perda_holder_usd"] == -45_000.0
    # Rebalance burn: 90,000 * 0.9976^70 and ^30
    assert abs(by["T58-L"]["nav_restante_usd"]
               - 90_000.0 * 0.9976 ** 70) < 0.01
    assert abs(by["T58-M"]["nav_restante_usd"]
               - 90_000.0 * 0.9976 ** 30) < 0.01
    assert by["T58-L"]["perda_holder_usd"] > by["T58-M"]["perda_holder_usd"]
    # Timelock: fund still taken (4,500), holder loss = exit fee 90
    assert by["T58-N"]["extracao_usd"] == 4_500.0
    assert by["T58-N"]["perda_holder_usd"] == 90.0
    # Multisig single key: nothing
    assert by["T58-O"]["extracao_usd"] == 0.0
    # Headline asymmetry: max direct extraction (insurance 10%)
    # is 9,000 = 10% of NAV; max destruction is 81,000 = 90%
    assert by["T58-D"]["extracao_pct_nav"] == 10.0
    assert by["T58-I"]["perda_pct_nav"] == 90.0

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t58_chave_owner.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print("self-checks OK ->", out)


if __name__ == "__main__":
    main()

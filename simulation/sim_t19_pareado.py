#!/usr/bin/env python3
"""
T19 — vault pareado UP/DOWN: o short e interno, nao ha perp (tese radical).

Premissa questionada: DOWN precisa de um short externo (perp/DLC/puts).
Alternativa: um segundo token, UP, deposita do outro lado do mesmo vault
e o ganho de um e a perda do outro. Sem venue, sem funding, sem margem,
sem liquidacao por keeper, sem ponte (M7 some) e sem execucao assincrona
(Tese 4 some). O custo vira demanda: alguem precisa querer o outro lado.

Duas variantes, mesmo payoff bruto do DOWN por epoca (7 dias):

  T19-A (estavel 1:1): DOWN e UP depositam US$ 90.000 cada em USDC.
      NAV_DOWN = NAV0 * (2 - P/P0), piso 0; NAV_UP = 2*NAV0 - NAV_DOWN.
      Soma constante em dolar. Resgate em BTC exige swap USDC->wBTC
      (cenario 26) e o lastro deixa de ser BTC — quebra o invariante
      atual, e decisao do dono, nao detalhe.

  T19-B (BTC 1:2): DOWN deposita 1 BTC, UP deposita 2 BTC (pool 3 BTC).
      NAV_DOWN = 2*P0 - P (a formula atual); NAV_UP = 4*P - 2*P0.
      Resgate nativo em BTC dos dois lados, sem swap. Mas o UP e um
      token +2x que zera numa queda de -50% na epoca, e exige 2 BTC de
      demanda long alavancada para cada 1 BTC de DOWN. Com 1:1 em BTC
      o DOWN nao cabe no pool (a -50% ele pede US$ 135.000 de um pool
      que vale US$ 90.000) — 1:2 e o minimo para o DOWN ficar inteiro
      ate -50%.

Comparacao (epocas de 7 dias, reancoragem no fim de cada epoca):
  PAREADO  payoff bruto, custo de execucao zero, funding zero.
           Assume re-pareamento total a cada epoca (dinheiro UP novo
           chega) — a tabela de re-pareamento abaixo mede essa hipotese.
  PERP     pacote semanal USDC (Tese 11/12): mesmo payoff bruto menos
           maker 0,03% do NAV por liquidacao semanal, funding zero.
  PERP+F   PERP + funding correlacionado do cenario 31 (M8):
           bps/dia = 1,53 + 300*r sobre o nocional 1x. Inclinacao
           ilustrativa, nao calibrada (calibrar e o M9).

Ressalvas: caminhos construidos a mao, sem historia real (M9); demanda
UP nao medida (nenhum numero aqui prova que ela existe); oraculo de
liquidacao da epoca continua necessario (Tese 8 nao some); saida no
meio da epoca nao modelada (mercado secundario ou resgate antecipado
com haircut sao desenho em aberto).
"""

import csv
import os

P0 = 90_000.0
NAV0 = 90_000.0
EPOCH_DAYS = 7
MAKER_WEEKLY = 0.0003          # 0,03% do NAV por liquidacao (pacote USDC 1x)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t19_pareado.csv")


def paired_down(nav0, anchor, price):
    """NAV do DOWN numa epoca pareada: NAV0*(2 - P/P0), piso 0."""
    return max(0.0, nav0 * (2.0 - price / anchor))


def run_path(prices):
    """Tres trilhas sobre precos diarios; epoca de 7 dias.

    Devolve (pareado, perp, perp_funding, funding_total_usd).
    Reancoragem (e liquidacao do perp) a cada 7 dias e no fim do caminho
    se ele nao for multiplo de 7 — caminhos aqui sao multiplos de 7.
    """
    nav_paired = nav_perp = nav_perp_f = NAV0
    anchor = prices[0]
    start_paired = start_perp = start_perp_f = NAV0
    funding_total = 0.0
    for day in range(1, len(prices)):
        price = prices[day]
        r = price / prices[day - 1] - 1.0
        # funding do dia sobre o NAV do inicio do dia (nocional 1x)
        bps = 1.53 + 300.0 * r
        # funding only on days the vault ends alive: a +100% jump kills
        # the short before any funding credit (declared model choice)
        alive = paired_down(start_perp_f, anchor, price) > 0.0
        funding_today = bps / 10_000.0 * nav_perp_f if alive else 0.0
        funding_total += funding_today
        nav_paired = paired_down(start_paired, anchor, price)
        nav_perp = paired_down(start_perp, anchor, price)
        nav_perp_f = max(0.0, nav_perp_f + funding_today + (
            paired_down(start_perp_f, anchor, price)
            - paired_down(start_perp_f, anchor, prices[day - 1])))
        if day % EPOCH_DAYS == 0:
            nav_perp *= (1.0 - MAKER_WEEKLY)
            nav_perp_f *= (1.0 - MAKER_WEEKLY)
            anchor = price
            start_paired, start_perp, start_perp_f = \
                nav_paired, nav_perp, nav_perp_f
    return nav_paired, nav_perp, nav_perp_f, funding_total


def main():
    flat = [P0] * 29
    sideways = [P0]
    for d in range(28):
        sideways.append(sideways[-1] * (1.05 if d % 2 == 0 else 1.0 / 1.05))
    paths = [
        ("T19-A", "Flat 28d", flat),
        ("T19-B", "Sideways +-5% 28d", sideways),
        ("T19-C", "Crash -10%/day x14", [P0 * 0.9 ** d for d in range(15)]),
        ("T19-D", "Rally +5%/day x14", [P0 * 1.05 ** d for d in range(15)]),
        ("T19-E", "Ambush +50% d1, flat", [P0, P0 * 1.5] + [P0 * 1.5] * 13),
        ("T19-F", "Drop -50% d1, flat", [P0, P0 * 0.5] + [P0 * 0.5] * 13),
        ("T19-G", "+100% in epoch, flat", [P0, P0 * 2.0] + [P0 * 2.0] * 13),
        ("T19-H", "-90% in epoch, flat", [P0, P0 * 0.1] + [P0 * 0.1] * 13),
    ]

    print("== T19 — paired UP/DOWN vault vs weekly USDC perp package ==")
    print("Epoch 7d. PAIRED: gross payoff, no execution cost, no funding "
          "(assumes full re-pairing each epoch).")
    print("PERP: same gross minus maker 0.03%/weekly settle. "
          "PERP+F: + correlated funding (M8 formula).")
    print(f"{'path':<24} | {'BTC end':>10} | {'paired':>12} | {'perp':>12} | "
          f"{'perp+fund':>12} | {'funding $':>11}")
    print("-" * 104)
    rows = []
    for key, label, prices in paths:
        paired, perp, perp_f, funding = run_path(prices)
        rows.append((key, label, prices[-1], paired, perp, perp_f, funding))
        print(f"{label:<24} | {prices[-1]:>10,.0f} | {paired:>12,.2f} | "
              f"{perp:>12,.2f} | {perp_f:>12,.2f} | {funding:>11,.2f}")

    # --- self-checks (hand arithmetic) ---
    by_key = {r[0]: r for r in rows}
    # flat: paired flat; perp pays 4 weekly settles: 90000*(1-0.0003)^4
    assert abs(by_key["T19-A"][3] - 90_000.0) < 0.01
    assert abs(by_key["T19-A"][4] - 90_000.0 * (1 - 0.0003) ** 4) < 0.01
    # -50% epoch: paired 135,000 (DOWN US$150, redemption 3 BTC at 45k in
    # the BTC 1:2 variant); perp one settle less
    assert abs(by_key["T19-F"][3] - 135_000.0) < 0.01
    assert abs(by_key["T19-F"][3] / 45_000.0 - 3.0) < 1e-9
    # +50% epoch: paired 45,000 — no liquidation (the 2x wBTC short dies
    # here, scenario 20; the 1x/paired payoff does not)
    assert abs(by_key["T19-E"][3] - 45_000.0) < 0.01
    # +100% epoch: DOWN zero in both, terminal
    assert by_key["T19-G"][3] == 0.0 and by_key["T19-G"][4] == 0.0
    assert by_key["T19-G"][5] == 0.0  # funding does not resurrect it
    # -90% epoch: paired 90,000*(2-0.1) = 171,000 (+90%, cap is +100%)
    assert abs(by_key["T19-H"][3] - 171_000.0) < 0.01
    # BTC 1:1 impossibility: pool 2 BTC at 45k = 90,000 < DOWN claim 135,000
    assert 2 * 45_000.0 < 135_000.0
    # BTC 1:2: UP claim 4P-2P0 USD; zero at P=45,000 (-50% epoch); at
    # +50% UP claims US$ 360,000 = 2.667 BTC (deposited 2 BTC: +2x).
    assert abs((4 * 135_000.0 - 2 * P0) - 360_000.0) < 0.01  # USD claim
    assert abs((4 * 135_000.0 - 2 * P0) / 135_000.0 - 8.0 / 3.0) < 1e-9
    assert abs((4 * 45_000.0 - 2 * P0) - 0.0) < 0.01

    print()
    print("Re-pairing after one epoch (stable 1:1, pools start 90k/90k):")
    print(f"{'epoch move':>10} | {'DOWN pool':>12} | {'UP pool':>12} | "
          f"{'DOWN re-pairable':>16} | {'new UP $ needed':>15}")
    print("-" * 104)
    repair_rows = []
    for move in (-0.50, -0.30, -0.10, 0.10, 0.30, 0.50):
        down = paired_down(NAV0, P0, P0 * (1 + move))
        up = 2 * NAV0 - down
        frac = min(1.0, up / down) if down > 0 else 1.0
        needed = max(0.0, down - up)
        repair_rows.append((move, down, up, frac, needed))
        print(f"{move:>+9.0%} | {down:>12,.2f} | {up:>12,.2f} | "
              f"{frac:>15.1%} | {needed:>15,.2f}")
    # -50%: DOWN 135k, UP 45k, only 1/3 re-pairs, 90k of new UP money
    assert abs(repair_rows[0][3] - 1.0 / 3.0) < 1e-9
    assert abs(repair_rows[0][4] - 90_000.0) < 0.01
    # +50%: all of DOWN re-pairs (UP pool is bigger)
    assert repair_rows[-1][3] == 1.0 and repair_rows[-1][4] == 0.0

    print()
    print("Demand imbalance (DOWN:UP deposits) -> paired fraction of DOWN,")
    print("blended execution drag if the rest runs on the weekly perp package")
    print("(-1.55%/yr on the unpaired part; funding forfeited on paired part):")
    print(f"{'DOWN:UP':>8} | {'paired frac':>11} | {'blended drag/yr':>15}")
    print("-" * 104)
    imb_rows = []
    for ratio in (1, 2, 3, 9):
        frac = 1.0 / ratio
        drag_simple = -1.55 * (1 - frac)  # linear blend, declared approx.
        imb_rows.append((ratio, frac, drag_simple))
        print(f"{ratio:>7}:1 | {frac:>10.1%} | {drag_simple:>14.2f}%")
    assert abs(imb_rows[1][2] - (-0.775)) < 1e-9

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "label", "btc_end_usd", "paired_nav_usd",
                    "perp_nav_usd", "perp_funding_nav_usd", "funding_usd"])
        for key, label, btc_end, paired, perp, perp_f, funding in rows:
            w.writerow([key, label, f"{btc_end:.2f}", f"{paired:.2f}",
                        f"{perp:.2f}", f"{perp_f:.2f}", f"{funding:.2f}"])
    print(f"\nResults saved to {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()

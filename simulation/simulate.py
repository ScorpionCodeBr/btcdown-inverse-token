#!/usr/bin/env python3
"""
Simulação do BTCDOWN Inverse (-1x diário, com rebalanceamento diário).
Python puro, só stdlib. Não é recomendação de investimento.

Modelo (entre rebalanceamentos, válido por 1 período):
    NAV(P) = NAV0 * (2 - P / P0)
    retorno_NAV = - retorno_BTC  (no período)
    preço_DOWN = NAV / supply
    resgate_em_BTC = NAV / P     (para a posição que depositou 1 BTC no início)

Por que NAV = 2*P0 - P (na escala do exemplo)?
O vault detém 1 BTC de colateral (long 1x) e abre short de 2x o valor.
Net = +1 - 2 = -1. Em dólares, com NAV0 = P0 no exemplo de 1 BTC:
    NAV = P (colateral) + 2*(P0 - P) (lucro do short)
        = 2*P0 - P.
Generalização: para alvo -Lx, short = (1 + L) * NAV.

Rebalanceamento diário: no fim de cada dia o PnL é realizado, P0 passa a ser
o preço atual e o short é reajustado para 2x o NAV atual. Isso evita que uma
alta acumulada do BTC zere o NAV, mas cria decay de volatilidade: em mercado
lateral e volátil o NAV cai mesmo com o BTC terminando no mesmo preço.

Exemplo de referência (tem que bater):
    BTC 90.000 -> 45.000 (-50%): NAV 90.000 -> 135.000, DOWN 100 -> 150,
    resgate de 1 BTC depositado = 135.000 / 45.000 = 3 BTC.
    BTC 90.000 -> 135.000 (+50%): NAV 90.000 -> 45.000, DOWN 100 -> 50,
    resgate = 45.000 / 135.000 = 0,33 BTC.
"""

import csv
import os

P0 = 90_000.0
NAV0 = 90_000.0
SUPPLY = 900.0          # 1 BTC depositado gera 900 DOWN a US$ 100 cada
DOWN0 = NAV0 / SUPPLY  # US$ 100

RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.csv")


def nav_after(nav, p_prev, p_new):
    """NAV após 1 período, com rebalanceamento no início do período.

    retorno_NAV = -retorno_BTC. Se o BTC subir mais de 100% num período,
    o NAV zera (floor em 0) — é a liquidação do período.
    """
    if p_prev <= 0 or p_new < 0:
        raise ValueError("preços devem ser positivos")
    factor = 2.0 - p_new / p_prev
    return max(0.0, nav * factor)


def run_series(name, prices):
    """Roda uma série de preços. Retorna lista de (dia, preço, nav, down, resgate_btc)."""
    rows = [(0, prices[0], NAV0, DOWN0, NAV0 / prices[0])]
    nav = NAV0
    for day in range(1, len(prices)):
        nav = nav_after(nav, prices[day - 1], prices[day])
        rows.append((day, prices[day], nav, nav / SUPPLY, nav / prices[day] if prices[day] else 0.0))
    return name, rows


def print_scenario(name, rows):
    print(f"\n== {name} ==")
    print(f"{'dia':>3} | {'BTC (US$)':>12} | {'NAV (US$)':>12} | {'DOWN (US$)':>11} | {'resgate (BTC)':>13}")
    print("-" * 63)
    for day, price, nav, down, redeem in rows:
        print(f"{day:>3} | {price:>12,.2f} | {nav:>12,.2f} | {down:>11,.2f} | {redeem:>13,.4f}")
    first = rows[0]
    last = rows[-1]
    print(f"Variação BTC: {(last[1] / first[1] - 1) * 100:+.2f}% | "
          f"Variação NAV/DOWN: {(last[2] / first[2] - 1) * 100:+.2f}% | "
          f"Resgate final: {last[4]:.4f} BTC por 1 BTC depositado")


def main():
    scenarios = []

    # Cenário 1 — queda de 50% em 1 dia (exemplo de referência)
    scenarios.append(run_series(
        "Cenário 1 — BTC 90.000 -> 45.000 (-50% em 1 dia)",
        [90_000.0, 45_000.0],
    ))

    # Cenário 2 — alta de 50% em 1 dia (exemplo de referência)
    scenarios.append(run_series(
        "Cenário 2 — BTC 90.000 -> 135.000 (+50% em 1 dia)",
        [90_000.0, 135_000.0],
    ))

    # Cenário 3 — BTC lateral e volátil: alterna +10% / -9,09%, voltando a 90.000
    # a cada 2 dias. Em 10 dias o BTC termina em 90.000, mas o NAV cai (decay).
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99.000
        prices.append(prices[-1] / 1.10)        # -9,09% -> 90.000
    scenarios.append(run_series(
        "Cenário 3 — BTC lateral volátil por 10 dias (termina em 90.000)",
        prices,
    ))

    # Cenário 4 — queda prolongada: -10% ao dia por 10 dias
    prices = [90_000.0]
    for _ in range(10):
        prices.append(prices[-1] * 0.90)
    scenarios.append(run_series(
        "Cenário 4 — BTC cai 10% ao dia por 10 dias",
        prices,
    ))

    # Cenário 5 — alta que zeraria sem rebalanceamento, com rebalanceamento não zera
    # BTC +60% num dia e +60% no outro: sem rebalancear, NAV = 2*90.000 - 230.400 < 0.
    # Com rebalanceamento diário: dia 1 NAV *0,40; dia 2 NAV *0,40 de novo.
    scenarios.append(run_series(
        "Cenário 5 — BTC +60% ao dia por 2 dias (dobra e passa de 2x)",
        [90_000.0, 144_000.0, 230_400.0],
    ))

    for name, rows in scenarios:
        print_scenario(name, rows)

    # Salva results.csv (um arquivo, todas as séries)
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "day", "btc_price_usd", "nav_usd", "down_price_usd",
                    "redeem_btc_per_1_btc_deposited"])
        for name, rows in scenarios:
            for day, price, nav, down, redeem in rows:
                w.writerow([name, day, f"{price:.2f}", f"{nav:.2f}",
                            f"{down:.2f}", f"{redeem:.6f}"])

    print(f"\nResultados salvos em {RESULTS_PATH}")

    # Checagem de consistência com o exemplo de referência (falha se divergir)
    _, r1 = scenarios[0]
    _, r2 = scenarios[1]
    assert abs(r1[-1][2] - 135_000.0) < 0.01, f"NAV cenário 1: {r1[-1][2]}"
    assert abs(r1[-1][3] - 150.0) < 0.01, f"DOWN cenário 1: {r1[-1][3]}"
    assert abs(r1[-1][4] - 3.0) < 1e-9, f"resgate cenário 1: {r1[-1][4]}"
    assert abs(r2[-1][2] - 45_000.0) < 0.01, f"NAV cenário 2: {r2[-1][2]}"
    assert abs(r2[-1][3] - 50.0) < 0.01, f"DOWN cenário 2: {r2[-1][3]}"
    assert abs(r2[-1][4] - 1.0 / 3.0) < 1e-9, f"resgate cenário 2: {r2[-1][4]}"
    print("Checagem do exemplo de referência: OK "
          "(queda -50% => NAV US$ 135.000, DOWN US$ 150, resgate 3 BTC; "
          "alta +50% => NAV US$ 45.000, DOWN US$ 50, resgate 0,33 BTC)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
T35 — liveness do keeper: o rebalanceamento semanal precisa acontecer
na hora, e o que acontece se ele faltar?

Premissa questionada: o pacote section-10 (colateral USDC, short 1x,
lote semanal) assume que alguem executa o lote toda semana. Se o
keeper faltar, a quantidade do short q fica congelada e a alavancagem
deriva: apos retorno r desde a ancora, L = (1+r)/(1-r) (+10% -> 1,222x;
+50% -> 3x; -10% -> 0,818x; -50% -> 0,333x). A fronteira de morte
continua sendo +100% acumulado desde a ancora — mas sem reancora ela
e alcancada por composicao de semanas comuns (+50% e +50% matam),
enquanto com reancora semanal o mesmo caminho deixa 25% do NAV.

Variantes (NAV0 = US$ 90.000, 52 semanas, funding +5,6%/ano sobre o
nocional no inicio da semana, settle maker 0,03% da equity em cada
rebalanceamento — convencao das T20-T34; semanal reproduz o pacote,
plano US$ 93.708,98):
- SEMANAL: rebalanceia toda semana (regua).
- MISS1: o keeper falta no lote da semana 1 e volta na semana 2
  (q congelado por 2 semanas, depois semanal).
- FLAT1: dead-man switch — faltou o lote da semana 1, o short e
  fechado no fim dela e so reabre no lote da semana 2 (sem exposicao
  na semana 2; settle cobrado no fechamento).
- BOUNTY: terceiro permissionless executa o lote da semana 1 por
  recompensa ilustrativa de 0,1% do NAV (grade, nao cotacao; gas real
  nao modelado) — identico ao semanal menos a recompensa.
- ATRASO2 / ATRASO4: falha cronica — rebalanceia so a cada 2 / 4
  semanas o ano inteiro (economiza settle, deriva L).

Morte terminal se equity <= 0 no fechamento semanal (pico
intra-semana fora do modelo: fronteiras otimistas, C1). Mint/resgate
durante a falha nao modelado — na pratica a fila travaria junto, o
que e parte do custo. Probabilidade de falha nao estimada: isto mede
o custo condicional, nao o risco esperado.
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
BOUNTY = 0.001
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t35_keeper.csv")
VARIANTS = ["semanal", "miss1", "flat1", "bounty", "atraso2", "atraso4"]


def run(returns, variant):
    equity, price = NAV0, P0
    q = equity / price  # BTC vendidos a descoberto
    for i, r in enumerate(returns):
        funding = q * price * FUNDING / 52.0
        equity += -q * price * r
        price *= 1.0 + r
        if equity <= 0.0:
            return 0.0
        if variant == "semanal":
            rebalance = True
        elif variant in ("miss1", "flat1", "bounty"):
            rebalance = i != 0
        elif variant == "atraso2":
            rebalance = (i + 1) % 2 == 0
        elif variant == "atraso4":
            rebalance = (i + 1) % 4 == 0
        else:
            raise ValueError(variant)
        if variant == "flat1" and i == 0:
            equity = equity * (1.0 - SETTLE) + funding  # fechar o short
            q = 0.0
        elif variant == "bounty" and i == 0:
            equity = equity * (1.0 - SETTLE - BOUNTY) + funding
            q = equity / price
        elif rebalance:
            equity = equity * (1.0 - SETTLE) + funding
            q = equity / price
        else:
            equity += funding
    return equity


def path(returns):
    return (returns + [0.0] * 52)[:52]


FLAT = [0.0] * 52
VOL = [0.10, -1.0 / 11.0] * 26
CRASH = [-0.10] * 13
RALLY = [0.10] * 7

SCENARIOS = [
    ("T35-A", "Plano 52 sem", path(FLAT)),
    ("T35-B", "Volatil +10%/-9,09% sem", path(VOL)),
    ("T35-C", "Crash -10%/sem x13", path(CRASH)),
    ("T35-D", "Rally +10%/sem x7", path(RALLY)),
    ("T35-E", "Alta +50% x2 sem (falha na sem1)", path([0.50, 0.50])),
    ("T35-F", "Queda -50% x2 sem (falha na sem1)", path([-0.50, -0.50])),
    ("T35-G", "+50% depois -33,3% (reversao)", path([0.50, -1.0 / 3.0])),
    ("T35-H", "-50% depois +90% (rebote)", path([-0.50, 0.90])),
    ("T35-I", "+10% depois emboscada +90%", path([0.10, 0.90])),
    ("T35-J", "Rally lento +2%/sem x52", path([0.02] * 52)),
]


def main():
    # Self-checks: semanal reproduz o pacote; identidade da deriva;
    # +50/+50 mata sem reancora e deixa ~25% com reancora.
    assert abs(run(path(FLAT), "semanal") - 93_708.98) < 0.01
    assert abs((1.5 / 0.5) - 3.0) < 1e-12          # L apos +50%
    assert run(path([0.50, 0.50]), "miss1") == 0.0
    assert run(path([0.50, 0.50]), "semanal") > 20_000.0
    # Bounty = semanal menos ~0,1% uma vez (plano: diferenca pequena).
    diff = run(path(FLAT), "semanal") - run(path(FLAT), "bounty")
    assert 50.0 < diff < 150.0, diff

    rows = []
    print(f"{'cenario':<38} | " + " | ".join(f"{v:>11}" for v in VARIANTS))
    print("-" * 112)
    for key, label, returns in SCENARIOS:
        vals = {v: run(returns, v) for v in VARIANTS}
        rows.append({"key": key, "scenario": label,
                     **{f"{v}_usd": f"{vals[v]:.2f}" for v in VARIANTS}})
        print(f"{label:<38} | " + " | ".join(f"{vals[v]:>11,.2f}"
                                             for v in VARIANTS))
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResultados em {RESULTS_PATH}")


if __name__ == "__main__":
    main()

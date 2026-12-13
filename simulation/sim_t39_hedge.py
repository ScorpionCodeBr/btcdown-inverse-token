#!/usr/bin/env python3
"""
T39 — DOWN como hedge de carteira: estatico vs rebalanceado.

Premissa questionada: o DOWN e avaliado sozinho (retorno do token).
O comprador natural talvez seja quem JA tem BTC e nao quer vender
(minerador, tesouraria, holder de longo prazo): para ele o que
importa e a carteira BTC + DOWN, nao o token isolado. E ai o
-1x com reset semanal NAO e hedge parado: comprado e esquecido, o
nocional do DOWN compoe contra o BTC (no crash o hedge vira maior
que a posicao — sobre-hedge convexo; no rebote ele some). Hedge
de verdade exige rebalancear a razao h = DOWN/BTC toda semana,
vendendo DOWN apos a queda e comprando apos a alta — o que
transforma o decay em premio (ou, em h=50% no caminho volatil,
em colheita de volatilidade do constant-mix).

Carteira inicial US$ 180.000 em todos os casos: 1 BTC (US$ 90.000)
+ US$ 90.000 de caixa. Retorno semanal do DOWN = pacote section-10
((1-r)*(1-settle) + funding/52, funding +5,6%/ano, settle maker
0,03% — convencao das T20-T38). Caixa parado a 0% (rendimento do
caixa omitido: penaliza sem_hedge/vender e o h50, que carregam
caixa). Rebalanceamento semanal ao h alvo pagando 0,10% ilustrativo
sobre o nocional ajustado (taxa mint/resgate do desenho; desconto
secundario e capacidade do lote nao modelados — M4). Se o caixa
nao financia a compra do ajuste, o DOWN fica no que o caixa paga
(hedge parcial forcado).

Variantes:
- SEM_HEDGE: 1 BTC + caixa (regua do holder).
- VENDER: vende o BTC, US$ 180.000 em caixa (regua honesta: o
  hedge completo compete com simplesmente sair; o que o DOWN
  vende contra ela e manter o BTC, nao retorno).
- H50_ESTATICO / H100_ESTATICO: compra DOWN de 50%/100% do BTC
  e nao toca.
- H50_REBAL / H100_REBAL: mantem h = 50%/100% toda semana.

Caminhos a mao, sem historia real (M9): a frequencia de tendencia
vs reversao decide se o estatico (aposta convexa) ou o
rebalanceado (seguro) parece melhor. Funding constante (M8):
no crash o funding tende a negativo e corroi justamente o hedge.
Imposto/custodia de manter o BTC vs vender fora do modelo — e a
razao de existir do hedge, nao um numero desta simulacao.
"""

import csv
import os

WEALTH0 = 180_000.0
BTC0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
ADJUST_FEE = 0.001     # ilustrativo: taxa mint/resgate do desenho
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t39_hedge.csv")
VARIANTS = ["sem_hedge", "vender", "h50_estatico", "h100_estatico",
            "h50_rebal", "h100_rebal"]
CONFIG = {  # (h inicial, rebalanceia?)
    "sem_hedge": (0.0, False),
    "vender": (None, False),
    "h50_estatico": (0.5, False),
    "h100_estatico": (1.0, False),
    "h50_rebal": (0.5, True),
    "h100_rebal": (1.0, True),
}


def down_factor(r):
    """Retorno semanal do DOWN (pacote section-10)."""
    if r >= 1.0:
        return 0.0
    return (1.0 - r) * (1.0 - SETTLE) + FUNDING / 52.0


def run(returns, variant):
    h, rebal = CONFIG[variant]
    if h is None:            # vender: caixa puro
        return WEALTH0
    btc = BTC0
    down = h * BTC0
    cash = WEALTH0 - BTC0 - down
    for r in returns:
        btc *= 1.0 + r
        down *= down_factor(r)
        if rebal:
            target = h * btc
            trade = target - down
            if trade > 0.0:
                # Caixa nao financia: compra so o que o caixa paga
                # (h100 comeca sem caixa: rebalanceamento de mao
                # unica ate vender DOWN numa queda).
                trade = min(trade, cash / (1.0 + ADJUST_FEE))
            cash -= trade + abs(trade) * ADJUST_FEE
            down += trade
    return btc + down + cash


def path(returns):
    return (returns + [0.0] * 52)[:52]


SCENARIOS = [
    ("T39-A", "Plano 52 sem", path([0.0] * 52)),
    ("T39-B", "Volatil +10%/-9,09% sem", path([0.10, -1.0 / 11.0] * 26)),
    ("T39-C", "Crash -10%/sem x13", path([-0.10] * 13)),
    ("T39-D", "Alta +50% x2 sem", path([0.50, 0.50])),
    ("T39-E", "Queda -50% x2 sem", path([-0.50, -0.50])),
    ("T39-F", "+50% depois -33,3% (reversao)", path([0.50, -1.0 / 3.0])),
    ("T39-G", "-50% depois +90% (rebote)", path([-0.50, 0.90])),
    ("T39-H", "+10% depois emboscada +90%", path([0.10, 0.90])),
    ("T39-I", "Alta lenta +2%/sem x52", path([0.02] * 52)),
    ("T39-J", "Queda lenta -2%/sem x52", path([-0.02] * 52)),
    ("T39-K", "Alta +15% 1 sem, depois plano", path([0.15])),
    ("T39-L", "Queda -30% 1 sem, depois plano", path([-0.30])),
]


def main():
    flat, vol = path([0.0] * 52), path([0.10, -1.0 / 11.0] * 26)
    crash = path([-0.10] * 13)
    # Self-checks: plano h100 estatico = BTC + pacote (93.708,98);
    # vender e caixa puro; no volatil o estatico paga o decay
    # inteiro e o h50 rebalanceado colhe acima das reguas; no
    # crash o estatico sobre-hedgeia e o rebalanceado h100
    # reproduz vender (seguro, nao aposta).
    assert abs(run(flat, "h100_estatico") - 183_708.98) < 0.01
    assert abs(run(flat, "sem_hedge") - WEALTH0) < 0.01
    assert abs(run(crash, "vender") - WEALTH0) < 0.01
    assert abs(run(vol, "h100_estatico") - 148_200.46) < 0.01
    assert run(vol, "h50_rebal") > WEALTH0
    assert run(crash, "h100_estatico") > 1.9 * WEALTH0
    assert abs(run(crash, "h100_rebal") - 181_059.08) < 0.01
    # h100 sem caixa nao recompra apos alta: no volatil (primeiro
    # movimento e alta) o rebalanceado e identico ao estatico.
    assert abs(run(vol, "h100_rebal")
               - run(vol, "h100_estatico")) < 0.01
    assert run(path([-0.50, 0.90]), "h100_estatico") < 100_000.0
    assert run(path([-0.50, 0.90]), "h100_rebal") > WEALTH0

    rows = []
    print(f"{'cenario (carteira US$ 180 mil)':<38} | "
          + " | ".join(f"{v:>12}" for v in VARIANTS))
    print("-" * 122)
    for key, label, returns in SCENARIOS:
        vals = {v: run(returns, v) for v in VARIANTS}
        rows.append({"key": key, "scenario": label,
                     **{f"{v}_usd": f"{vals[v]:.2f}" for v in VARIANTS}})
        print(f"{label:<38} | "
              + " | ".join(f"{vals[v]:>12,.2f}" for v in VARIANTS))
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResultados em {RESULTS_PATH}")


if __name__ == "__main__":
    main()

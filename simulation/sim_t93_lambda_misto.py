#!/usr/bin/env python3
"""Tese 93 -- lambda assimetrico sob retornos mistos.

A T92 mediu a catraca e o gatilho de beta em caminhos a
mao de retornos limpos e deixou a ressalva: com retornos
mistos o gatilho deixa de ser limpo, e nenhum limiar foi
varrido. Esta tese roda as mesmas regras (modelo de delta
da T91/T92) sobre 2.000 caminhos sinteticos de 90 dias
por regime (semente fixa 93, retornos lognormais diarios),
quatro regimes: neutro (mu 0, sigma 3,5%/dia), alta
(mu +0,3%/dia), queda (mu -0,3%/dia) e vol alta
(mu 0, sigma 7%/dia). Regras: lambda=1, lambda=0,5,
catraca (1 apos alta, 0,5 apos queda) e gatilho de beta
com limiares 1,10 / 1,25 / 1,50.

Resultado central: sob retornos mistos, o drama dos
caminhos a mao quase evapora no NAV -- as medianas de
90 dias diferem por menos de ~1,3% entre regras em todos
os regimes. O que sobra de verdade e giro: lambda=0,5
gira ~57% do cheio e a catraca ~75%, ou seja, o beneficio
mensuravel do lambda parcial e custo de execucao, nao
NAV. A catraca vence o lambda=1 em 63% dos caminhos no
regime neutro, 79% no de alta e 69% no de vol alta, mas
so 42% no de queda (vende a composicao do crash, como a
T92 ja dizia). O gatilho 1,25 quase nunca dispara sob
retornos mistos e fica colado no lambda=0,5; o limiar
1,10 dispara mais e fica entre a catraca e o 0,5.

Caminhos sinteticos com semente fixa, sem serie real
(M9): lognormal iid nao tem cauda gorda, agrupamento de
volatilidade nem gap de fim de semana. NAV bruto de
funding/custos salvo a linha de giro/custo em grade
maker 1,5 bps/lado (nenhuma venue cotada, M4). Piso
zero; liquidacao C1 nao modelada alem do zero do NAV
bruto. Sem deploy, sem dinheiro real.
"""
import csv
import math
import os
import random
import statistics

S = 90_000.0
DAYS = 90
PATHS = 2_000
MAKER_BPS = 1.5
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def run(returns, lam_fn, start=S):
    """(NAV final, giro total, disparos lambda=1, dias)."""
    nav, delta, turnover, fires = start, -start, 0.0, 0
    for r in returns:
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover, fires, len(returns)
        delta_pre = delta * (1.0 + r)
        beta_pre = -delta_pre / nav_new
        lam = lam_fn(r, beta_pre)
        if lam >= 1.0:
            fires += 1
        trade = lam * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new
    return nav, turnover, fires, len(returns)


FULL = lambda r, b: 1.0                              # noqa: E731
HALF = lambda r, b: 0.5                              # noqa: E731
CATRACA = lambda r, b: 1.0 if r > 0 else 0.5         # noqa: E731
BETA110 = lambda r, b: 1.0 if b >= 1.10 else 0.5     # noqa: E731
BETA125 = lambda r, b: 1.0 if b >= 1.25 else 0.5     # noqa: E731
BETA150 = lambda r, b: 1.0 if b >= 1.50 else 0.5     # noqa: E731
NEVER = lambda r, b: 1.0 if b >= 1e9 else 0.5        # noqa: E731

RULES = [("FULL", FULL), ("HALF", HALF), ("CATRACA", CATRACA),
         ("BETA110", BETA110), ("BETA125", BETA125),
         ("BETA150", BETA150)]
REGIMES = [("NEUTRO", 0.0, 0.035), ("ALTA", 0.003, 0.035),
           ("QUEDA", -0.003, 0.035), ("VOLALTA", 0.0, 0.07)]

# Sanidade: reproduz os caminhos a mao da T92 e a
# identidade limiar-infinito == lambda=0,5.
ROUNDTRIP = [0.10, -1.0 / 11.0] * 15
nav_catraca = run(ROUNDTRIP, CATRACA)[0]
assert abs(nav_catraca - 77_758.34) < 0.01, nav_catraca
assert run(ROUNDTRIP, NEVER)[0] == run(ROUNDTRIP, HALF)[0]
assert abs(run([-0.50, 1.00], CATRACA)[0] - 45_000.0) < 0.01
add("T93-S1", "sanidade lateral catraca (T92) US$",
    nav_catraca, nav_catraca / S - 1.0)

for regime, mu, sigma in REGIMES:
    rng = random.Random(93)
    paths = [[math.exp(rng.gauss(mu - sigma * sigma / 2.0, sigma)) - 1.0
              for _ in range(DAYS)] for _ in range(PATHS)]
    results = {}
    for name, fn in RULES:
        navs, turns, fires = [], [], 0
        for p in paths:
            nav, turn, f, _ = run(p, fn)
            navs.append(nav)
            turns.append(turn)
            fires += f
        results[name] = (navs, turns, fires)
    base_navs, base_turns, _ = results["FULL"]
    for name, _fn in RULES:
        navs, turns, fires = results[name]
        med = statistics.median(navs)
        beat = sum(1 for a, b in zip(navs, base_navs, strict=True)
                   if a > b) / PATHS
        turn_med = statistics.median(turns)
        add(f"T93-{regime}-{name}",
            f"{regime} 90d mediana NAV {name} US$ "
            f"(extra=vence lambda=1)",
            med, beat)
        add(f"T93-{regime}-{name}T",
            f"{regime} 90d giro mediano {name} US$ "
            f"(extra=fracao do giro lambda=1)",
            turn_med, turn_med / statistics.median(base_turns))
        add(f"T93-{regime}-{name}F",
            f"{regime} disparos lambda=1 {name} "
            f"(extra=fracao dos dias)",
            float(fires), fires / (PATHS * DAYS))
    # Economia de custo da catraca e do lambda=0,5 no
    # regime, em grade maker, sobre o giro mediano.
    for name in ("HALF", "CATRACA"):
        saved_turn = (statistics.median(base_turns)
                      - statistics.median(results[name][1]))
        add(f"T93-{regime}-{name}C",
            f"{regime} economia maker 90d {name} US$ "
            f"(extra=% do NAV inicial)",
            saved_turn * MAKER_BPS / 10_000.0,
            saved_turn * MAKER_BPS / 10_000.0 / S)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t93_lambda_misto.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<22} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (T92 reproduzida; limiar infinito "
      "== lambda=0,5).")

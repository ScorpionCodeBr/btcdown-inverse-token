#!/usr/bin/env python3
"""Tese 94 -- lambda sob autocorrelacao: o sinal decide.

A T93 mediu lambda parcial/catraca sob retornos iid e
deixou a ressalva explicita: sem autocorrelacao. Esta
tese roda as regras da T91/T92 sobre 2.000 caminhos
sinteticos de 90 dias por regime (semente fixa 94) com
log-retornos AR(1): x_t = phi*x_{t-1} + inovacao, com
sigma incondicional fixo (3,5%/dia; grade de 7%/dia
para phi em {-0,4; 0; +0,4}) e phi em
{-0,4; -0,2; 0; +0,2; +0,4}. Regras: lambda em
{0; 0,25; 0,5; 0,75; 1} e a catraca da T92 (lambda=1
apos alta, 0,5 apos queda). lambda=0 e a fronteira
sem reset (quantidade fixa), nao um produto.

Resultado central: lambda e aposta de autocorrelacao,
nao parametro de qualidade. Com phi=0 as medianas sao
quase iguais (replica a T93). Com phi<0 (reversao) a
mediana cai monotonicamente com lambda -- a phi=-0,4
e sigma 3,5%, lambda=0,25 entrega mediana bem acima
do lambda=1 e a catraca vence o lambda=1 em quase
todos os caminhos. Com phi>0 (momentum) o sinal
inverte: a mediana sobe monotonicamente com lambda,
o lambda=1 e o melhor da grade e a catraca quase
nunca o vence. Nao ha lambda interior otimo na grade:
o otimo e de canto e o canto troca com o sinal de
phi. Logo, lambda parcial so se justifica com phi
negativo medido em serie real (M9); sem essa medicao,
o reset cheio segue sendo a definicao honesta do -1x.

Caminhos sinteticos AR(1) gaussianos com semente fixa,
sem serie real (M9): phi/sigma sao grade, nao
estimativa; sem cauda gorda, agrupamento de
volatilidade nem gap. NAV bruto de funding/custos,
piso zero; liquidacao C1 nao modelada alem do zero
do NAV bruto. Sem deploy, sem dinheiro real.
"""
import csv
import math
import os
import random
import statistics

S = 90_000.0
DAYS = 90
PATHS = 2_000
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def run(returns, lam_fn, start=S):
    """(NAV final, giro total)."""
    nav, delta, turnover = start, -start, 0.0
    for r in returns:
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover
        delta_pre = delta * (1.0 + r)
        beta_pre = -delta_pre / nav_new
        lam = lam_fn(r, beta_pre)
        trade = lam * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new
    return nav, turnover


def const(lam):
    return lambda r, b: lam


CATRACA = lambda r, b: 1.0 if r > 0 else 0.5         # noqa: E731
RULES = [("L0", const(0.0)), ("L025", const(0.25)),
         ("L05", const(0.5)), ("L075", const(0.75)),
         ("L1", const(1.0)), ("CATRACA", CATRACA)]
REGIMES = [("PHIm04", -0.4, 0.035), ("PHIm02", -0.2, 0.035),
           ("PHI0", 0.0, 0.035), ("PHIp02", 0.2, 0.035),
           ("PHIp04", 0.4, 0.035), ("PHIm04V", -0.4, 0.07),
           ("PHI0V", 0.0, 0.07), ("PHIp04V", 0.4, 0.07)]

# Sanidade: reproduz a catraca da T92 no lateral a mao
# e a fronteira lambda=0 no crash+recuperacao.
ROUNDTRIP = [0.10, -1.0 / 11.0] * 15
nav_catraca = run(ROUNDTRIP, CATRACA)[0]
assert abs(nav_catraca - 77_758.34) < 0.01, nav_catraca
assert abs(run([-0.50, 1.00], const(0.0))[0] - 90_000.0) < 0.01
assert abs(run([-0.50, 1.00], const(1.0))[0]) < 0.01
add("T94-S1", "sanidade lateral catraca (T92) US$",
    nav_catraca, nav_catraca / S - 1.0)

for regime, phi, sigma in REGIMES:
    rng = random.Random(94)
    innov = sigma * math.sqrt(1.0 - phi * phi)
    paths, log_paths = [], []
    for _ in range(PATHS):
        x = rng.gauss(0.0, sigma)
        xs = []
        for i in range(DAYS):
            if i:
                x = phi * x + rng.gauss(0.0, innov)
            xs.append(x)
        log_paths.append(xs)
        paths.append([math.exp(x - sigma * sigma / 2.0) - 1.0
                      for x in xs])
    # Autocorrelacao amostral de lag 1 (dentro dos
    # caminhos), para conferir o gerador.
    num = den = 0.0
    for xs in log_paths:
        m = statistics.mean(xs)
        num += sum((xs[i] - m) * (xs[i - 1] - m)
                   for i in range(1, DAYS))
        den += sum((v - m) ** 2 for v in xs)
    ac1 = num / den
    assert abs(ac1 - phi) < 0.04, (regime, ac1, phi)
    add(f"T94-{regime}-AC1",
        f"{regime} autocorrelacao lag1 amostral "
        f"(extra=phi da grade)", ac1, phi)
    results = {}
    for name, fn in RULES:
        navs, turns = [], []
        for p in paths:
            nav, turn = run(p, fn)
            navs.append(nav)
            turns.append(turn)
        results[name] = (navs, turns)
    base_navs, base_turns = results["L1"]
    base_turn_med = statistics.median(base_turns)
    for name, _fn in RULES:
        navs, turns = results[name]
        med = statistics.median(navs)
        beat = sum(1 for a, b in zip(navs, base_navs, strict=True)
                   if a > b) / PATHS
        zeros = sum(1 for a in navs if a == 0.0) / PATHS
        turn_med = statistics.median(turns)
        add(f"T94-{regime}-{name}",
            f"{regime} 90d mediana NAV {name} US$ "
            f"(extra=vence lambda=1)", med, beat)
        add(f"T94-{regime}-{name}P10",
            f"{regime} 90d p10 NAV {name} US$ "
            f"(extra=fracao de caminhos zerados)",
            sorted(navs)[PATHS // 10], zeros)
        add(f"T94-{regime}-{name}T",
            f"{regime} 90d giro mediano {name} US$ "
            f"(extra=fracao do giro lambda=1)",
            turn_med, turn_med / base_turn_med if base_turn_med else 0.0)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t94_lambda_autocorrelacao.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<24} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (T92 reproduzida; autocorrelacao "
      "amostral confere com phi).")

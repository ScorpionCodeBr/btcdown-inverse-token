#!/usr/bin/env python3
"""Tese 73 -- Tamanho da posicao: a fracao de Kelly do DOWN.

A T72 precificou o DOWN como venda de variancia para quem esta
100% dentro. Nenhum documento pergunta quanto DOWN faz sentido
segurar: a posicao e uma fracao w do capital (resto em caixa),
rebalanceada para w constante, e a pergunta e qual w maximiza o
crescimento log (Kelly) -- e o que acontece com w=1 fora dele.

Modelo (bruto, Taylor de 2a ordem, grades da T72): retorno log
diario do BTC com media mu e variancia sigma^2; funding f sobre
o nocional do short 2x rende 2f sobre o NAV. O retorno simples
esperado do DOWN por dia e

    a = -mu - sigma^2/2 + 2f        (deriva aritmetica)
    Var(retorno simples) ~= sigma^2

Crescimento log de uma fracao constante w:

    g(w) = w*a - (w^2 * sigma^2)/2
    w*   = a / sigma^2              (Kelly, truncado em [0, 1])

Conferencia: g(1) = -mu - sigma^2 + 2f, exatamente o
E[log fator] da T72. Meio-Kelly captura 75% de g(w*) com
metade da volatilidade da posicao.

Grades ilustrativas de mu/sigma/funding (baseline +3 bps/dia e
a ordem de +1,5 bps/dia da T72). Sem serie real (M9), sem
deploy, sem dinheiro real. Numeros de grade, nao previsao --
e mu e justamente o parametro que ninguem conhece (ver a
sensibilidade dw*/dmu = -1/sigma^2 na secao D).
"""
import csv
import math
import os

NAV0 = 90_000.0
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def kelly(mu_bps, sigma, f_bps):
    """(a_bps/dia, w* truncado, g(w*) bps/dia, g(1) bps/dia)."""
    a = -mu_bps / 10_000 - sigma ** 2 / 2 + 2 * f_bps / 10_000
    w_raw = a / sigma ** 2
    w = min(1.0, max(0.0, w_raw))
    g_star = w * a - w ** 2 * sigma ** 2 / 2
    g_full = a - sigma ** 2 / 2
    return a * 10_000, w, g_star * 10_000, g_full * 10_000, w_raw


# A -- grade central mu=0: w* nas combinacoes sigma x funding
for i, (s, f) in enumerate([(0.02, 3.0), (0.02, 1.5), (0.03, 3.0),
                            (0.03, 1.5), (0.04, 3.0), (0.02, 0.0)], 1):
    a, w, g, g1, _ = kelly(0.0, s, f)
    add(f"T73-A{i}", f"mu=0 sigma={s:.0%} f=+{f}bps: w* Kelly (extra=g(w*) bps/dia)",
        w, g)
    add(f"T73-A{i}b", f"mu=0 sigma={s:.0%} f=+{f}bps: g(1) bps/dia (extra=a bps/dia)",
        g1, a)

# B -- crescimento anual: w* contra w=1 sobre US$ 90.000 (mu=0)
for i, (s, f) in enumerate([(0.02, 3.0), (0.03, 3.0), (0.02, 1.5)], 1):
    _, w, g, g1, _ = kelly(0.0, s, f)
    nav_star = NAV0 * math.exp(365 * g / 10_000)
    nav_full = NAV0 * math.exp(365 * g1 / 10_000)
    add(f"T73-B{i}", f"sigma={s:.0%} f=+{f}bps: NAV 365d em w*={w:.3f} US$ (extra=retorno)",
        nav_star, nav_star / NAV0 - 1)
    add(f"T73-B{i}b", f"sigma={s:.0%} f=+{f}bps: NAV 365d em w=1 US$ (extra=retorno)",
        nav_full, nav_full / NAV0 - 1)
    # meio-Kelly: 75% do crescimento maximo, metade da vol
    g_half = (w / 2) * (g1 + s ** 2 / 2 * 10_000) / 10_000 \
        - (w / 2) ** 2 * s ** 2 / 2
    add(f"T73-B{i}c", f"sigma={s:.0%} f=+{f}bps: g(meio-Kelly)/g(w*) (extra=vol posicao/dia)",
        g_half / (g / 10_000) if g else 0.0, w / 2 * s)

# C -- visao bearish: mu negativo (BTC caindo em mediana) libera w*
for i, (mu, s, f) in enumerate([(-2.0, 0.03, 1.5), (-5.0, 0.03, 1.5),
                                (-5.0, 0.02, 1.5), (2.0, 0.02, 3.0)], 1):
    a, w, g, g1, _ = kelly(mu, s, f)
    add(f"T73-C{i}", f"mu={mu:+.0f}bps/dia sigma={s:.0%} f=+{f}bps: w* (extra=g(w*) bps/dia)",
        w, g)

# D -- o preco de nao conhecer mu: dw*/dmu = -1/sigma^2
for i, s in enumerate([0.02, 0.03], 1):
    dw_per_bp = (1 / 10_000) / s ** 2   # mudanca de w* por 1 bp/dia de mu
    add(f"T73-D{i}", f"sigma={s:.0%}: erro de 1bp/dia em mu move w* de (extra=erro p/ zerar w* da grade A)",
        dw_per_bp, 0.0)
# erro de mu que zera o w* central (sigma=3%, f=3: a=1,5 bps)
add("T73-D3", "sigma=3% f=+3bps: mu que zera w* bps/dia (extra=a em mu=0 bps/dia)",
    kelly(0.0, 0.03, 3.0)[0], kelly(0.0, 0.03, 3.0)[0])

# E -- custo de manter w constante: turnover diario esperado
# E|dw| ~= w(1-w) sigma sqrt(2/pi); taxa de 10 bps sobre o giro
for i, (w, s) in enumerate([(1 / 6, 0.03), (0.25, 0.02), (0.5, 0.03)], 1):
    turnover = w * (1 - w) * s * math.sqrt(2 / math.pi)
    cost_bps = turnover * 10        # 10 bps sobre a fracao girada, em bps do capital
    add(f"T73-E{i}", f"w={w:.3f} sigma={s:.0%}: giro/dia frac capital (extra=custo bps/dia a 10bps)",
        turnover, cost_bps)

# F -- probabilidade de lucro da posicao cheia (mu=0, sem funding):
# log fator ~ Normal(-sigma^2 T, sigma^2 T) => P = Phi(-sigma sqrt(T))
def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))

for i, (s, t) in enumerate([(0.02, 30), (0.02, 365), (0.03, 365)], 1):
    add(f"T73-F{i}", f"w=1 mu=0 f=0 sigma={s:.0%} T={t}d: P(lucro) (extra=mediana do fator)",
        phi(-s * math.sqrt(t)), math.exp(-s ** 2 * t))

# self-checks
# g(1) reproduz a T72: sigma=3% f=+3bps mu=0 -> -10,37%/ano
_, _, _, g1, _ = kelly(0.0, 0.03, 3.0)
assert abs(math.exp(365 * g1 / 10_000) - 1 - (-0.1037)) < 1e-3, g1
# sigma=2% f=+3bps: w*=1 exato e +7,57%/ano (T72)
a, w, g, g1, w_raw = kelly(0.0, 0.02, 3.0)
assert abs(w_raw - 1.0) < 1e-9 and abs(math.exp(365 * g / 10_000) - 1 - 0.0757) < 1e-3
# sem funding e mu=0, w* bruto e -0,5 em qualquer sigma: Kelly manda zero
for s in (0.02, 0.03, 0.04):
    assert abs(kelly(0.0, s, 0.0)[4] - (-0.5)) < 1e-9
# meio-Kelly = 75% do crescimento maximo
_, w, g, _, _ = kelly(0.0, 0.03, 3.0)
a_frac = kelly(0.0, 0.03, 3.0)[0] / 10_000
g_half = (w / 2) * a_frac - (w / 2) ** 2 * 0.03 ** 2 / 2
assert abs(g_half / (g / 10_000) - 0.75) < 1e-9

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t73_kelly.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao", "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)

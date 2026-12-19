#!/usr/bin/env python3
"""Tese 95 -- lambda adaptativo: da para estimar phi a tempo?

A T94 concluiu que lambda parcial so paga com phi
negativo medido (M9) e que o canto otimo troca com o
sinal de phi. Esta tese pergunta se o sinal da para
medir em tempo real: regra adaptativa que estima a
autocorrelacao lag-1 dos ultimos W dias (W em
{30, 60, 90}) e usa lambda=0,25 quando phi estimado
< 0 (variante com limiar: < -0,15), lambda=1 caso
contrario. Regimes AR(1) sigma=3,5%/dia, 2.000
caminhos de 90 dias (semente 95), com 90 dias de
historico pre-caminho so para o estimador: phi fixo
em {-0,4; 0; +0,4} e regime com troca de sinal no
dia 45 (-0,4 -> +0,4 e +0,4 -> -0,4). Comparacao:
lambda=1, lambda=0,25 fixo, catraca (T92) e oraculo
(conhece o phi verdadeiro do dia: 0,25 se phi<0,
senao 1) -- o teto do que estimar perfeito valeria.

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma sao grade, nao
estimativa; troca de regime e um degrau unico no
dia 45, sem cauda gorda nem agrupamento de
volatilidade. NAV bruto de funding/custos, piso
zero; liquidacao C1 nao modelada alem do zero do
NAV bruto. Sem deploy, sem dinheiro real.
"""
import csv
import math
import os
import random
import statistics

S = 90_000.0
DAYS = 90
WARM = 90
PATHS = 2_000
SIGMA = 0.035
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def phi_hat(xs):
    """Autocorrelacao lag-1 amostral da janela."""
    m = statistics.mean(xs)
    den = sum((v - m) ** 2 for v in xs)
    if den == 0:
        return 0.0
    num = sum((xs[i] - m) * (xs[i - 1] - m)
              for i in range(1, len(xs)))
    return num / den


def run(log_rets, history, phis, rule):
    """(NAV final, giro, dias com lambda=0,25, acertos de sinal).

    rule: ('fixo', lam) | ('catraca',) | ('oraculo',) |
          ('adapt', W, limiar)
    phis: phi verdadeiro de cada dia (so o oraculo e a
    contagem de acertos leem).
    """
    nav, delta, turnover = S, -S, 0.0
    on_days = hits = 0
    seen = list(history) + list(log_rets)
    # Somos prefixadas p/ phi_hat da janela em O(1):
    # mesma formula de phi_hat(), sem varrer a janela.
    ps = [0.0]
    pq = [0.0]
    pc = [0.0]  # pc[i] = soma de seen[j]*seen[j-1], j < i
    for i, v in enumerate(seen):
        ps.append(ps[-1] + v)
        pq.append(pq[-1] + v * v)
        pc.append(pc[-1] + (v * seen[i - 1] if i else 0.0))

    def hat(end, w):
        """phi_hat de seen[end-w:end] via somas prefixadas."""
        a, b, n = end - w, end, w
        m = (ps[b] - ps[a]) / n
        den = (pq[b] - pq[a]) - n * m * m
        if den == 0:
            return 0.0
        cross = pc[b] - pc[a + 1]
        num = (cross - m * ((ps[b] - ps[a + 1])
                            + (ps[b - 1] - ps[a]))
               + (n - 1) * m * m)
        return num / den

    for t, x in enumerate(log_rets):
        r = math.exp(x - SIGMA * SIGMA / 2.0) - 1.0
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover, on_days, hits
        delta_pre = delta * (1.0 + r)
        if rule[0] == "fixo":
            lam = rule[1]
        elif rule[0] == "catraca":
            lam = 1.0 if r > 0 else 0.5
        elif rule[0] == "oraculo":
            lam = 0.25 if phis[t] < 0 else 1.0
        else:  # adapt
            _, w, limiar = rule
            h = hat(WARM + t + 1, w)
            if t == 0:  # somas prefixadas == formula direta
                assert abs(h - phi_hat(
                    seen[WARM + 1 - w:WARM + 1])) < 1e-9
            lam = 0.25 if h < limiar else 1.0
        if lam == 0.25:
            on_days += 1
        if (lam == 0.25) == (phis[t] < 0):
            hits += 1
        trade = lam * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new
    return nav, turnover, on_days, hits


RULES = [("L1", ("fixo", 1.0)), ("L025", ("fixo", 0.25)),
         ("CATRACA", ("catraca",)), ("ORACULO", ("oraculo",)),
         ("ADAPT30", ("adapt", 30, 0.0)),
         ("ADAPT60", ("adapt", 60, 0.0)),
         ("ADAPT90", ("adapt", 90, 0.0)),
         ("ADAPT60T", ("adapt", 60, -0.15))]
# (nome, phi dos dias 0-44, phi dos dias 45-89)
REGIMES = [("PHIm04", -0.4, -0.4), ("PHI0", 0.0, 0.0),
           ("PHIp04", 0.4, 0.4), ("TROCAmp", -0.4, 0.4),
           ("TROCApm", 0.4, -0.4)]

# Sanidade: phi_hat de serie alternada e bem negativo;
# oraculo com phi<0 fixo e identico ao lambda=0,25 fixo.
assert phi_hat([0.03, -0.03] * 30) < -0.9
assert phi_hat([0.03] * 30 + [-0.03] * 30) > 0.9
_rng = random.Random(95)
_xs = [_rng.gauss(0.0, SIGMA) for _ in range(DAYS)]
_hist = [_rng.gauss(0.0, SIGMA) for _ in range(WARM)]
assert run(_xs, _hist, [-0.4] * DAYS, ("oraculo",))[0] == \
    run(_xs, _hist, [-0.4] * DAYS, ("fixo", 0.25))[0]
assert run(_xs, _hist, [0.4] * DAYS, ("oraculo",))[0] == \
    run(_xs, _hist, [0.4] * DAYS, ("fixo", 1.0))[0]
add("T95-S1", "sanidade phi_hat serie alternada (extra=limiar 0)",
    phi_hat([0.03, -0.03] * 30), 0.0)

for regime, phi_a, phi_b in REGIMES:
    rng = random.Random(95)
    paths = []
    for _ in range(PATHS):
        # Historico no phi inicial; caminho troca no dia 45.
        x = rng.gauss(0.0, SIGMA)
        hist = []
        innov_a = SIGMA * math.sqrt(1.0 - phi_a * phi_a)
        for i in range(WARM):
            if i:
                x = phi_a * x + rng.gauss(0.0, innov_a)
            hist.append(x)
        xs, phis = [], []
        for t in range(DAYS):
            phi = phi_a if t < DAYS // 2 else phi_b
            innov = SIGMA * math.sqrt(1.0 - phi * phi)
            x = phi * x + rng.gauss(0.0, innov)
            xs.append(x)
            phis.append(phi)
        paths.append((xs, hist, phis))
    results = {}
    for name, rule in RULES:
        navs, turns, ons, hits = [], [], [], []
        for xs, hist, phis in paths:
            nav, turn, on, hit = run(xs, hist, phis, rule)
            navs.append(nav)
            turns.append(turn)
            ons.append(on / DAYS)
            hits.append(hit / DAYS)
        results[name] = (navs, turns, ons, hits)
    base_navs = results["L1"][0]
    oracle_med = statistics.median(results["ORACULO"][0])
    for name, _rule in RULES:
        navs, turns, ons, hits = results[name]
        med = statistics.median(navs)
        beat = sum(1 for a, b in zip(navs, base_navs, strict=True)
                   if a > b) / PATHS
        add(f"T95-{regime}-{name}",
            f"{regime} 90d mediana NAV {name} US$ "
            f"(extra=vence lambda=1)", med, beat)
        add(f"T95-{regime}-{name}ON",
            f"{regime} fracao de dias lambda=0,25 {name} "
            f"(extra=acerto de sinal vs phi)", 
            statistics.median(ons), statistics.median(hits))
        add(f"T95-{regime}-{name}T",
            f"{regime} 90d giro mediano {name} US$ "
            f"(extra=mediana / mediana oraculo)",
            statistics.median(turns),
            med / oracle_med if oracle_med else 0.0)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t95_lambda_adaptativo.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<24} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (phi_hat alternado; oraculo = fixo "
      "nos regimes de phi constante).")

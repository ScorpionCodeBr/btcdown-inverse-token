#!/usr/bin/env python3
"""Tese 98 -- rampa fina e janela 60.

A T97 mediu rampas de largura 0,10/0,15/0,20 com
janela 30 e ressalvou explicitamente: sem varredura
fina nem janela 60. Esta tese testa larguras finas
0,05/0,075 (janela 30) e a rampa 0,10/0,15 com
janela 60, contra lambda=1, binario janela 30/60,
rampa 0,10 janela 30 (referencia da T97) e oraculo.
Regimes AR(1) sigma=3,5%/dia, 2.000 caminhos de
90 dias (semente 98), historico previo de 90 dias:
phi fixo em {-0,4; -0,1; 0; +0,1; +0,4} e troca de
sinal no dia 45 nos dois sentidos.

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


def lam_continuo(h, k):
    return min(1.0, max(0.25, 1.0 + k * h))


def lam_rampa(h, largura):
    if h <= -largura:
        return 0.25
    if h >= 0.0:
        return 1.0
    return 1.0 + 0.75 * h / largura


def run(log_rets, history, phis, rule):
    """(NAV final, giro, lambda medio, fracao lambda<0,99).

    rule: ('fixo', lam) | ('oraculo',) | ('bin', W) |
          ('cont', W, k) | ('rampa', W, largura) |
          ('degrau', W, limiar)
    """
    nav, delta, turnover = S, -S, 0.0
    lam_sum = low_days = 0.0
    seen = list(history) + list(log_rets)
    ps = [0.0]
    pq = [0.0]
    pc = [0.0]
    for i, v in enumerate(seen):
        ps.append(ps[-1] + v)
        pq.append(pq[-1] + v * v)
        pc.append(pc[-1] + (v * seen[i - 1] if i else 0.0))

    def hat(end, w):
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
            return 0.0, turnover, lam_sum / DAYS, low_days / DAYS
        delta_pre = delta * (1.0 + r)
        if rule[0] == "fixo":
            lam = rule[1]
        elif rule[0] == "oraculo":
            lam = 0.25 if phis[t] < 0 else 1.0
        elif rule[0] == "bin":
            h = hat(WARM + t + 1, rule[1])
            if t == 0:
                assert abs(h - phi_hat(
                    seen[WARM + 1 - rule[1]:WARM + 1])) < 1e-9
            lam = 0.25 if h < 0 else 1.0
        elif rule[0] == "cont":
            lam = lam_continuo(hat(WARM + t + 1, rule[1]), rule[2])
        elif rule[0] == "rampa":
            lam = lam_rampa(hat(WARM + t + 1, rule[1]), rule[2])
        else:  # degrau
            lam = 0.25 if hat(WARM + t + 1, rule[1]) < rule[2] else 1.0
        lam_sum += lam
        if lam < 0.99:
            low_days += 1
        trade = lam * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new
    return nav, turnover, lam_sum / DAYS, low_days / DAYS


RULES = [("L1", ("fixo", 1.0)), ("ORACULO", ("oraculo",)),
         ("BIN30", ("bin", 30)),
         ("BIN60", ("bin", 60)),
         ("RAMPA05", ("rampa", 30, 0.05)),
         ("RAMPA075", ("rampa", 30, 0.075)),
         ("RAMPA10", ("rampa", 30, 0.10)),
         ("RAMPA10W60", ("rampa", 60, 0.10)),
         ("RAMPA15W60", ("rampa", 60, 0.15))]
REGIMES = [("PHIm04", -0.4, -0.4), ("PHIm01", -0.1, -0.1),
           ("PHI0", 0.0, 0.0), ("PHIp01", 0.1, 0.1),
           ("PHIp04", 0.4, 0.4), ("TROCAmp", -0.4, 0.4),
           ("TROCApm", 0.4, -0.4)]

# Sanidade: mapas nos pontos da grade; oraculo
# com phi<0 fixo e identico ao lambda=0,25 fixo.
assert lam_continuo(-0.4, 1.875) == 0.25
assert lam_continuo(0.0, 1.875) == 1.0
assert lam_continuo(0.4, 1.875) == 1.0
assert abs(lam_continuo(-0.1, 1.875) - 0.8125) < 1e-12
assert lam_rampa(-0.15, 0.15) == 0.25
assert lam_rampa(-0.40, 0.15) == 0.25
assert lam_rampa(0.0, 0.15) == 1.0
assert abs(lam_rampa(-0.075, 0.15) - 0.625) < 1e-12
assert abs(lam_rampa(-0.10, 0.20) - 0.625) < 1e-12
assert lam_rampa(-0.05, 0.05) == 0.25
assert abs(lam_rampa(-0.025, 0.05) - 0.625) < 1e-12
assert abs(lam_rampa(-0.0375, 0.075) - 0.625) < 1e-12
_rng = random.Random(98)
_xs = [_rng.gauss(0.0, SIGMA) for _ in range(DAYS)]
_hist = [_rng.gauss(0.0, SIGMA) for _ in range(WARM)]
assert run(_xs, _hist, [-0.4] * DAYS, ("oraculo",))[0] == \
    run(_xs, _hist, [-0.4] * DAYS, ("fixo", 0.25))[0]
add("T98-S1", "sanidade rampa15 phi_hat=-0,075",
    lam_rampa(-0.075, 0.15), 0.625)

for regime, phi_a, phi_b in REGIMES:
    rng = random.Random(98)
    paths = []
    for _ in range(PATHS):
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
        navs, turns, lams, lows = [], [], [], []
        for xs, hist, phis in paths:
            nav, turn, lam_avg, low = run(xs, hist, phis, rule)
            navs.append(nav)
            turns.append(turn)
            lams.append(lam_avg)
            lows.append(low)
        results[name] = (navs, turns, lams, lows)
    base_med = statistics.median(results["L1"][0])
    oracle_med = statistics.median(results["ORACULO"][0])
    for name, _rule in RULES:
        navs, turns, lams, lows = results[name]
        med = statistics.median(navs)
        beat = sum(1 for a, b in zip(navs, results["L1"][0], strict=True)
                   if a > b) / PATHS
        captura = ((med - base_med) / (oracle_med - base_med)
                   if abs(oracle_med - base_med) > 1e-9 else 0.0)
        add(f"T98-{regime}-{name}",
            f"{regime} 90d mediana NAV {name} US$ "
            f"(extra=vence lambda=1)", med, beat)
        add(f"T98-{regime}-{name}L",
            f"{regime} lambda medio {name} "
            f"(extra=fracao dias lambda<0,99)",
            statistics.median(lams), statistics.median(lows))
        add(f"T98-{regime}-{name}T",
            f"{regime} 90d giro mediano {name} US$ "
            f"(extra=captura do ganho do oraculo)",
            statistics.median(turns), captura)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t98_rampa_janela.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<24} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (mapas; oraculo = fixo "
      "nos regimes de phi constante).")

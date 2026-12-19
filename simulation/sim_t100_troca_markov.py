"""Tese 100 -- troca de regime aleatoria (Markov).

A T99 mediu trocas periodicas deterministicas
(15/30 dias) e ressalvou que isso nao e processo
aleatorio: no mundo real a duracao de cada regime
varia, com regimes curtos e longos misturados.
Esta tese troca o relogio por uma cadeia de Markov
de dois estados, phi em {-0,4; +0,4}, com
probabilidade diaria de troca p = 1/D para duracao
media D em {15; 30; 60; 120} dias (duracoes
geometricas). Regras: lambda=1, oraculo, rampa
0,10 janela 30/60 e janela dupla da T99.
2.000 caminhos AR(1) de 90 dias por D (semente
100, sigma 3,5%/dia, historico previo de 90 dias
gerado pelo mesmo processo, estado inicial 50/50).

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma/D sao grade,
nao estimativa; Markov simetrico de dois estados
e o processo aleatorio mais simples, nao o real.
NAV bruto de funding/custos, piso zero;
liquidacao C1 nao modelada alem do zero do NAV
bruto. Sem deploy, sem dinheiro real.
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
    m = statistics.mean(xs)
    den = sum((v - m) ** 2 for v in xs)
    if den == 0:
        return 0.0
    num = sum((xs[i] - m) * (xs[i - 1] - m)
              for i in range(1, len(xs)))
    return num / den


def lam_rampa(h, largura=0.10):
    if h <= -largura:
        return 0.25
    if h >= 0.0:
        return 1.0
    return 1.0 + 0.75 * h / largura


def run(log_rets, history, phis, rule):
    nav, delta, turnover = S, -S, 0.0
    lam_sum = low_days = 0.0
    seen = list(history) + list(log_rets)
    ps, pq, pc = [0.0], [0.0], [0.0]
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
        elif rule[0] == "rampa":
            h = hat(WARM + t + 1, rule[1])
            if t == 0:
                assert abs(h - phi_hat(
                    seen[WARM + 1 - rule[1]:WARM + 1])) < 1e-9
            lam = lam_rampa(h)
        else:  # dupla
            h30 = hat(WARM + t + 1, 30)
            h60 = hat(WARM + t + 1, 60)
            h = h30 if (h30 < 0) != (h60 < 0) else h60
            lam = lam_rampa(h)
        lam_sum += lam
        if lam < 0.99:
            low_days += 1
        trade = lam * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new
    return nav, turnover, lam_sum / DAYS, low_days / DAYS


RULES = [("L1", ("fixo", 1.0)), ("ORACULO", ("oraculo",)),
         ("RAMPA30", ("rampa", 30)), ("RAMPA60", ("rampa", 60)),
         ("DUPLA", ("dupla",))]
DURACOES = [15, 30, 60, 120]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
_rng = random.Random(100)
_xs = [_rng.gauss(0.0, SIGMA) for _ in range(DAYS)]
_hist = [_rng.gauss(0.0, SIGMA) for _ in range(WARM)]
assert run(_xs, _hist, [-0.4] * DAYS, ("oraculo",))[0] == \
    run(_xs, _hist, [-0.4] * DAYS, ("fixo", 0.25))[0]
add("T100-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)

for dur in DURACOES:
    p = 1.0 / dur
    rng = random.Random(100)
    paths, switches, neg_frac = [], [], []
    for _ in range(PATHS):
        phi = -0.4 if rng.random() < 0.5 else 0.4
        x = rng.gauss(0.0, SIGMA)
        hist = []
        for i in range(WARM):
            if i and rng.random() < p:
                phi = -phi
            innov = SIGMA * math.sqrt(1.0 - phi * phi)
            x = phi * x + rng.gauss(0.0, innov) if i else x
            hist.append(x)
        xs, phis, n_switch = [], [], 0
        for t in range(DAYS):
            if rng.random() < p:
                phi = -phi
                n_switch += 1
            innov = SIGMA * math.sqrt(1.0 - phi * phi)
            x = phi * x + rng.gauss(0.0, innov)
            xs.append(x)
            phis.append(phi)
        paths.append((xs, hist, phis))
        switches.append(n_switch)
        neg_frac.append(sum(1 for v in phis if v < 0) / DAYS)
    add(f"T100-D{dur}-TROCAS",
        f"D={dur}d trocas medianas em 90d "
        f"(extra=fracao mediana de dias phi<0)",
        statistics.median(switches), statistics.median(neg_frac))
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
        add(f"T100-D{dur}-{name}",
            f"D={dur}d 90d mediana NAV {name} US$ "
            f"(extra=vence lambda=1)", med, beat)
        add(f"T100-D{dur}-{name}L",
            f"D={dur}d lambda medio {name} "
            f"(extra=fracao dias lambda<0,99)",
            statistics.median(lams), statistics.median(lows))
        add(f"T100-D{dur}-{name}T",
            f"D={dur}d 90d giro mediano {name} US$ "
            f"(extra=captura do ganho do oraculo)",
            statistics.median(turns), captura)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t100_troca_markov.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<24} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (rampa; oraculo = fixo "
      "com phi constante).")

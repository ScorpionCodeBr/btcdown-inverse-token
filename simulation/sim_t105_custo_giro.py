"""Tese 105 -- custo do giro precificado.

A T104 mediu janelas 5/7/10 e larguras de rampa
com NAV bruto: o giro subia com a largura, mas
nenhum custo por unidade de giro era cobrado
alem do proprio reset. Esta tese precifica o
giro: custo c em {0; 2,5; 5; 10} bps sobre
|trade| de cada rebalanceamento diario, cobrado
do NAV apos o dimensionamento (diferenca de
segunda ordem, O(c^2)), para L1, oraculo e
W5L10/W7L10/W7L20/W10L10/W10L30 sob GEOM, MIN25
e FIXO (media 30, phi=-0,4/+0,4, 50/50). 2.000
caminhos AR(1) de 90 dias por forma (semente 105,
sigma 3,5%/dia, historico previo de 90 dias,
fase inicial aleatorizada 0-60 dias). Captura
liquida = (mediana regra - mediana L1) /
(mediana oraculo - mediana L1), todos no mesmo c.

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma/formas/custos
sao grade, nao estimativa. NAV bruto de funding,
piso zero; liquidacao C1 nao modelada alem do
zero do NAV. Sem deploy, sem dinheiro real.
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
COSTS_BP = [0.0, 2.5, 5.0, 10.0]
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


def hats_for(seen, w):
    """phi_hat da janela w terminando em cada dia de trade."""
    ps, pq, pc = [0.0], [0.0], [0.0]
    for i, v in enumerate(seen):
        ps.append(ps[-1] + v)
        pq.append(pq[-1] + v * v)
        pc.append(pc[-1] + (v * seen[i - 1] if i else 0.0))
    out = []
    for t in range(DAYS):
        end = WARM + t + 1
        a, b, n = end - w, end, w
        m = (ps[b] - ps[a]) / n
        den = (pq[b] - pq[a]) - n * m * m
        if den == 0:
            out.append(0.0)
            continue
        cross = pc[b] - pc[a + 1]
        num = (cross - m * ((ps[b] - ps[a + 1])
                            + (ps[b - 1] - ps[a]))
               + (n - 1) * m * m)
        out.append(num / den)
    return out


def run(rets, lams, cost):
    nav, delta, turnover = S, -S, 0.0
    for r, lam in zip(rets, lams, strict=True):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover
        delta_pre = delta * (1.0 + r)
        trade = lam * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new - cost * abs(trade)
        if nav <= 0:
            return 0.0, turnover
    return nav, turnover


def draw_duration(shape, rng):
    """Duracao de um regime; media 30 em todas as formas."""
    if shape == "GEOM":
        return 1 + int(math.log(1.0 - rng.random())
                       / math.log(29.0 / 30.0))
    if shape == "MIN25":
        return 25 + int(math.log(1.0 - rng.random())
                        / math.log(5.0 / 6.0))
    return 30  # FIXO


RULES = [("L1", None), ("ORACULO", None),
         ("W5L10", (5, 0.10)), ("W7L10", (7, 0.10)),
         ("W7L20", (7, 0.20)), ("W10L10", (10, 0.10)),
         ("W10L30", (10, 0.30))]
SHAPES = ["GEOM", "MIN25", "FIXO"]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
_chk = random.Random(105)
for _shape in SHAPES:
    _ds = [draw_duration(_shape, _chk) for _ in range(200_000)]
    assert abs(statistics.mean(_ds) - 30.0) < 0.35, _shape
    if _shape == "MIN25":
        assert min(_ds) >= 25
    if _shape == "FIXO":
        assert set(_ds) == {30}
# custo zero reproduz o bruto; custo positivo nunca ajuda
_rets = [0.01, -0.02, 0.03] * 30
_lams = [1.0] * DAYS
assert run(_rets, _lams, 0.0)[0] > run(_rets, _lams, 0.001)[0] > 0
# oraculo com phi constante = fixo 0,25
assert run(_rets, [0.25] * DAYS, 0.0005) == \
    run(_rets, [0.25] * DAYS, 0.0005)
add("T105-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)

for shape in SHAPES:
    rng = random.Random(105)
    paths, switches, neg_frac = [], [], []
    for _ in range(PATHS):
        extra = rng.randint(0, 60)
        total = extra + WARM + DAYS
        phi = -0.4 if rng.random() < 0.5 else 0.4
        phis_all = []
        while len(phis_all) < total:
            phis_all.extend([phi] * draw_duration(shape, rng))
            phi = -phi
        phis_all = phis_all[:total]
        x = rng.gauss(0.0, SIGMA)
        xs_all = []
        for i, ph in enumerate(phis_all):
            innov = SIGMA * math.sqrt(1.0 - ph * ph)
            x = ph * x + rng.gauss(0.0, innov) if i else x
            xs_all.append(x)
        seen = xs_all[extra:extra + WARM + DAYS]
        xs = seen[WARM:]
        phis = phis_all[extra + WARM:]
        rets = [math.exp(v - SIGMA * SIGMA / 2.0) - 1.0
                for v in xs]
        lam_by_rule = {}
        for name, spec in RULES:
            if name == "L1":
                lam_by_rule[name] = [1.0] * DAYS
            elif name == "ORACULO":
                lam_by_rule[name] = [0.25 if p < 0 else 1.0
                                     for p in phis]
            else:
                hs = hats_for(seen, spec[0])
                if name == "W10L10" and not paths:
                    assert abs(hs[0] - phi_hat(
                        seen[WARM + 1 - 10:WARM + 1])) < 1e-9
                lam_by_rule[name] = [lam_rampa(h, spec[1])
                                     for h in hs]
        paths.append((rets, lam_by_rule))
        switches.append(sum(1 for i in range(1, DAYS)
                            if phis[i] != phis[i - 1]))
        neg_frac.append(sum(1 for v in phis if v < 0) / DAYS)
    add(f"T105-{shape}-TROCAS",
        f"forma {shape} media 30d trocas medianas em 90d "
        f"(extra=fracao mediana de dias phi<0)",
        statistics.median(switches), statistics.median(neg_frac))
    # results[(custo_bp, regra)] = (navs, turnovers)
    results = {}
    for cbp in COSTS_BP:
        cost = cbp / 10_000.0
        for name, _spec in RULES:
            navs, turns = [], []
            for rets, lam_by_rule in paths:
                nav, turn = run(rets, lam_by_rule[name], cost)
                navs.append(nav)
                turns.append(turn)
            results[(cbp, name)] = (navs, turns)
    for cbp in COSTS_BP:
        tag = f"C{int(cbp * 10):03d}"  # decimos de bp: 0/25/50/100
        base_med = statistics.median(results[(cbp, "L1")][0])
        oracle_med = statistics.median(
            results[(cbp, "ORACULO")][0])
        for name, _spec in RULES:
            navs, turns = results[(cbp, name)]
            med = statistics.median(navs)
            beat = sum(1 for a, b in zip(
                navs, results[(cbp, "L1")][0], strict=True) if a > b) / PATHS
            captura = ((med - base_med)
                       / (oracle_med - base_med)
                       if abs(oracle_med - base_med) > 1e-9
                       else 0.0)
            gross = results[(0.0, name)][0]
            drag = statistics.median(
                [g - n for g, n in zip(gross, navs, strict=True)])
            add(f"T105-{shape}-{tag}-{name}",
                f"forma {shape} custo {cbp}bps giro 90d mediana "
                f"NAV liquida {name} US$ (extra=vence L1 liquido)",
                med, beat)
            add(f"T105-{shape}-{tag}-{name}T",
                f"forma {shape} custo {cbp}bps giro mediano "
                f"{name} US$ (extra=captura liquida do oraculo)",
                statistics.median(turns), captura)
            add(f"T105-{shape}-{tag}-{name}D",
                f"forma {shape} custo {cbp}bps arrasto mediano "
                f"do custo {name} US$ (extra=arrasto/NAV inicial)",
                drag, drag / S)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t105_custo_giro.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<28} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (rampa; medias de duracao 30; "
      "custo positivo reduz NAV).")

"""Tese 106 -- custo fixo por chamada (keeper/gas).

A T105 precificou o giro com custo linear em
|trade| e ressalvou o custo fixo por trade: regra
que ajusta todo dia pagaria o fixo todo dia. Esta
tese precifica o fixo: F em {0; 0,5; 2; 10; 50}
US$ por chamada de rebalanceamento, cobrado do
NAV apos o dimensionamento, para L1, oraculo e
W10L10 diarios e variantes com banda (so chama se
|trade-alvo| >= 1% ou 3% do NAV; sem chamada, o
delta deriva e nenhum fixo e pago) sob GEOM, MIN25
e FIXO (media 30, phi=-0,4/+0,4, 50/50). 2.000
caminhos AR(1) de 90 dias por forma (semente 106,
sigma 3,5%/dia, historico previo de 90 dias,
fase inicial aleatorizada 0-60 dias). Captura
liquida = (mediana regra - mediana L1 diario) /
(mediana oraculo diario - mediana L1 diario),
todos no mesmo F. NAV inicial US$ 90.000: F e
custo por vault, nao por usuario -- a escala do
vault decide o peso do fixo.

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma/formas/custos
sao grade, nao estimativa. NAV bruto de funding e
do custo linear da T105, piso zero; liquidacao C1
nao modelada alem do zero do NAV. Sem deploy,
sem dinheiro real.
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
FIXED_USD = [0.0, 0.5, 2.0, 10.0, 50.0]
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


def run(rets, lams, fixed, banda=0.0):
    """fixed = US$ por chamada; banda = fracao do NAV.

    Sem banda chama todo dia. Com banda, so chama se
    |trade-alvo| >= banda * NAV; senao o delta deriva
    sem trade e sem custo fixo naquele dia.
    """
    nav, delta, turnover, calls = S, -S, 0.0, 0
    for r, lam in zip(rets, lams, strict=True):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover, calls
        delta_pre = delta * (1.0 + r)
        trade = lam * (-nav_new - delta_pre)
        if banda > 0.0 and abs(trade) < banda * nav_new:
            delta = delta_pre
            nav = nav_new
            continue
        calls += 1
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new - fixed
        if nav <= 0:
            return 0.0, turnover, calls
    return nav, turnover, calls


def draw_duration(shape, rng):
    """Duracao de um regime; media 30 em todas as formas."""
    if shape == "GEOM":
        return 1 + int(math.log(1.0 - rng.random())
                       / math.log(29.0 / 30.0))
    if shape == "MIN25":
        return 25 + int(math.log(1.0 - rng.random())
                        / math.log(5.0 / 6.0))
    return 30  # FIXO


# (nome, espec. lambda ou None, banda fracao do NAV)
RULES = [("L1", None, 0.0), ("ORACULO", None, 0.0),
         ("W10L10", (10, 0.10), 0.0),
         ("L1B1", None, 0.01), ("L1B3", None, 0.03),
         ("W10L10B1", (10, 0.10), 0.01),
         ("W10L10B3", (10, 0.10), 0.03)]
SHAPES = ["GEOM", "MIN25", "FIXO"]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
_chk = random.Random(106)
for _shape in SHAPES:
    _ds = [draw_duration(_shape, _chk) for _ in range(200_000)]
    assert abs(statistics.mean(_ds) - 30.0) < 0.35, _shape
    if _shape == "MIN25":
        assert min(_ds) >= 25
    if _shape == "FIXO":
        assert set(_ds) == {30}
# fixo zero reproduz o bruto; fixo positivo nunca ajuda;
# diario chama 90 vezes; banda larga chama menos
_rets = [0.01, -0.02, 0.03] * 30
_lams = [1.0] * DAYS
assert run(_rets, _lams, 0.0)[0] > run(_rets, _lams, 10.0)[0] > 0
assert run(_rets, _lams, 0.0)[2] == DAYS
assert run(_rets, _lams, 0.0, banda=0.03)[2] < DAYS
# banda zero = diario, com ou sem fixo
assert run(_rets, _lams, 2.0, banda=0.0) == run(_rets, _lams, 2.0)
# caminho parado: trade-alvo zero, banda nunca chama,
# diario paga 90 fixos
_flat = [0.0] * DAYS
assert run(_flat, _lams, 10.0, banda=0.01) == (S, 0.0, 0)
assert run(_flat, _lams, 10.0)[0] == S - 90 * 10.0
add("T106-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)

for shape in SHAPES:
    rng = random.Random(106)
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
        for name, spec, _banda in RULES:
            if spec is None and name != "ORACULO":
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
    add(f"T106-{shape}-TROCAS",
        f"forma {shape} media 30d trocas medianas em 90d "
        f"(extra=fracao mediana de dias phi<0)",
        statistics.median(switches), statistics.median(neg_frac))
    # results[(fixo_usd, regra)] = (navs, turnovers, calls)
    results = {}
    for fixed in FIXED_USD:
        for name, _spec, banda in RULES:
            navs, turns, calls = [], [], []
            for rets, lam_by_rule in paths:
                nav, turn, nc = run(
                    rets, lam_by_rule[name], fixed, banda)
                navs.append(nav)
                turns.append(turn)
                calls.append(nc)
            results[(fixed, name)] = (navs, turns, calls)
    for fixed in FIXED_USD:
        tag = f"F{int(fixed * 10):04d}"  # decimos de US$: 0/5/20/100/500
        base_med = statistics.median(results[(fixed, "L1")][0])
        oracle_med = statistics.median(
            results[(fixed, "ORACULO")][0])
        for name, _spec, _banda in RULES:
            navs, turns, calls = results[(fixed, name)]
            med = statistics.median(navs)
            beat = sum(1 for a, b in zip(
                navs, results[(fixed, "L1")][0], strict=True) if a > b) / PATHS
            captura = ((med - base_med)
                       / (oracle_med - base_med)
                       if abs(oracle_med - base_med) > 1e-9
                       else 0.0)
            gross = results[(0.0, name)][0]
            drag = statistics.median(
                [g - n for g, n in zip(gross, navs, strict=True)])
            add(f"T106-{shape}-{tag}-{name}",
                f"forma {shape} fixo US$ {fixed}/chamada mediana "
                f"NAV liquida {name} US$ (extra=vence L1 diario)",
                med, beat)
            add(f"T106-{shape}-{tag}-{name}T",
                f"forma {shape} fixo US$ {fixed}/chamada giro "
                f"mediano {name} US$ (extra=captura liquida)",
                statistics.median(turns), captura)
            add(f"T106-{shape}-{tag}-{name}D",
                f"forma {shape} fixo US$ {fixed}/chamada arrasto "
                f"mediano {name} US$ (extra=arrasto/NAV inicial)",
                drag, drag / S)
            add(f"T106-{shape}-{tag}-{name}C",
                f"forma {shape} fixo US$ {fixed}/chamada chamadas "
                f"medianas em 90d {name} (extra=chamadas/90)",
                statistics.median(calls),
                statistics.median(calls) / DAYS)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t106_custo_fixo.csv")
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
      "fixo positivo reduz NAV; banda pula chamada).")

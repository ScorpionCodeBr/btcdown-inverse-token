"""Tese 102 -- forma da distribuicao de duracao.

A T101 ressalvou duracoes geometricas sem duracao
minima. Esta tese isola a FORMA da distribuicao com
a mesma duracao media de 30 dias nos dois regimes
(phi=-0,4/+0,4, fracao estacionaria 50/50):
GEOM (geometrica, p=1/30, CV~0,98), MIN15 (minimo
15 + geometrica de media 15, CV~0,52), MIN25
(minimo 25 + geometrica de media 5, CV~0,18),
FIXO (30 exatos, CV=0) e MISTURA (5 ou 55 dias com
probabilidade 1/2, media 30, CV~0,83, metade dos
regimes curtos). Regras: lambda=1, oraculo, rampa
0,10 janela 30 e janela dupla da T99. 2.000
caminhos AR(1) de 90 dias por forma (semente 102,
sigma 3,5%/dia, historico previo de 90 dias do
mesmo processo, fase inicial aleatorizada com
descarte uniforme de 0-60 dias).

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma/formas sao
grade, nao estimativa. NAV bruto de funding/custos,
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


def draw_duration(shape, rng):
    """Duracao de um regime; media 30 em todas as formas."""
    if shape == "GEOM":
        return 1 + int(math.log(1.0 - rng.random())
                       / math.log(29.0 / 30.0))
    if shape == "MIN15":
        return 15 + int(math.log(1.0 - rng.random())
                        / math.log(15.0 / 16.0))
    if shape == "MIN25":
        return 25 + int(math.log(1.0 - rng.random())
                        / math.log(5.0 / 6.0))
    if shape == "FIXO":
        return 30
    return 5 if rng.random() < 0.5 else 55  # MISTURA


RULES = [("L1", ("fixo", 1.0)), ("ORACULO", ("oraculo",)),
         ("RAMPA30", ("rampa", 30)), ("DUPLA", ("dupla",))]
SHAPES = ["GEOM", "MIN15", "MIN25", "FIXO", "MISTURA"]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
# medias analiticas: GEOM 30; MIN15 15+15; MIN25 25+5;
# FIXO 30; MISTURA (5+55)/2 = 30. Conferencia empirica:
_chk = random.Random(102)
for _shape in SHAPES:
    _ds = [draw_duration(_shape, _chk) for _ in range(200_000)]
    assert abs(statistics.mean(_ds) - 30.0) < 0.35, _shape
    if _shape == "MIN15":
        assert min(_ds) >= 15
    if _shape == "MIN25":
        assert min(_ds) >= 25
    if _shape == "FIXO":
        assert set(_ds) == {30}
_rng = random.Random(102)
_xs = [_rng.gauss(0.0, SIGMA) for _ in range(DAYS)]
_hist = [_rng.gauss(0.0, SIGMA) for _ in range(WARM)]
assert run(_xs, _hist, [-0.4] * DAYS, ("oraculo",))[0] == \
    run(_xs, _hist, [-0.4] * DAYS, ("fixo", 0.25))[0]
add("T102-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)

for shape in SHAPES:
    rng = random.Random(102)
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
        hist = xs_all[extra:extra + WARM]
        xs = xs_all[extra + WARM:]
        phis = phis_all[extra + WARM:]
        paths.append((xs, hist, phis))
        switches.append(sum(1 for i in range(1, DAYS)
                            if phis[i] != phis[i - 1]))
        neg_frac.append(sum(1 for v in phis if v < 0) / DAYS)
    add(f"T102-{shape}-TROCAS",
        f"forma {shape} media 30d trocas medianas em 90d "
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
        add(f"T102-{shape}-{name}",
            f"forma {shape} media 30d 90d mediana NAV {name} US$ "
            f"(extra=vence lambda=1)", med, beat)
        add(f"T102-{shape}-{name}L",
            f"forma {shape} media 30d lambda medio {name} "
            f"(extra=fracao dias lambda<0,99)",
            statistics.median(lams), statistics.median(lows))
        add(f"T102-{shape}-{name}T",
            f"forma {shape} media 30d 90d giro mediano {name} US$ "
            f"(extra=captura do ganho do oraculo)",
            statistics.median(turns), captura)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t102_forma_duracao.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<24} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (rampa; medias de duracao 30; "
      "oraculo = fixo com phi constante).")

"""Tese 108 -- banda sobre o desvio de delta, nao sobre o trade.

A T106/T107 definiram a banda de chamada sobre
|trade-alvo| = lambda * |desvio de delta|. Com
lambda < 1 isso e uma banda de delta disfarcada de
3%/lambda: a lambda = 0,25 o keeper so chama com
desvio de 12% do NAV, e o delta carregado pode ficar
longe de -1x sem nenhuma chamada. Esta tese compara,
para a regra W10L10 (janela 10, largura 0,10) e para
o oraculo, a banda sobre o trade (BT3, a da T107) com
bandas sobre o desvio de delta pre-chamada
|delta_pre + NAV| / NAV em 3%/6%/12% (BD3/BD6/BD12),
sob custo combinado F em {0; 10; 50} US$/chamada x
c em {0; 10} bps sobre |trade|. Mede NAV mediana,
chamadas, giro, arrasto, desvio medio carregado
(pos-decisao, |delta + NAV| / NAV) e desvio maximo
pre-chamada. Formas GEOM/MIN25/FIXO (media 30 dias,
phi = -0,4/+0,4, metade dos dias em cada), 2.000
caminhos AR(1) de 90 dias por forma (semente 108,
sigma 3,5%/dia, historico previo de 90 dias, fase
inicial aleatorizada 0-60 dias, NAV inicial
US$ 90.000). Captura = (mediana regra - mediana L1
diario) / (mediana ORABD3 - mediana L1 diario), todos
no mesmo (F, c).

Com lambda = 1 as duas bandas sao identicas por
construcao (trade = desvio); a diferenca so existe
porque o lambda adaptativo e < 1 em parte dos dias.

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma/formas/custos/
bandas sao grade, nao estimativa nem cotacao (M4).
NAV bruto de funding, piso zero; liquidacao C1 nao
modelada alem do zero do NAV. Sem deploy, sem
dinheiro real.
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
FIXED_USD = [0.0, 10.0, 50.0]
LINEAR_BPS = [0.0, 10.0]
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


def run(rets, lams, fixed, rate=0.0, banda=0.0, tipo="trade"):
    """fixed = US$ por chamada; banda = fracao do NAV.

    Sem banda chama todo dia. Com banda tipo "trade",
    so chama se |trade-alvo| >= banda * NAV (T106/T107).
    Com tipo "delta", so chama se o desvio pre-chamada
    |delta_pre + NAV| >= banda * NAV. Devolve NAV,
    giro, chamadas, desvio medio carregado (pos-decisao)
    e desvio maximo pre-chamada, ambos fracoes do NAV.
    """
    nav, delta, turnover, calls = S, -S, 0.0, 0
    dev_sum, dev_max = 0.0, 0.0
    for r, lam in zip(rets, lams, strict=True):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover, calls, dev_sum / DAYS, dev_max
        delta_pre = delta * (1.0 + r)
        desvio = abs(delta_pre + nav_new)
        dev_max = max(dev_max, desvio / nav_new)
        trade = lam * (-nav_new - delta_pre)
        gatilho = abs(trade) if tipo == "trade" else desvio
        if banda > 0.0 and gatilho < banda * nav_new:
            delta = delta_pre
            nav = nav_new
        else:
            calls += 1
            turnover += abs(trade)
            delta = delta_pre + trade
            nav = nav_new - fixed - rate * abs(trade)
            if nav <= 0:
                return 0.0, turnover, calls, dev_sum / DAYS, dev_max
        dev_sum += abs(delta + nav) / nav
    return nav, turnover, calls, dev_sum / DAYS, dev_max


def draw_duration(shape, rng):
    """Duracao de um regime; media 30 em todas as formas."""
    if shape == "GEOM":
        return 1 + int(math.log(1.0 - rng.random())
                       / math.log(29.0 / 30.0))
    if shape == "MIN25":
        return 25 + int(math.log(1.0 - rng.random())
                        / math.log(5.0 / 6.0))
    return 30  # FIXO


# (nome, espec. lambda ou None, banda, tipo)
RULES = [("L1", None, 0.0, "trade"),
         ("W10L10", (10, 0.10), 0.0, "trade"),
         ("W10L10BT3", (10, 0.10), 0.03, "trade"),
         ("W10L10BD3", (10, 0.10), 0.03, "delta"),
         ("W10L10BD6", (10, 0.10), 0.06, "delta"),
         ("W10L10BD12", (10, 0.10), 0.12, "delta"),
         ("ORABT3", "oracle", 0.03, "trade"),
         ("ORABD3", "oracle", 0.03, "delta")]
SHAPES = ["GEOM", "MIN25", "FIXO"]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
_chk = random.Random(108)
for _shape in SHAPES:
    _ds = [draw_duration(_shape, _chk) for _ in range(200_000)]
    assert abs(statistics.mean(_ds) - 30.0) < 0.35, _shape
    if _shape == "MIN25":
        assert min(_ds) >= 25
    if _shape == "FIXO":
        assert set(_ds) == {30}
# lambda = 1: banda de trade e banda de delta sao a mesma
_rets = [0.01, -0.02, 0.03, -0.015, 0.005] * 18
_lams1 = [1.0] * DAYS
assert run(_rets, _lams1, 10.0, rate=0.001, banda=0.03,
           tipo="trade") == run(_rets, _lams1, 10.0,
                                 rate=0.001, banda=0.03,
                                 tipo="delta")
# lambda = 0,25 apos um salto: a banda de delta segue
# chamando ate o desvio cair abaixo de 3%; a de trade
# para com desvio de ate 12% carregado
_jump = [0.10] + [0.0] * (DAYS - 1)
_lamsq = [0.25] * DAYS
_bt = run(_jump, _lamsq, 0.0, banda=0.03, tipo="trade")
_bd = run(_jump, _lamsq, 0.0, banda=0.03, tipo="delta")
assert _bd[2] > _bt[2]
assert _bd[3] < _bt[3]
# caminho parado: desvio zero, nenhuma banda chama;
# diario paga 90 fixos
_flat = [0.0] * DAYS
assert run(_flat, _lams1, 10.0, banda=0.03,
           tipo="delta")[:3] == (S, 0.0, 0)
assert run(_flat, _lams1, 10.0)[0] == S - 90 * 10.0
# banda mais larga nunca chama mais (mesmo caminho)
for _tipo in ("trade", "delta"):
    _c3 = run(_rets, _lamsq, 0.0, banda=0.03, tipo=_tipo)[2]
    _c6 = run(_rets, _lamsq, 0.0, banda=0.06, tipo=_tipo)[2]
    _c12 = run(_rets, _lamsq, 0.0, banda=0.12, tipo=_tipo)[2]
    assert _c3 >= _c6 >= _c12
add("T108-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)
add("T108-S2", "sanidade salto +10% lambda=0,25 chamadas "
    "banda-delta 3% (extra=chamadas banda-trade 3%)",
    _bd[2], _bt[2])

for shape in SHAPES:
    rng = random.Random(108)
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
        for name, spec, _banda, _tipo in RULES:
            if spec is None:
                lam_by_rule[name] = [1.0] * DAYS
            elif spec == "oracle":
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
    add(f"T108-{shape}-TROCAS",
        f"forma {shape} media 30d trocas medianas em 90d "
        f"(extra=fracao mediana de dias phi<0)",
        statistics.median(switches), statistics.median(neg_frac))
    # results[((fixo, bps), regra)] = (navs, turnos, chamadas,
    #                                   desvios medios, desvios max)
    results = {}
    for fixed in FIXED_USD:
        for bps in LINEAR_BPS:
            for name, _spec, banda, tipo in RULES:
                navs, turns, calls, devs, devmaxs = [], [], [], [], []
                for rets, lam_by_rule in paths:
                    nav, turn, nc, dev, devmax = run(
                        rets, lam_by_rule[name], fixed,
                        rate=bps / 10_000.0, banda=banda, tipo=tipo)
                    navs.append(nav)
                    turns.append(turn)
                    calls.append(nc)
                    devs.append(dev)
                    devmaxs.append(devmax)
                results[((fixed, bps), name)] = (
                    navs, turns, calls, devs, devmaxs)
    for fixed in FIXED_USD:
        for bps in LINEAR_BPS:
            tag = f"F{int(fixed):02d}C{int(bps):02d}"
            base_med = statistics.median(
                results[((fixed, bps), "L1")][0])
            oracle_med = statistics.median(
                results[((fixed, bps), "ORABD3")][0])
            for name, _spec, _banda, _tipo in RULES:
                navs, turns, calls, devs, devmaxs = \
                    results[((fixed, bps), name)]
                med = statistics.median(navs)
                beat = sum(1 for a, b in zip(
                    navs, results[((fixed, bps), "L1")][0], strict=True)
                    if a > b) / PATHS
                captura = ((med - base_med)
                           / (oracle_med - base_med)
                           if abs(oracle_med - base_med) > 1e-9
                           else 0.0)
                gross = results[((0.0, 0.0), name)][0]
                drag = statistics.median(
                    [g - n for g, n in zip(gross, navs, strict=True)])
                add(f"T108-{shape}-{tag}-{name}",
                    f"forma {shape} F=US$ {fixed}/chamada c={bps}bps "
                    f"mediana NAV liquida {name} US$ "
                    f"(extra=vence L1 diario)",
                    med, beat)
                add(f"T108-{shape}-{tag}-{name}T",
                    f"forma {shape} F=US$ {fixed}/chamada c={bps}bps "
                    f"giro mediano {name} US$ (extra=captura "
                    f"liquida vs ORABD3)",
                    statistics.median(turns), captura)
                add(f"T108-{shape}-{tag}-{name}D",
                    f"forma {shape} F=US$ {fixed}/chamada c={bps}bps "
                    f"arrasto mediano {name} US$ "
                    f"(extra=arrasto/NAV inicial)",
                    drag, drag / S)
                add(f"T108-{shape}-{tag}-{name}C",
                    f"forma {shape} F=US$ {fixed}/chamada c={bps}bps "
                    f"chamadas medianas em 90d {name} "
                    f"(extra=chamadas/90)",
                    statistics.median(calls),
                    statistics.median(calls) / DAYS)
                add(f"T108-{shape}-{tag}-{name}V",
                    f"forma {shape} F=US$ {fixed}/chamada c={bps}bps "
                    f"desvio medio carregado {name} fracao do NAV "
                    f"(extra=desvio maximo pre-chamada mediano)",
                    statistics.median(devs),
                    statistics.median(devmaxs))

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t108_banda_delta.csv")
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
      "lambda=1 bandas identicas; delta chama mais que "
      "trade a lambda=0,25; banda larga chama menos).")

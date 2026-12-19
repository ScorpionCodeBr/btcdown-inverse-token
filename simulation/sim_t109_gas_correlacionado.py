"""Tese 109 -- gas correlacionado com a volatilidade.

A T106-T108 precificaram a chamada do keeper com um
F constante por chamada e ressalvaram: gas estocastico
correlacionado com volatilidade/congestao nao modelado.
Se a rede congestiona justamente nos dias de movimento
grande, o F medio que a banda paga nao e o F medio do
calendario: a banda pula os dias calmos (gas barato) e
chama nos dias agitados (gas caro), enquanto a politica
diaria compra tambem os dias baratos. Esta tese mantem
o MESMO F medio incondicional e muda so a alocacao
entre dias:

  CONST: F_t = Fbar
  LIN:   F_t = Fbar * |r_t| / E|r|
  QUAD:  F_t = Fbar * r_t^2 / E[r^2]

com E|r| = sigma*sqrt(2/pi) e E[r^2] = exp(sigma^2)-1
para r = exp(x - sigma^2/2) - 1, x ~ N(0, sigma^2)
(aproximacao de E|r| pela normal, erro < 0,1% a
sigma = 3,5%). Regras: L1 diario, W10L10 diario,
W10L10 com banda-trade 3% (BT3, a da T107/T108),
banda-delta 3%/12% (BD3/BD12) e oraculo BT3, sob
Fbar em {10; 50} US$/chamada x c em {0; 10} bps sobre
|trade|, formas GEOM/MIN25/FIXO (media 30 dias,
phi = -0,4/+0,4), 2.000 caminhos AR(1) de 90 dias por
forma (semente 109, sigma 3,5%/dia, historico previo
de 90 dias, fase inicial aleatorizada 0-60 dias, NAV
inicial US$ 90.000). Mede NAV mediana, giro, arrasto
contra o bruto da mesma regra, chamadas, F medio pago
por chamada e desvio medio carregado. Captura =
(mediana regra - mediana L1) / (mediana ORABT3 -
mediana L1), todos no mesmo (modo, Fbar, c).

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma/formas/Fbar/c e
a forma da correlacao sao grade, nao estimativa nem
cotacao de keeper/gas (M4). NAV bruto de funding,
piso zero; liquidacao C1 nao modelada alem do zero
do NAV. Sem deploy, sem dinheiro real.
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
FBARS = [10.0, 50.0]
LINEAR_BPS = [0.0, 10.0]
MODES = ["CONST", "LIN", "QUAD"]
E_ABS_R = SIGMA * math.sqrt(2.0 / math.pi)
E_R2 = math.exp(SIGMA * SIGMA) - 1.0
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


def fixed_series(rets, fbar, mode):
    """F de cada dia; media incondicional = fbar nos 3 modos."""
    if mode == "CONST":
        return [fbar] * len(rets)
    if mode == "LIN":
        return [fbar * abs(r) / E_ABS_R for r in rets]
    return [fbar * r * r / E_R2 for r in rets]  # QUAD


def run(rets, lams, fixeds, rate=0.0, banda=0.0, tipo="trade"):
    """fixeds = F de cada dia (lista). Banda tipo "trade"
    chama se |trade-alvo| >= banda * NAV; tipo "delta"
    chama se o desvio pre-chamada >= banda * NAV.
    Devolve NAV, giro, chamadas, desvio medio carregado
    (pos-decisao) e total de F pago."""
    nav, delta, turnover, calls = S, -S, 0.0, 0
    dev_sum, fixed_paid = 0.0, 0.0
    for r, lam, fixed in zip(rets, lams, fixeds, strict=True):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover, calls, dev_sum / DAYS, fixed_paid
        delta_pre = delta * (1.0 + r)
        desvio = abs(delta_pre + nav_new)
        trade = lam * (-nav_new - delta_pre)
        gatilho = abs(trade) if tipo == "trade" else desvio
        if banda > 0.0 and gatilho < banda * nav_new:
            delta = delta_pre
            nav = nav_new
        else:
            calls += 1
            turnover += abs(trade)
            fixed_paid += fixed
            delta = delta_pre + trade
            nav = nav_new - fixed - rate * abs(trade)
            if nav <= 0:
                return 0.0, turnover, calls, dev_sum / DAYS, fixed_paid
        dev_sum += abs(delta + nav) / nav
    return nav, turnover, calls, dev_sum / DAYS, fixed_paid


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
         ("W10L10BD12", (10, 0.10), 0.12, "delta"),
         ("ORABT3", "oracle", 0.03, "trade")]
SHAPES = ["GEOM", "MIN25", "FIXO"]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
_chk = random.Random(109)
for _shape in SHAPES:
    _ds = [draw_duration(_shape, _chk) for _ in range(200_000)]
    assert abs(statistics.mean(_ds) - 30.0) < 0.35, _shape
    if _shape == "MIN25":
        assert min(_ds) >= 25
    if _shape == "FIXO":
        assert set(_ds) == {30}
# os 3 modos tem o mesmo F medio incondicional
_rs = [math.exp(_chk.gauss(0.0, SIGMA) - SIGMA ** 2 / 2.0) - 1.0
       for _ in range(200_000)]
for _mode in MODES:
    _m = statistics.mean(fixed_series(_rs, 10.0, _mode))
    assert abs(_m - 10.0) < 0.15, (_mode, _m)
# dia parado: LIN/QUAD cobram zero, CONST cobra Fbar
assert fixed_series([0.0], 10.0, "LIN") == [0.0]
assert fixed_series([0.0], 10.0, "QUAD") == [0.0]
assert fixed_series([0.0], 10.0, "CONST") == [10.0]
# salto unico + resto parado: a banda chama so no dia
# caro; o diario dilui o F medio pago por chamada
_jump = [0.10] + [0.0] * (DAYS - 1)
_lams1 = [1.0] * DAYS
for _mode in ("LIN", "QUAD"):
    _fs = fixed_series(_jump, 10.0, _mode)
    _daily = run(_jump, _lams1, _fs)
    _band = run(_jump, _lams1, _fs, banda=0.03, tipo="trade")
    assert _band[2] == 1 and _daily[2] == DAYS
    assert _band[4] / _band[2] > _daily[4] / _daily[2]
    # mesmo total de F pago: so muda quantas chamadas
    assert abs(_band[4] - _daily[4]) < 1e-9
add("T109-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)
add("T109-S2", "sanidade salto +10% F medio/chamada banda "
    "LIN Fbar=10 US$ (extra=diario US$)",
    _band[4] / _band[2], _daily[4] / _daily[2])

COMBOS = [(0.0, 0.0, "CONST")] + [
    (f, c, m) for f in FBARS for c in LINEAR_BPS for m in MODES]

for shape in SHAPES:
    rng = random.Random(109)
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
    add(f"T109-{shape}-TROCAS",
        f"forma {shape} media 30d trocas medianas em 90d "
        f"(extra=fracao mediana de dias phi<0)",
        statistics.median(switches), statistics.median(neg_frac))
    # results[combo, regra] = (navs, giros, chamadas,
    #                          desvios, F medio/chamada)
    results = {}
    for fbar, bps, mode in COMBOS:
        for name, _spec, banda, tipo in RULES:
            navs, turns, calls, devs, avgf = [], [], [], [], []
            for rets, lam_by_rule in paths:
                nav, turn, nc, dev, fpaid = run(
                    rets, lam_by_rule[name],
                    fixed_series(rets, fbar, mode),
                    rate=bps / 10_000.0, banda=banda, tipo=tipo)
                navs.append(nav)
                turns.append(turn)
                calls.append(nc)
                devs.append(dev)
                avgf.append(fpaid / nc if nc else 0.0)
            results[((fbar, bps, mode), name)] = (
                navs, turns, calls, devs, avgf)
    for fbar, bps, mode in COMBOS:
        tag = f"{mode}-F{int(fbar):02d}C{int(bps):02d}"
        base_med = statistics.median(
            results[((fbar, bps, mode), "L1")][0])
        oracle_med = statistics.median(
            results[((fbar, bps, mode), "ORABT3")][0])
        for name, _spec, _banda, _tipo in RULES:
            navs, turns, calls, devs, avgf = \
                results[((fbar, bps, mode), name)]
            med = statistics.median(navs)
            beat = sum(1 for a, b in zip(
                navs, results[((fbar, bps, mode), "L1")][0], strict=True)
                if a > b) / PATHS
            captura = ((med - base_med)
                       / (oracle_med - base_med)
                       if abs(oracle_med - base_med) > 1e-9
                       else 0.0)
            gross = results[((0.0, 0.0, "CONST"), name)][0]
            drag = statistics.median(
                [g - n for g, n in zip(gross, navs, strict=True)])
            add(f"T109-{shape}-{tag}-{name}",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps mediana NAV liquida {name} US$ "
                f"(extra=vence L1 diario mesmo modo)",
                med, beat)
            add(f"T109-{shape}-{tag}-{name}T",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps giro mediano {name} US$ "
                f"(extra=captura liquida vs ORABT3 mesmo modo)",
                statistics.median(turns), captura)
            add(f"T109-{shape}-{tag}-{name}D",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps arrasto mediano {name} US$ "
                f"(extra=arrasto/NAV inicial)",
                drag, drag / S)
            add(f"T109-{shape}-{tag}-{name}C",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps chamadas medianas em 90d {name} "
                f"(extra=desvio medio carregado)",
                statistics.median(calls),
                statistics.median(devs))
            add(f"T109-{shape}-{tag}-{name}G",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps F medio pago por chamada {name} US$ "
                f"(extra=F medio/Fbar)",
                statistics.median(avgf),
                statistics.median(avgf) / fbar if fbar else 0.0)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t109_gas_correlacionado.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
        f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['key']:<34} {float(r['valor_usd']):>14,.2f} "
          f"extra={float(r['extra']):.4f}  {r['descricao']}")
print(f"\n{len(rows)} linhas -> {out}")
print("Self-checks OK (rampa; medias de duracao 30; "
      "3 modos mesmo F medio; dia parado LIN/QUAD zero; "
      "banda paga F medio/chamada maior que o diario).")

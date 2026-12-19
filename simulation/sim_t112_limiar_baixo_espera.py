"""Tese 112 -- limiar abaixo de 1,0x na espera pelo gas.

A T112 varre a borda que a T111 deixou aberta: o
otimo da grade limiar x teto ficou no limiar mais
baixo testado (1,0xFbar), o que pede varredura
abaixo antes de fixar qualquer valor. Esta tese
varre BT3E1 (espera maxima de 1 dia, banda-trade de
3%, W10L10) com limiar em {0; 0,5; 0,75; 1,0;
1,25}xFbar e teto em {20%; 30%; 40%} do NAV,
contra BT3 sem espera, L1 diario e oraculo BT3.
Limiar 0 = adiar sempre 1 dia (salvo teto), o
limite em que a espera vira reset em dias
alternados. Gas LIN (F propto |r|) e QUAD (F propto
r^2) da T109, Fbar em {10; 50} US$/chamada,
c = 10 bps sobre |trade|, formas GEOM/MIN25/FIXO
(media 30 dias, phi = -0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (semente 112, sigma
3,5%/dia, historico previo de 90 dias, fase inicial
aleatorizada 0-60 dias, NAV inicial US$ 90.000).
Espera diaria = proxy pessimista da espera de horas
(T110). Chamada "cara" e medida sempre contra
1,5xFbar, qualquer que seja o limiar da regra, para
a fracao ser comparavel na grade. Captura =
(mediana regra - mediana L1) / (mediana ORABT3 -
mediana L1), mesmo (modo, Fbar, c).

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): phi/sigma/formas/Fbar/c,
a forma da correlacao e a grade limiar x teto sao
grade, nao estimativa nem cotacao de keeper/gas
(M4). NAV bruto de funding, piso zero; liquidacao
C1 nao modelada alem do zero do NAV. Sem deploy,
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
FBARS = [10.0, 50.0]
LINEAR_BPS = [10.0]
MODES = ["LIN", "QUAD"]
LIMIARES = [0.0, 0.5, 0.75, 1.0, 1.25]  # xFbar
TETOS = [0.20, 0.30, 0.40]             # fracao do NAV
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


def run(rets, lams, fixeds, fbar=0.0, rate=0.0, banda=0.0,
        tipo="trade", espera=0, limiar=1.5, teto=0.20):
    """fixeds = F de cada dia (lista). Banda tipo "trade"
    chama se |trade-alvo| >= banda * NAV; tipo "delta"
    chama se o desvio pre-chamada >= banda * NAV.
    espera = dias maximos de adiamento quando o gatilho
    dispara com F_t > limiar * fbar (teto duro: desvio
    >= teto * NAV chama na hora). Devolve NAV, giro,
    chamadas, desvio medio carregado (pos-decisao),
    total de F pago, adiamentos e chamadas caras
    (F_t > 1,5 * fbar, regua fixa da grade)."""
    nav, delta, turnover, calls = S, -S, 0.0, 0
    dev_sum, fixed_paid = 0.0, 0.0
    adiamentos, caras, esperado = 0, 0, 0
    for r, lam, fixed in zip(rets, lams, fixeds, strict=True):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return (0.0, turnover, calls, dev_sum / DAYS,
                    fixed_paid, adiamentos, caras)
        delta_pre = delta * (1.0 + r)
        desvio = abs(delta_pre + nav_new)
        trade = lam * (-nav_new - delta_pre)
        gatilho = abs(trade) if tipo == "trade" else desvio
        dispara = banda == 0.0 or gatilho >= banda * nav_new
        caro = fbar > 0.0 and fixed > limiar * fbar
        cara_medida = fbar > 0.0 and fixed > 1.5 * fbar
        if not dispara:
            esperado = 0
            delta, nav = delta_pre, nav_new
        elif (espera > 0 and caro and esperado < espera
              and desvio < teto * nav_new):
            adiamentos += 1
            esperado += 1
            delta, nav = delta_pre, nav_new
        else:
            esperado = 0
            calls += 1
            if cara_medida:
                caras += 1
            turnover += abs(trade)
            fixed_paid += fixed
            delta = delta_pre + trade
            nav = nav_new - fixed - rate * abs(trade)
            if nav <= 0:
                return (0.0, turnover, calls, dev_sum / DAYS,
                        fixed_paid, adiamentos, caras)
        dev_sum += abs(delta + nav) / nav
    return (nav, turnover, calls, dev_sum / DAYS,
            fixed_paid, adiamentos, caras)


def draw_duration(shape, rng):
    """Duracao de um regime; media 30 em todas as formas."""
    if shape == "GEOM":
        return 1 + int(math.log(1.0 - rng.random())
                       / math.log(29.0 / 30.0))
    if shape == "MIN25":
        return 25 + int(math.log(1.0 - rng.random())
                        / math.log(5.0 / 6.0))
    return 30  # FIXO


# (nome, espec. lambda ou None, banda, tipo, espera,
#  limiar, teto)
RULES = [("L1", None, 0.0, "trade", 0, 1.5, 0.20),
         ("W10L10BT3", (10, 0.10), 0.03, "trade", 0,
          1.5, 0.20)]
for _lim in LIMIARES:
    for _tet in TETOS:
        RULES.append(
            (f"W10L10BT3E1L{int(_lim * 100):03d}"
             f"T{int(_tet * 100):02d}",
             (10, 0.10), 0.03, "trade", 1, _lim, _tet))
RULES.append(("ORABT3", "oracle", 0.03, "trade", 0,
              1.5, 0.20))
SHAPES = ["GEOM", "MIN25", "FIXO"]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
_chk = random.Random(112)
for _shape in SHAPES:
    _ds = [draw_duration(_shape, _chk) for _ in range(200_000)]
    assert abs(statistics.mean(_ds) - 30.0) < 0.35, _shape
    if _shape == "MIN25":
        assert min(_ds) >= 25
    if _shape == "FIXO":
        assert set(_ds) == {30}
# LIN/QUAD tem o mesmo F medio incondicional
_rs = [math.exp(_chk.gauss(0.0, SIGMA) - SIGMA ** 2 / 2.0) - 1.0
       for _ in range(200_000)]
for _mode in MODES:
    _m = statistics.mean(fixed_series(_rs, 10.0, _mode))
    assert abs(_m - 10.0) < 0.15, (_mode, _m)
# dia parado: LIN/QUAD cobram zero, CONST cobra Fbar
assert fixed_series([0.0], 10.0, "LIN") == [0.0]
assert fixed_series([0.0], 10.0, "QUAD") == [0.0]
assert fixed_series([0.0], 10.0, "CONST") == [10.0]
# salto +6% + resto parado, QUAD Fbar=10: F do dia
# ~2,94xFbar, desvio pre-chamada 12,8% do NAV.
# BT3 chama no dia caro; E1 (1,5x/20%) adia 1 dia e
# chama com F=0. Salto +10%: desvio 22,2% -- teto
# 20% chama na hora, tetos 30%/40% adiam. CONST:
# F=Fbar, limiar 1,0x nao adia (F nao passa do
# limiar) mas limiar 0 adia sempre e paga o mesmo
# Fbar no dia seguinte. Dia +2% LIN Fbar=10:
# F ~0,72xFbar e trade dispara a banda -- limiar
# 0,75x nao adia, limiares 0,5x e 0 adiam.
_lams1 = [1.0] * DAYS
_jump6 = [0.06] + [0.0] * (DAYS - 1)
_fs6 = fixed_series(_jump6, 10.0, "QUAD")
assert 2.0 * 10.0 < _fs6[0] < 3.0 * 10.0
_bt3 = run(_jump6, _lams1, _fs6, fbar=10.0,
           banda=0.03, tipo="trade")
_e1 = run(_jump6, _lams1, _fs6, fbar=10.0,
          banda=0.03, tipo="trade", espera=1)
assert _bt3[2] == 1 and _bt3[5] == 0 and _bt3[6] == 1
assert _e1[2] == 1 and _e1[5] == 1 and _e1[6] == 0
assert _e1[4] == 0.0 and _bt3[4] > 0.0
assert abs(_e1[0] - _bt3[0] - _bt3[4]) < 1e-9
_jump10 = [0.10] + [0.0] * (DAYS - 1)
_fs10 = fixed_series(_jump10, 10.0, "QUAD")
_e1teto = run(_jump10, _lams1, _fs10, fbar=10.0,
              banda=0.03, tipo="trade", espera=1)
assert _e1teto[2] == 1 and _e1teto[5] == 0
assert _e1teto[6] == 1
_t40 = run(_jump10, _lams1, _fs10, fbar=10.0,
           banda=0.03, tipo="trade", espera=1, teto=0.40)
assert _t40[5] == 1 and _t40[2] == 1 and _t40[6] == 0
_const = run(_jump6, _lams1, [10.0] * DAYS, fbar=10.0,
             banda=0.03, tipo="trade", espera=1,
             limiar=1.0)
assert _const[5] == 0 and _const[2] == 1
_const0 = run(_jump6, _lams1, [10.0] * DAYS, fbar=10.0,
              banda=0.03, tipo="trade", espera=1,
              limiar=0.0)
assert _const0[5] == 1 and _const0[2] == 1
assert _const0[4] == 10.0
_jump2 = [0.02] + [0.0] * (DAYS - 1)
_fs2 = fixed_series(_jump2, 10.0, "LIN")
assert 0.5 * 10.0 < _fs2[0] < 0.75 * 10.0
_l075 = run(_jump2, _lams1, _fs2, fbar=10.0,
            banda=0.03, tipo="trade", espera=1,
            limiar=0.75)
assert _l075[5] == 0 and _l075[2] == 1
_l050 = run(_jump2, _lams1, _fs2, fbar=10.0,
            banda=0.03, tipo="trade", espera=1,
            limiar=0.5)
assert _l050[5] == 1 and _l050[2] == 1 and _l050[4] == 0.0
add("T112-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)
add("T112-S2", "sanidade salto +6% QUAD Fbar=10 F pago "
    "BT3 US$ (extra=F pago BT3E1 US$)",
    _bt3[4], _e1[4])

COMBOS = [(0.0, 0.0, "CONST")] + [
    (f, c, m) for f in FBARS for c in LINEAR_BPS for m in MODES]

for shape in SHAPES:
    rng = random.Random(112)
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
        for name, spec, _banda, _tipo, _espera, _lim, _tet in RULES:
            if spec is None:
                lam_by_rule[name] = [1.0] * DAYS
            elif spec == "oracle":
                lam_by_rule[name] = [0.25 if p < 0 else 1.0
                                     for p in phis]
            else:
                hs = hats_for(seen, spec[0])
                if name == "W10L10BT3" and not paths:
                    assert abs(hs[0] - phi_hat(
                        seen[WARM + 1 - 10:WARM + 1])) < 1e-9
                lam_by_rule[name] = [lam_rampa(h, spec[1])
                                     for h in hs]
        paths.append((rets, lam_by_rule))
        switches.append(sum(1 for i in range(1, DAYS)
                            if phis[i] != phis[i - 1]))
        neg_frac.append(sum(1 for v in phis if v < 0) / DAYS)
    add(f"T112-{shape}-TROCAS",
        f"forma {shape} media 30d trocas medianas em 90d "
        f"(extra=fracao mediana de dias phi<0)",
        statistics.median(switches), statistics.median(neg_frac))
    # results[combo, regra] = (navs, giros, chamadas,
    #   desvios, F medio/chamada, adiamentos, caras)
    results = {}
    for fbar, bps, mode in COMBOS:
        fixed_by_path = [fixed_series(rets, fbar, mode)
                         for rets, _l in paths]
        for name, _spec, banda, tipo, espera, limiar, teto in RULES:
            navs, turns, calls, devs, avgf = [], [], [], [], []
            waits, expens = [], []
            for (rets, lam_by_rule), fixeds in zip(
                    paths, fixed_by_path, strict=True):
                nav, turn, nc, dev, fpaid, nw, ne = run(
                    rets, lam_by_rule[name], fixeds,
                    fbar=fbar, rate=bps / 10_000.0,
                    banda=banda, tipo=tipo, espera=espera,
                    limiar=limiar, teto=teto)
                navs.append(nav)
                turns.append(turn)
                calls.append(nc)
                devs.append(dev)
                avgf.append(fpaid / nc if nc else 0.0)
                waits.append(nw)
                expens.append(ne / nc if nc else 0.0)
            results[((fbar, bps, mode), name)] = (
                navs, turns, calls, devs, avgf, waits, expens)
    for fbar, bps, mode in COMBOS:
        tag = f"{mode}-F{int(fbar):02d}C{int(bps):02d}"
        base_med = statistics.median(
            results[((fbar, bps, mode), "L1")][0])
        oracle_med = statistics.median(
            results[((fbar, bps, mode), "ORABT3")][0])
        for name, _spec, _banda, _tipo, _espera, _lim, _tet in RULES:
            navs, turns, calls, devs, avgf, waits, expens = \
                results[((fbar, bps, mode), name)]
            med = statistics.median(navs)
            beat = sum(1 for a, b in zip(
                navs, results[((fbar, bps, mode), "L1")][0], strict=True)
                if a > b) / PATHS
            captura = ((med - base_med)
                       / (oracle_med - base_med)
                       if abs(oracle_med - base_med) > 1e-9
                       else 0.0)
            base_name = ("W10L10BT3" if "E1L" in name
                         else name)
            gross = results[((0.0, 0.0, "CONST"), base_name)][0]
            drag = statistics.median(
                [g - n for g, n in zip(gross, navs, strict=True)])
            add(f"T112-{shape}-{tag}-{name}",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps mediana NAV liquida {name} US$ "
                f"(extra=vence L1 diario mesmo modo)",
                med, beat)
            add(f"T112-{shape}-{tag}-{name}T",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps giro mediano {name} US$ "
                f"(extra=captura liquida vs ORABT3 mesmo modo)",
                statistics.median(turns), captura)
            add(f"T112-{shape}-{tag}-{name}D",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps arrasto mediano {name} US$ "
                f"(extra=arrasto/NAV inicial)",
                drag, drag / S)
            add(f"T112-{shape}-{tag}-{name}C",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps chamadas medianas em 90d {name} "
                f"(extra=desvio medio carregado)",
                statistics.median(calls),
                statistics.median(devs))
            add(f"T112-{shape}-{tag}-{name}G",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps F medio pago por chamada {name} US$ "
                f"(extra=F medio/Fbar)",
                statistics.median(avgf),
                statistics.median(avgf) / fbar if fbar else 0.0)
            add(f"T112-{shape}-{tag}-{name}W",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"c={bps}bps adiamentos medianos em 90d {name} "
                f"(extra=fracao de chamadas caras)",
                statistics.median(waits),
                statistics.median(expens))

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t112_limiar_baixo_espera.csv")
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
      "LIN/QUAD mesmo F medio; dia parado F zero; "
      "E1 1,5x/20% adia salto +6% e paga F=0; teto "
      "20% forca salto +10% e teto 40% adia; CONST "
      "limiar 1,0x nao adia e limiar 0 adia sempre; "
      "dia +2% LIN limiar 0,75x nao adia e 0,5x "
      "adia).")

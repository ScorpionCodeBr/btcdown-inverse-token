"""Tese 153 -- c correlacionado com |r| (spread abre
em estresse) sob alfa < 2.

A T152 mediu c taker alto fixo (10/25/50 bps) e
ressalvou: c correlacionado com |r| fora da grade
-- o spread abre em estresse, justo quando o
rebalanceamento e forcado pelo teto, entao os
US$ 639 de perda da ancora de c=10 a 50 bps sao
piso, nao teto. Esta tese mede isso com a MESMA
media incondicional: c medio (cbar) = 10 bps e
c_t = cbar * ((1-w) + w * |r_t|/E|r|) (LIN) ou
cbar * ((1-w) + w * r_t^2/E[r^2]) (QUAD), com
w em {0; 1 LIN; 1 QUAD} -- w=0 e o c fixo
da T151/T152. Alfa em {1,5; 1,75} (A150/A175),
gamma-eq=0,08 (G08), m=10% do NAV, p em {0; 0,5}
(P00/P50), n em {1; 4} fatias, s=0 com s* derivado
por celula. Previsao: a ancora negocia nos dias
grandes (banda/teto), entao o c efetivo dela sobe
mais que o do L1 diario (que gira tambem nos dias
calmos) e a vantagem da banda encolhe a mesma
media; a pergunta e quanto -- se encolher pouco,
a regua linear da T152 (~US$ 16/bp da ancora,
~US$ 25/bp de vantagem) sobrevive com um fator de
estresse; se encolher muito, cotar c medio sem a
correlacao subestima o custo da venue (M4). A n=1
o p e irrelevante (celulas redundantes nao
simuladas). Pares BT9D15, BT9D20 (ancora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e
A75 no BT9D20; L1 diario e oraculo BT3 na mesma
forma/c/n. Gas LIN/QUAD da T109, Fbar em
{10; 50}, formas GEOM, MIN25 e FIXO (media 30
dias, phi=-0,4/+0,4), 2.000 caminhos AR(1) de 90
dias por forma (semente 153, sigma 3,5%/dia, NAV
inicial US$ 90.000). Identidades: media
incondicional de c_t = cbar nos dois w>0; w=0
identico ao c fixo; salto unico +10% com LIN w=1
cobra exatamente cbar*|r|/E|r| sobre o giro, alem
das identidades de expoente/permanente da
T133/T134.

Caminhos sinteticos AR(1) gaussianos com semente
fixa, sem serie real (M9): grade, nao estimativa
nem cotacao de keeper/gas/venue (M4). c
correlacionado com o desvio acumulado (nao so com
|r_t| do dia), com phi/regime, ou com o tamanho
do trade fora da grade; teto entre 15% e 25%,
alvo so-teto entre 4,5% e 6,75% e piso entre
0,50 e 0,75 fora da grade. Hedge parcial e
movimento de preco durante o TWAP nao modelados;
s* e razao de medianas. Teto e banda avaliados
so no fechamento diario. NAV bruto de funding,
piso zero; liquidacao C1 nao modelada alem do
zero. Sem deploy, sem dinheiro real.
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
# (forma, gamma-equivalente, ponto de casamento m:
# fracao do NAV onde raiz e quadratica custam igual;
# QUAD nao tem casamento, m=0)
# (forma, gamma-equivalente, expoente alfa; custo =
# gamma * m^(2-alfa) * NAV * x^alfa, m = X_REF)
FORMAS = [(f"A{int(a*100)}M10P{int(p*100):02d}",
           g, a, p, 0.10)
          for a in (1.50, 1.75)
          for g in (0.08,)
          for p in (0.0, 0.5)]
X_REF = 0.10  # referencia das identidades do salto
FATIAS = [1, 4]  # fatias iguais por chamada
# (c medio bps, forma da correlacao, peso w):
# c_t = cbar*((1-w)+w*|r|/E|r|) LIN ou
# cbar*((1-w)+w*r^2/E[r^2]) QUAD; media = cbar
C_SCEN = [(10, "FIXO", 0.0), (10, "LIN", 1.0),
          (10, "QUAD", 1.0)]
def c_code(cbps, kind, w):
    return f"C{cbps:+03d}{kind[0]}{int(w*100):02d}"
MODES = ["LIN", "QUAD"]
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


def rate_series(rets, cbps, kind, w):
    """c_t de cada dia; media incondicional = cbps."""
    base = cbps / 10000.0
    if w == 0.0:
        return [base] * len(rets)
    if kind == "LIN":
        return [base * ((1.0 - w)
                        + w * abs(r) / E_ABS_R)
                for r in rets]
    return [base * ((1.0 - w) + w * r * r / E_R2)
            for r in rets]  # QUAD


def run(rets, lams, fixeds, fbar=0.0, rate=0.0, banda=0.0,
        impacto=0.0, impacto_raiz=0.0, fatias=1,
        impacto_exp=0.0, expoente=1.5, perm=0.0,
        tipo="trade", espera=0, limiar=1.5, teto=0.20,
        cadencia=1, teto_desvio=0.0, lam_teto=0.0,
        residuo_teto=0.0, lam_banda=0.0,
        residuo_banda=0.0, residuo_abs=0.0,
        residuo_abs_teto=0.0, rates=None):
    """fixeds = F de cada dia (lista). Banda tipo "trade"
    chama se |trade-alvo| >= banda * NAV; tipo "delta"
    chama se o desvio pre-chamada >= banda * NAV.
    espera = dias maximos de adiamento quando o gatilho
    dispara com F_t > limiar * fbar (teto duro: desvio
    >= teto * NAV chama na hora). Devolve NAV, giro,
    chamadas, desvio medio carregado (pos-decisao),
    total de F pago, adiamentos, chamadas caras
    (F_t > 1,5 * fbar, regua fixa da grade) e desvio
    maximo carregado pos-decisao."""
    nav, delta, turnover, calls = S, -S, 0.0, 0
    dev_sum, fixed_paid, dev_max = 0.0, 0.0, 0.0
    adiamentos, caras, esperado, resets = 0, 0, 0, 0
    for t, (r, lam, fixed) in enumerate(
            zip(rets, lams, fixeds, strict=True)):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return (0.0, turnover, calls, dev_sum / DAYS,
                    fixed_paid, adiamentos, caras, dev_max,
                    resets)
        delta_pre = delta * (1.0 + r)
        desvio = abs(delta_pre + nav_new)
        trade = lam * (-nav_new - delta_pre)
        gatilho = abs(trade) if tipo == "trade" else desvio
        dispara = (t % cadencia == 0
                   and (banda == 0.0
                        or gatilho >= banda * nav_new
                        or (teto_desvio > 0.0
                            and desvio >= teto_desvio
                            * nav_new)))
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
            lam_eff = lam
            if lam_banda > 0.0:
                lam_eff = max(lam_eff, lam_banda)
            if residuo_banda > 0.0 and banda > 0.0 \
                    and desvio > 0.0:
                lam_alvo_b = 1.0 - (residuo_banda * banda
                                    * nav_new / desvio)
                lam_eff = max(lam_eff,
                              min(1.0, lam_alvo_b))
            if residuo_abs > 0.0 and desvio > 0.0:
                lam_alvo_u = 1.0 - (residuo_abs
                                    * nav_new / desvio)
                lam_eff = max(lam_eff,
                              min(1.0, lam_alvo_u))
            if (teto_desvio > 0.0
                    and desvio >= teto_desvio * nav_new):
                resets += 1
                if residuo_abs_teto > 0.0:
                    lam_alvo_t = 1.0 - (residuo_abs_teto
                                        * nav_new / desvio)
                    lam_eff = max(lam_eff,
                                  min(1.0, lam_alvo_t))
                elif residuo_teto > 0.0:
                    lam_alvo = 1.0 - (residuo_teto
                                      * teto_desvio
                                      * nav_new / desvio)
                    lam_eff = max(lam_eff,
                                  min(1.0, lam_alvo))
                elif lam_teto > 0.0:
                    lam_eff = max(lam_eff, lam_teto)
            trade = lam_eff * (-nav_new - delta_pre)
            calls += 1
            if cara_medida:
                caras += 1
            turnover += abs(trade)
            fixed_paid += fixed
            delta = delta_pre + trade
            nav = (nav_new - fixed
                   - (rates[t] if rates is not None
                      else rate) * abs(trade)
                   - impacto * trade * trade / (fatias * nav_new)
                   - impacto_raiz * nav_new
                   * (abs(trade) / nav_new) ** 1.5
                   / math.sqrt(fatias)
                   - impacto_exp * nav_new
                   * (abs(trade) / nav_new) ** expoente
                   * (perm + (1.0 - perm)
                      / fatias ** (expoente - 1.0)))
            if nav <= 0:
                return (0.0, turnover, calls, dev_sum / DAYS,
                        fixed_paid, adiamentos, caras, dev_max,
                        resets)
        dev_now = abs(delta + nav) / nav
        dev_sum += dev_now
        dev_max = max(dev_max, dev_now)
    return (nav, turnover, calls, dev_sum / DAYS,
            fixed_paid, adiamentos, caras, dev_max, resets)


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
#  limiar, teto, cadencia, teto_desvio, lam_teto)
_PARES = [(0.09, 0.15), (0.09, 0.20), (0.09, 0.25)]
# tupla: nome, espec, banda, tipo, espera, limiar,
# teto, cadencia, teto_desvio, lam_teto,
# residuo_teto, lam_banda, residuo_banda,
# residuo_abs, residuo_abs_teto
def _regra(nome, b, d, residuo_teto=0.0,
           residuo_abs=0.0, residuo_abs_teto=0.0):
    return (f"W10L10BT{int(b*100)}D{int(d*100)}{nome}",
            (10, 0.10), b, "trade", 0, 1.5, 0.20, 1, d,
            0.0, residuo_teto, 0.0, 0.0,
            residuo_abs, residuo_abs_teto)


RULES = [("L1", None, 0.0, "trade", 0, 1.5, 0.20, 1, 0.0,
          0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
] + [
         _regra("UT675", b, d, residuo_abs_teto=0.0675)
         for b, d in _PARES] + [
         _regra("UT45", 0.09, 0.20,
                residuo_abs_teto=0.045),
         _regra("UT45", 0.09, 0.25,
                residuo_abs_teto=0.045),
         _regra("A75", 0.09, 0.20, residuo_teto=0.75),
         ("ORABT3", "oracle", 0.03, "trade", 0,
          1.5, 0.20, 1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
          0.0)]
SHAPES = ["GEOM", "MIN25", "FIXO"]

assert lam_rampa(-0.10) == 0.25
assert lam_rampa(0.0) == 1.0
assert abs(lam_rampa(-0.05) - 0.625) < 1e-12
_chk = random.Random(153)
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
# largura extrema: salto +6% tem trade de 12,8% do
# NAV -- BT12 chama, BT15/BT18 nao. Salto +10% tem
# trade de 22,2% -- BT18 chama. Sem movimento,
# nenhuma banda chama e o desvio maximo e zero;
# BT15 no salto +6% carrega desvio maximo de 12,8%.
_bt12 = run(_jump6, _lams1, _fs6, fbar=10.0,
            banda=0.12, tipo="trade")
_bt15 = run(_jump6, _lams1, _fs6, fbar=10.0,
            banda=0.15, tipo="trade")
_bt18 = run(_jump10, _lams1, _fs10, fbar=10.0,
            banda=0.18, tipo="trade")
assert _bt12[2] == 1 and _bt15[2] == 0
assert _bt18[2] == 1
assert abs(_bt15[7] - 0.1277) < 0.001
_flat = run([0.0] * DAYS, _lams1, [0.0] * DAYS,
            banda=0.03, tipo="trade")
assert _flat[2] == 0 and _flat[7] == 0.0
# banda larga com espera: salto +6% QUAD dispara
# BT6 com F caro -- E1 1,0x/20% adia e paga F=0.
_bt6e1 = run(_jump6, _lams1, _fs6, fbar=10.0,
             banda=0.06, tipo="trade", espera=1,
             limiar=1.0, teto=0.20)
assert _bt6e1[5] == 1 and _bt6e1[2] == 1
assert _bt6e1[4] == 0.0

# hibrido BT9+teto: salto +6% com lambda=0,25 tem
# trade de 3,2% do NAV (BT9 nao chama) mas desvio
# de 12,8% -- teto 15% nao chama, teto 10% chama e
# o desvio pos-decisao fica em 0,75*12,8% = 9,6%
# (trade parcial nao zera). Salto +10% lambda=0,25:
# desvio 22,2%, teto 20% chama, pos ~16,7%.
_lams025 = [0.25] * DAYS
_bt9l = run(_jump6, _lams025, _fs6, fbar=10.0,
            banda=0.09, tipo="trade")
_bt9d15 = run(_jump6, _lams025, _fs6, fbar=10.0,
              banda=0.09, tipo="trade", teto_desvio=0.15)
_bt9d10 = run(_jump6, _lams025, _fs6, fbar=10.0,
              banda=0.09, tipo="trade", teto_desvio=0.10)
assert _bt9l[2] == 0 and _bt9d15[2] == 0
assert _bt9d10[2] == 1
assert abs(_bt9d10[7] - 0.0958) < 0.002
_bt9d20 = run(_jump10, _lams025, _fs10, fbar=10.0,
              banda=0.09, tipo="trade", teto_desvio=0.20)
assert _bt9d20[2] == 1
assert abs(_bt9d20[7] - 0.1667) < 0.002
# piso baixo/adaptativo no teto: salto +10%
# lambda=0,25, BT9D20: desvio pre-chamada 22,2%
# do NAV. Q25 nao reforca (lambda da rampa ja e
# 0,25; pos ~16,7%, igual ao parcial), Q35 deixa
# ~14,4%, Q50 ~11,1%. Adaptativo A75 mira residuo
# de 75% do teto (pos 15,0%), A50 mira 50% (pos
# 10,0%, lambda 0,55). Salto +20%: desvio 50% do
# NAV; A50/A75 mantem o residuo em 10,0%/15,0%
# (lambda 0,80/0,70) enquanto Q50 deixa 25,0% --
# (o F pago no dia soma ao desvio pos-decisao);
# acima do teto, entao o Q50 dispara de novo no
# dia seguinte (2 chamadas/disparos contra 1).
# Lambda 0,90 acima do alvo A75: vale a rampa
# (pos ~2,2%). Salto +6% lambda=0,625, BT6D20
# A50: a banda dispara mas o desvio 12,8% < teto
# 20% -- sem reforco, pos ~4,8%, disparos=0.
for _q, _esperado in [(0.25, 0.1667), (0.35, 0.1444),
                      (0.50, 0.1111)]:
    _rq = run(_jump10, _lams025, _fs10, fbar=10.0,
              banda=0.09, tipo="trade", teto_desvio=0.20,
              lam_teto=_q)
    assert _rq[2] == 1 and _rq[8] == 1
    assert abs(_rq[7] - _esperado) < 0.002, (_q, _rq[7])
for _a, _esperado in [(0.50, 0.10), (0.75, 0.15)]:
    _ra = run(_jump10, _lams025, _fs10, fbar=10.0,
              banda=0.09, tipo="trade", teto_desvio=0.20,
              residuo_teto=_a)
    assert _ra[2] == 1 and _ra[8] == 1
    assert abs(_ra[7] - _esperado) < 0.002, (_a, _ra[7])
_jump20 = [0.20] + [0.0] * (DAYS - 1)
_fs20 = fixed_series(_jump20, 10.0, "QUAD")
for _kw, _esperado, _chamadas in [
        ({"lam_teto": 0.50}, 0.2557, 2),
        ({"residuo_teto": 0.50}, 0.1050, 1),
        ({"residuo_teto": 0.75}, 0.1552, 1)]:
    _r20 = run(_jump20, _lams025, _fs20, fbar=10.0,
               banda=0.09, tipo="trade",
               teto_desvio=0.20, **_kw)
    assert _r20[2] == _chamadas and _r20[8] == _chamadas
    assert abs(_r20[7] - _esperado) < 0.002, (_kw, _r20[7])
_lams090 = [0.90] * DAYS
_r90 = run(_jump10, _lams090, _fs10, fbar=10.0,
           banda=0.09, tipo="trade", teto_desvio=0.20,
           residuo_teto=0.75)
assert abs(_r90[7] - 0.0222) < 0.002
_lams0625 = [0.625] * DAYS
_bt6d20r = run(_jump6, _lams0625, _fs6, fbar=10.0,
               banda=0.06, tipo="trade", teto_desvio=0.20,
               residuo_teto=0.50)
assert _bt6d20r[2] == 1 and _bt6d20r[8] == 0
assert abs(_bt6d20r[7] - 0.0479) < 0.002
# residuo fino: salto +20% lambda=0,25, BT9D20:
# desvio 50% do NAV. A90 mira residuo 18,0%
# (lambda 0,64; F do dia soma ~0,5 ponto) e nao
# re-dispara no dia parado seguinte; A100 mira
# 20,0%, o F empurra acima do teto e re-dispara
# (2 chamadas). Salto +10%: alvo A90 (lambda
# 0,19) abaixo da rampa 0,25 -- vale a rampa,
# pos ~16,7%, igual ao parcial.
for _kw, _esperado, _chamadas in [
        ({"residuo_teto": 0.90}, 0.185, 1),
        ({"residuo_teto": 1.00}, 0.205, 2)]:
    _r20b = run(_jump20, _lams025, _fs20, fbar=10.0,
                banda=0.09, tipo="trade",
                teto_desvio=0.20, **_kw)
    assert _r20b[2] == _chamadas, (_kw, _r20b)
    assert abs(_r20b[7] - _esperado) < 0.003, (_kw, _r20b[7])
_r10a90 = run(_jump10, _lams025, _fs10, fbar=10.0,
              banda=0.09, tipo="trade", teto_desvio=0.20,
              residuo_teto=0.90)
assert abs(_r10a90[7] - 0.1667) < 0.002
# reforco na banda: salto +6% lambda=0,625, BT6D20:
# a banda chama com desvio 12,8% < teto 20% -- o
# piso so-teto Q75 nao reforca (pos ~4,8%, igual ao
# parcial), o Q75B reforca toda chamada (pos
# 0,25*12,8% ~3,2%) e o Q50B nao morde (rampa
# 0,625 > piso). Salto +10% lambda=0,25, BT9D20:
# teto dispara e Q50B = Q50 (pos ~11,1%).
for _kw, _esperado in [({"lam_teto": 0.75}, 0.0479),
                       ({"lam_banda": 0.75}, 0.0319),
                       ({"lam_banda": 0.50}, 0.0479)]:
    _rb = run(_jump6, _lams0625, _fs6, fbar=10.0,
              banda=0.06, tipo="trade", teto_desvio=0.20,
              **_kw)
    assert _rb[2] == 1 and _rb[8] == 0
    assert abs(_rb[7] - _esperado) < 0.002, (_kw, _rb[7])
_rb10 = run(_jump10, _lams025, _fs10, fbar=10.0,
            banda=0.09, tipo="trade", teto_desvio=0.20,
            lam_banda=0.50)
assert _rb10[2] == 1 and _rb10[8] == 1
assert abs(_rb10[7] - 0.1111) < 0.002

# largura com reforco: salto +6% lambda=0,625,
# desvio 12,8% do NAV, trade parcial 8,0% -- BT6D20
# chama e o Q75B deixa ~3,2%; BT15D20/BT18D20 nao
# chamam (trade < banda, desvio < teto) e carregam
# os 12,8%. Salto +10% lambda=0,25, desvio 22,2%:
# o teto chama em qualquer largura; BT18D20
# parcial deixa ~16,7%, Q75B deixa ~5,6% (dose
# so no teto, porque fora dele q=0,75 < 18/20).
_bt6q75b = run(_jump6, _lams0625, _fs6, fbar=10.0,
               banda=0.06, tipo="trade", teto_desvio=0.20,
               lam_banda=0.75)
assert _bt6q75b[2] == 1 and _bt6q75b[8] == 0
assert abs(_bt6q75b[7] - 0.0319) < 0.002
for _banda_larga in (0.15, 0.18):
    _larga = run(_jump6, _lams0625, _fs6, fbar=10.0,
                 banda=_banda_larga, tipo="trade",
                 teto_desvio=0.20, lam_banda=0.90)
    assert _larga[2] == 0 and _larga[8] == 0
    assert abs(_larga[7] - 0.1277) < 0.001
_bt18p = run(_jump10, _lams025, _fs10, fbar=10.0,
             banda=0.18, tipo="trade", teto_desvio=0.20)
_bt18q75b = run(_jump10, _lams025, _fs10, fbar=10.0,
                banda=0.18, tipo="trade",
                teto_desvio=0.20, lam_banda=0.75)
assert _bt18p[2] == 1 and _bt18p[8] == 1
assert abs(_bt18p[7] - 0.1667) < 0.002
assert _bt18q75b[2] == 1 and _bt18q75b[8] == 1
assert abs(_bt18q75b[7] - 0.0556) < 0.002
# teto extremo: salto +6% lambda=0,625, desvio
# 12,8% do NAV -- BT6D15 chama pela banda (trade
# 8,0%) sem disparo de teto e o Q75B deixa ~3,2%;
# BT15D15 nao chama (trade 8,0% < banda 15%,
# desvio < teto 15%) e carrega 12,8%. Salto +10%
# lambda=0,25, desvio 22,2%: BT15D25/BT18D25
# chamam pela banda sem disparo (desvio < teto
# 25%) e o trade parcial de 5,6% tambem nao alcanca
# a banda -- nem chamam e carregam 22,2%;
# BT6D15 dispara o teto e o A75 mira residuo de
# 75% de 15% = 11,25% pos-decisao.
_bt6d15 = run(_jump6, _lams0625, _fs6, fbar=10.0,
              banda=0.06, tipo="trade", teto_desvio=0.15,
              lam_banda=0.75)
assert _bt6d15[2] == 1 and _bt6d15[8] == 0
assert abs(_bt6d15[7] - 0.0319) < 0.002
_bt15d15 = run(_jump6, _lams0625, _fs6, fbar=10.0,
               banda=0.15, tipo="trade", teto_desvio=0.15,
               lam_banda=0.75)
assert _bt15d15[2] == 0 and _bt15d15[8] == 0
assert abs(_bt15d15[7] - 0.1277) < 0.001
for _banda_larga, _teto_largo in ((0.15, 0.25),
                                  (0.18, 0.25)):
    _larga25 = run(_jump10, _lams025, _fs10, fbar=10.0,
                   banda=_banda_larga, tipo="trade",
                   teto_desvio=_teto_largo,
                   lam_banda=0.75)
    assert _larga25[2] == 0 and _larga25[8] == 0
    assert abs(_larga25[7] - 0.2222) < 0.002
_bt6d15a75 = run(_jump10, _lams025, _fs10, fbar=10.0,
                 banda=0.06, tipo="trade",
                 teto_desvio=0.15, residuo_teto=0.75)
assert _bt6d15a75[2] == 1 and _bt6d15a75[8] == 1
assert abs(_bt6d15a75[7] - 0.1125) < 0.003
# residuo adaptativo na banda: salto +6%
# lambda=0,625, BT6D20, desvio 12,8% do NAV --
# parcial deixa ~4,8%, Q75B ~3,2%, A75B mira
# 75% da banda (4,5%), A50B mira 3,0%. Salto
# +10% lambda=0,25, BT9D20, desvio 22,2%: A75
# so-teto mira 15,0%, A75B mira 6,75% (75% da
# banda de 9%), Q75B deixa ~5,6%. Salto +20%
# lambda=0,25, desvio 50%: A75B segue mirando
# 6,75% (1 chamada) onde Q75B deixa ~12,5% --
# acima do cruzamento de 27% a dose adaptativa
# e a mais forte. BT15D20 A75B no salto +6%
# nem chama (trade 8,0% < banda 15%).
for _kw, _esperado in [({}, 0.0479),
                       ({"lam_banda": 0.75}, 0.0319),
                       ({"residuo_banda": 0.75,
                         "residuo_teto": 0.75}, 0.045),
                       ({"residuo_banda": 0.50,
                         "residuo_teto": 0.75}, 0.030)]:
    _rab = run(_jump6, _lams0625, _fs6, fbar=10.0,
               banda=0.06, tipo="trade",
               teto_desvio=0.20, **_kw)
    assert _rab[2] == 1 and _rab[8] == 0
    assert abs(_rab[7] - _esperado) < 0.003, (_kw, _rab[7])
for _kw, _esperado in [({"residuo_teto": 0.75}, 0.15),
                       ({"residuo_banda": 0.75,
                         "residuo_teto": 0.75}, 0.0675),
                       ({"lam_banda": 0.75}, 0.0556)]:
    _rab10 = run(_jump10, _lams025, _fs10, fbar=10.0,
                 banda=0.09, tipo="trade",
                 teto_desvio=0.20, **_kw)
    assert _rab10[2] == 1 and _rab10[8] == 1
    assert abs(_rab10[7] - _esperado) < 0.003, (_kw, _rab10[7])
for _kw, _esperado in [({"residuo_banda": 0.75,
                         "residuo_teto": 0.75}, 0.0675),
                       ({"lam_banda": 0.75}, 0.125)]:
    _rab20 = run(_jump20, _lams025, _fs20, fbar=10.0,
                 banda=0.09, tipo="trade",
                 teto_desvio=0.20, **_kw)
    assert _rab20[2] == 1, (_kw, _rab20)
    assert abs(_rab20[7] - _esperado) < 0.006, (_kw, _rab20[7])
_rab15 = run(_jump6, _lams0625, _fs6, fbar=10.0,
             banda=0.15, tipo="trade", teto_desvio=0.20,
             residuo_banda=0.75, residuo_teto=0.75)
assert _rab15[2] == 0 and abs(_rab15[7] - 0.1277) < 0.001
# alvo absoluto: salto +6% lambda=0,625, desvio
# 12,8% do NAV -- BT6D20U45 mira 4,5% (identico
# ao A75B no BT6), BT6D20U675 mira 6,75% (dose
# mais fraca, mas a rampa 0,625 ja deixa ~4,8% --
# o alvo fraco nao morde e vale a rampa), BT6D20
# U90 idem. Salto +10% lambda=0,25, BT9D20,
# desvio 22,2%: U675 mira 6,75% (identico ao
# A75B no BT9), U45 mira 4,5%, U90 mira 9,0%.
# Salto +20% lambda=0,25, BT15D20, desvio 50%:
# A75B mira 11,25% (75% da banda larga), U675
# mira 6,75% (dose forte desacoplada), U90 9,0%.
for _kw, _esperado in [({"residuo_abs": 0.045,
                         "residuo_teto": 0.75}, 0.045),
                       ({"residuo_abs": 0.0675,
                         "residuo_teto": 0.75}, 0.0479),
                       ({"residuo_abs": 0.09,
                         "residuo_teto": 0.75}, 0.0479)]:
    _ru = run(_jump6, _lams0625, _fs6, fbar=10.0,
              banda=0.06, tipo="trade",
              teto_desvio=0.20, **_kw)
    assert _ru[2] == 1 and _ru[8] == 0
    assert abs(_ru[7] - _esperado) < 0.003, (_kw, _ru[7])
for _kw, _esperado in [({"residuo_abs": 0.0675,
                         "residuo_teto": 0.75}, 0.0675),
                       ({"residuo_abs": 0.045,
                         "residuo_teto": 0.75}, 0.045),
                       ({"residuo_abs": 0.09,
                         "residuo_teto": 0.75}, 0.09)]:
    _ru10 = run(_jump10, _lams025, _fs10, fbar=10.0,
                banda=0.09, tipo="trade",
                teto_desvio=0.20, **_kw)
    assert _ru10[2] == 1 and _ru10[8] == 1
    assert abs(_ru10[7] - _esperado) < 0.003, (_kw, _ru10[7])
for _kw, _esperado in [({"residuo_banda": 0.75,
                         "residuo_teto": 0.75}, 0.1125),
                       ({"residuo_abs": 0.0675,
                         "residuo_teto": 0.75}, 0.0675),
                       ({"residuo_abs": 0.09,
                         "residuo_teto": 0.75}, 0.09)]:
    _ru20 = run(_jump20, _lams025, _fs20, fbar=10.0,
                banda=0.15, tipo="trade",
                teto_desvio=0.20, **_kw)
    assert _ru20[2] == 1, (_kw, _ru20)
    assert abs(_ru20[7] - _esperado) < 0.006, (_kw, _ru20[7])
# alvo absoluto so no teto / escalonado: salto
# +6% lambda=0,25, banda 3% (chama sem teto),
# desvio 12,8% do NAV -- parcial e UT675 deixam
# ~9,6% (UT nao morde fora do teto), U675 mira
# 6,75%, U90T45 mira 9,0% (degrau da banda).
# Salto +10% lambda=0,25, BT9D20, desvio 22,2%
# (teto dispara): A75 mira 15,0%, UT675/U675
# miram 6,75%, UT45/U90T45 miram 4,5% (degrau do
# teto manda). Identidade: UT15 = A75 no salto
# +20% (15% do NAV = 75% do teto de 20%).
for _kw, _esperado in [({}, 0.0958),
                       ({"residuo_abs_teto": 0.0675},
                        0.0958),
                       ({"residuo_abs": 0.0675}, 0.0675),
                       ({"residuo_abs": 0.09,
                         "residuo_abs_teto": 0.045},
                        0.09)]:
    _rt = run(_jump6, _lams025, _fs6, fbar=10.0,
              banda=0.03, tipo="trade",
              teto_desvio=0.20, **_kw)
    assert _rt[2] == 1 and _rt[8] == 0
    assert abs(_rt[7] - _esperado) < 0.003, (_kw, _rt[7])
for _kw, _esperado in [({"residuo_teto": 0.75}, 0.15),
                       ({"residuo_abs_teto": 0.0675},
                        0.0675),
                       ({"residuo_abs": 0.0675}, 0.0675),
                       ({"residuo_abs_teto": 0.045}, 0.045),
                       ({"residuo_abs": 0.09,
                         "residuo_abs_teto": 0.045},
                        0.045)]:
    _rt10 = run(_jump10, _lams025, _fs10, fbar=10.0,
                banda=0.09, tipo="trade",
                teto_desvio=0.20, **_kw)
    assert _rt10[2] == 1 and _rt10[8] == 1
    assert abs(_rt10[7] - _esperado) < 0.003, (_kw, _rt10[7])
_ut15 = run(_jump20, _lams025, _fs20, fbar=10.0,
            banda=0.09, tipo="trade", teto_desvio=0.20,
            residuo_abs_teto=0.15)
_a75_20 = run(_jump20, _lams025, _fs20, fbar=10.0,
              banda=0.09, tipo="trade", teto_desvio=0.20,
              residuo_teto=0.75)
assert _ut15 == _a75_20
# teto != 20% com alvo absoluto: salto +10%
# lambda=0,25, desvio 22,2% do NAV -- BT9D15
# dispara o teto e UT675 mira 6,75%, A75 mira
# 11,25% (75% de 15%); BT9D25 nao dispara (22,2%
# < 25%) e o trade parcial de 5,6% nao alcanca a
# banda de 9% -- nem chama, carrega 22,2%, com ou
# sem UT45 (alvo so morde no disparo). Salto +20%
# lambda=0,25, desvio 50%: identidades UT1125 =
# A75 a teto 15% e UT1875 = A75 a teto 25%.
for _kw, _esperado in [({"residuo_abs_teto": 0.0675},
                        0.0675),
                       ({"residuo_teto": 0.75}, 0.1125),
                       ({"residuo_abs_teto": 0.045}, 0.045)]:
    _rd15 = run(_jump10, _lams025, _fs10, fbar=10.0,
                banda=0.09, tipo="trade",
                teto_desvio=0.15, **_kw)
    assert _rd15[2] == 1 and _rd15[8] == 1
    assert abs(_rd15[7] - _esperado) < 0.003, (_kw, _rd15[7])
for _kw in ({}, {"residuo_abs_teto": 0.045}):
    _rd25 = run(_jump10, _lams025, _fs10, fbar=10.0,
                banda=0.09, tipo="trade",
                teto_desvio=0.25, **_kw)
    assert _rd25[2] == 0 and _rd25[8] == 0
    assert abs(_rd25[7] - 0.2222) < 0.002
for _teto_x, _alvo_x in ((0.15, 0.1125), (0.25, 0.1875)):
    _utx = run(_jump20, _lams025, _fs20, fbar=10.0,
               banda=0.09, tipo="trade",
               teto_desvio=_teto_x,
               residuo_abs_teto=_alvo_x)
    _a75x = run(_jump20, _lams025, _fs20, fbar=10.0,
                banda=0.09, tipo="trade",
                teto_desvio=_teto_x, residuo_teto=0.75)
    assert _utx == _a75x, (_teto_x, _utx, _a75x)
# identidade de c: salto unico +10%, lambda=0,25,
# BT9D20UT675 -- chamadas/giro independem de c e o
# NAV cai exatamente c * giro (uma chamada so)
_c0 = run([0.10] + [0.0] * 89, [0.25] * 90,
          [0.0] * 90, banda=0.09, teto_desvio=0.20,
          residuo_abs_teto=0.0675, rate=0.0)
_c40 = run([0.10] + [0.0] * 89, [0.25] * 90,
           [0.0] * 90, banda=0.09, teto_desvio=0.20,
           residuo_abs_teto=0.0675, rate=0.0040)
assert _c0[2] == _c40[2] == 1
assert abs(_c0[1] - _c40[1]) < 1e-9
assert abs((_c0[0] - _c40[0]) - 0.0040 * _c0[1]) < 1e-6
# identidade de gamma: salto unico +10% (NAV pre-custo
# US$ 81.000), c=10 bps -- gamma=0 e o linear exato;
# gamma=0,08 nao muda chamadas/giro e o NAV cai
# exatamente gamma * giro^2 / 81.000 a mais
_g0 = run([0.10] + [0.0] * 89, [0.25] * 90,
          [0.0] * 90, banda=0.09, teto_desvio=0.20,
          residuo_abs_teto=0.0675, rate=0.0010,
          impacto=0.0)
_g8 = run([0.10] + [0.0] * 89, [0.25] * 90,
          [0.0] * 90, banda=0.09, teto_desvio=0.20,
          residuo_abs_teto=0.0675, rate=0.0010,
          impacto=0.08)
assert _g0[2] == _g8[2] == 1
assert abs(_g0[1] - _g8[1]) < 1e-9
assert abs((_g0[0] - _g8[0])
           - 0.08 * _g0[1] ** 2 / 81_000.0) < 1e-6
# trade maior paga taxa extra maior: dobrar o giro
# quadruplica o impacto (mesmo NAV pre-custo)
assert abs(0.08 * (2 * _g0[1]) ** 2 / 81_000.0
           - 4 * 0.08 * _g0[1] ** 2 / 81_000.0) < 1e-9
# identidade de fatias: mesmo salto, gamma=0,08,
# n=4 -- chamadas/giro iguais e o NAV cai exatamente
# gamma*giro^2/(4*81.000) a mais que o linear;
# n=1 reproduz _g8 exato
_n4 = run([0.10] + [0.0] * 89, [0.25] * 90,
          [0.0] * 90, banda=0.09, teto_desvio=0.20,
          residuo_abs_teto=0.0675, rate=0.0010,
          impacto=0.08, fatias=4)
_n1 = run([0.10] + [0.0] * 89, [0.25] * 90,
          [0.0] * 90, banda=0.09, teto_desvio=0.20,
          residuo_abs_teto=0.0675, rate=0.0010,
          impacto=0.08, fatias=1)
assert _n1 == _g8
assert _n4[2] == _g0[2] == 1
assert abs(_n4[1] - _g0[1]) < 1e-9
assert abs((_g0[0] - _n4[0])
           - 0.08 * _g0[1] ** 2 / (4 * 81_000.0)) < 1e-6
# fatiar mais nunca custa mais impacto (s=0):
# NAV monotono em n no salto unico
_navs_n = [run([0.10] + [0.0] * 89, [0.25] * 90,
               [0.0] * 90, banda=0.09, teto_desvio=0.20,
               residuo_abs_teto=0.0675, rate=0.0010,
               impacto=0.08, fatias=_n)[0]
           for _n in FATIAS]
assert _navs_n == sorted(_navs_n)
# identidade raiz: kappa casado a trade=10% do NAV
# iguala o quadratico; a 5% a raiz cobra mais, a
# 20% cobra menos (razao sqrt(0,10/x)). No salto
# unico +10%, NAV cai exatamente
# kappa*NAVpre*(giro/NAVpre)^1,5/sqrt(n).
def _custo_quad(_g, _x):
    return _g * _x * _x


def _custo_raiz(_g, _x, _m=X_REF):
    return _g * math.sqrt(_m) * _x ** 1.5


for _m in (0.05, 0.10, 0.20):
    # casamento exato a trade = m; razao sqrt(m/x)
    assert abs(_custo_raiz(0.08, _m, _m)
               - _custo_quad(0.08, _m)) < 1e-15
    for _x in (0.05, 0.10, 0.20):
        assert abs(_custo_raiz(0.08, _x, _m)
                   / _custo_quad(0.08, _x)
                   - math.sqrt(_m / _x)) < 1e-12
# kappa cresce com m: casar mais alto encarece a raiz
# em todo trade; R05 < R10 < R20 ponto a ponto
for _x in (0.03, 0.10, 0.25):
    assert (_custo_raiz(0.08, _x, 0.05)
            < _custo_raiz(0.08, _x, 0.10)
            < _custo_raiz(0.08, _x, 0.20))
_kappa8 = 0.08 * math.sqrt(X_REF)
_rz1 = run([0.10] + [0.0] * 89, [0.25] * 90,
           [0.0] * 90, banda=0.09, teto_desvio=0.20,
           residuo_abs_teto=0.0675, rate=0.0010,
           impacto_raiz=_kappa8, fatias=1)
_rz4 = run([0.10] + [0.0] * 89, [0.25] * 90,
           [0.0] * 90, banda=0.09, teto_desvio=0.20,
           residuo_abs_teto=0.0675, rate=0.0010,
           impacto_raiz=_kappa8, fatias=4)
assert _rz1[2] == _rz4[2] == 1
assert abs(_rz1[1] - _g0[1]) < 1e-9
assert abs((_g0[0] - _rz1[0])
           - _kappa8 * 81_000.0
           * (_g0[1] / 81_000.0) ** 1.5) < 1e-6
assert abs((_g0[0] - _rz4[0])
           - (_g0[0] - _rz1[0]) / 2.0) < 1e-6
# fatiar a raiz nunca custa mais (s=0): NAV
# monotono em n; e a economia n=4 da raiz e menor
# que a do quadratico casado no mesmo salto
_navs_rz = [run([0.10] + [0.0] * 89, [0.25] * 90,
                [0.0] * 90, banda=0.09, teto_desvio=0.20,
                residuo_abs_teto=0.0675, rate=0.0010,
                impacto_raiz=_kappa8, fatias=_n)[0]
            for _n in FATIAS]
assert _navs_rz == sorted(_navs_rz)
# identidade do expoente: casamento exato a
# trade=m=10% nos tres alfas; razao contra a
# quadratica (m/x)^(2-alfa); alfa menor cobra mais
# abaixo de m e menos acima; fatiar por n corta o
# custo por n^(alfa-1) (n=4: 1/2, ~0,354, 1/4)
def _custo_alfa(_g, _x, _a, _m=X_REF):
    return _g * _m ** (2.0 - _a) * _x ** _a


for _a in (1.50, 1.75, 2.00):
    assert abs(_custo_alfa(0.08, X_REF, _a)
               - _custo_quad(0.08, X_REF)) < 1e-15
    for _x in (0.05, 0.10, 0.20):
        assert abs(_custo_alfa(0.08, _x, _a)
                   / _custo_quad(0.08, _x)
                   - (X_REF / _x) ** (2.0 - _a)) < 1e-12
for _x in (0.03, 0.05):
    assert (_custo_alfa(0.08, _x, 1.50)
            > _custo_alfa(0.08, _x, 1.75)
            > _custo_alfa(0.08, _x, 2.00))
for _x in (0.15, 0.25):
    assert (_custo_alfa(0.08, _x, 1.50)
            < _custo_alfa(0.08, _x, 1.75)
            < _custo_alfa(0.08, _x, 2.00))
for _a in (1.50, 1.75, 2.00):
    _coef = 0.08 * X_REF ** (2.0 - _a)
    _e1 = run([0.10] + [0.0] * 89, [0.25] * 90,
              [0.0] * 90, banda=0.09, teto_desvio=0.20,
              residuo_abs_teto=0.0675, rate=0.0010,
              impacto_exp=_coef, expoente=_a, fatias=1)
    _e4 = run([0.10] + [0.0] * 89, [0.25] * 90,
              [0.0] * 90, banda=0.09, teto_desvio=0.20,
              residuo_abs_teto=0.0675, rate=0.0010,
              impacto_exp=_coef, expoente=_a, fatias=4)
    assert _e1[2] == _e4[2] == 1
    assert abs((_g0[0] - _e1[0])
               - _coef * 81_000.0
               * (_g0[1] / 81_000.0) ** _a) < 1e-6
    assert abs((_g0[0] - _e4[0])
               - (_g0[0] - _e1[0])
               / 4.0 ** (_a - 1.0)) < 1e-6
# identidade do permanente sob alfa<2: n=1 qualquer
# p igual; p=1 qualquer n igual a n=1; a p=0,5 o
# custo e coef*NAVpre*x^alfa*(0,5+0,5/n^(alfa-1))
for _a in (1.50, 1.75):
    _coef = 0.08 * X_REF ** (2.0 - _a)
    _base = run([0.10] + [0.0] * 89, [0.25] * 90,
                [0.0] * 90, banda=0.09, teto_desvio=0.20,
                residuo_abs_teto=0.0675, rate=0.0010,
                impacto_exp=_coef, expoente=_a, fatias=1,
                perm=0.0)
    for _p in (0.25, 0.5, 0.75, 1.0):
        _r = run([0.10] + [0.0] * 89, [0.25] * 90,
                 [0.0] * 90, banda=0.09, teto_desvio=0.20,
                 residuo_abs_teto=0.0675, rate=0.0010,
                 impacto_exp=_coef, expoente=_a, fatias=1,
                 perm=_p)
        assert _r == _base
    for _n in (4, 8, 16, 32, 64, 128):
        _r = run([0.10] + [0.0] * 89, [0.25] * 90,
                 [0.0] * 90, banda=0.09, teto_desvio=0.20,
                 residuo_abs_teto=0.0675, rate=0.0010,
                 impacto_exp=_coef, expoente=_a, fatias=_n,
                 perm=1.0)
        assert _r == _base
        for _p in (0.25, 0.5, 0.75):
            _rp = run([0.10] + [0.0] * 89, [0.25] * 90,
                      [0.0] * 90, banda=0.09,
                      teto_desvio=0.20,
                      residuo_abs_teto=0.0675,
                      rate=0.0010,
                      impacto_exp=_coef, expoente=_a,
                      fatias=_n, perm=_p)
            _fator = _p + (1.0 - _p) / _n ** (_a - 1.0)
            assert abs((_g0[0] - _rp[0])
                       - _coef * 81_000.0
                       * (_g0[1] / 81_000.0) ** _a
                       * _fator) < 1e-6
            assert _base[0] < _rp[0]
# identidade do casamento m sob alfa<2: casamento
# exato a trade=m; coeficiente escala com
# (m/0,10)^(2-alfa) em qualquer trade; no salto
# unico o NAV cai coef*NAVpre*x^alfa*fator(p,n)
for _a in (1.50, 1.75):
    for _m in (0.05, 0.10, 0.20):
        assert abs(_custo_alfa(0.08, _m, _a, _m)
                   - _custo_quad(0.08, _m)) < 1e-15
        for _x in (0.03, 0.13, 0.25):
            assert abs(_custo_alfa(0.08, _x, _a, _m)
                       / _custo_alfa(0.08, _x, _a, 0.10)
                       - (_m / 0.10) ** (2.0 - _a)) < 1e-12
        _coef = 0.08 * _m ** (2.0 - _a)
        _rm = run([0.10] + [0.0] * 89, [0.25] * 90,
                  [0.0] * 90, banda=0.09, teto_desvio=0.20,
                  residuo_abs_teto=0.0675, rate=0.0010,
                  impacto_exp=_coef, expoente=_a, fatias=4,
                  perm=0.5)
        _fator = 0.5 + 0.5 / 4.0 ** (_a - 1.0)
        assert abs((_g0[0] - _rm[0])
                   - _coef * 81_000.0
                   * (_g0[1] / 81_000.0) ** _a
                   * _fator) < 1e-6
for _a in (1.50, 1.75):
    for _g in (0.04, 0.16):
        for _x in (0.03, 0.10, 0.25):
            assert abs(_custo_alfa(_g, _x, _a, 0.10)
                       / _custo_alfa(0.08, _x, _a, 0.10)
                       - _g / 0.08) < 1e-12
# identidade do c de estresse: media incondicional
# de c_t = cbar nos dois cenarios w>0 (amostra
# grande, tolerancia de amostragem); w=0 identico
# ao c fixo; salto unico +10% LIN w=1 cobra
# exatamente cbar*|r|/E|r| sobre o giro (giro
# identico ao c fixo, NAV difere so pelo termo).
_rs_c = [math.exp(_chk.gauss(0.0, SIGMA)
                  - SIGMA ** 2 / 2.0) - 1.0
         for _ in range(200_000)]
for _kind, _w in (("LIN", 1.0), ("QUAD", 1.0)):
    _mc = statistics.mean(
        rate_series(_rs_c, 10, _kind, _w))
    assert abs(_mc - 0.001) < 0.00003, (_kind, _w, _mc)
assert rate_series([0.05, -0.02], 10, "LIN", 0.0) == [0.001, 0.001]
_jump_c = [0.10] + [0.0] * 89
_rfix = run(_jump_c, [0.25] * 90, [0.0] * 90,
            banda=0.09, teto_desvio=0.20,
            residuo_abs_teto=0.0675, rate=0.001)
_rlin = run(_jump_c, [0.25] * 90, [0.0] * 90,
            banda=0.09, teto_desvio=0.20,
            residuo_abs_teto=0.0675,
            rates=rate_series(_jump_c, 10, "LIN", 1.0))
_eff = 0.001 * 0.10 / E_ABS_R
assert _rfix[1] == _rlin[1]
assert abs((_rfix[0] - _rlin[0])
           - (_eff - 0.001) * _rfix[1]) < 1e-9
_rquad = run(_jump_c, [0.25] * 90, [0.0] * 90,
             banda=0.09, teto_desvio=0.20,
             residuo_abs_teto=0.0675,
             rates=rate_series(_jump_c, 10, "QUAD", 1.0))
_effq = 0.001 * 0.01 / E_R2
assert abs((_rfix[0] - _rquad[0])
           - (_effq - 0.001) * _rfix[1]) < 1e-9
add("T153-S1", "sanidade rampa phi_hat=-0,05",
    lam_rampa(-0.05), 0.625)
add("T153-S2", "sanidade salto +6% QUAD Fbar=10 F pago "
    "BT3 US$ (extra=F pago BT3E1 US$)",
    _bt3[4], _e1[4])

# celulas redundantes fora: n=1 com p>0 (= P00 n=1
# do mesmo alfa/c). Restam 3 celulas por alfa/c
# (n=1 P00; n=4 P00/P50), 18 combinacoes
# alfa x c x p/n no total.
COMBOS = [(0.0, "A200M10P00", 0.0, 2.0, 0.0, 0.10,
           "CONST", 1, (0, "FIXO", 0.0))] + [
    (f, forma, g, xref, perm, mval, mode, n, cscen)
    for f in FBARS
    for forma, g, xref, perm, mval in FORMAS
    for mode in MODES for n in FATIAS
    for cscen in C_SCEN
    if not (perm > 0.0 and n == 1)]

for shape in SHAPES:
    rng = random.Random(153)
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
        _lam_cache = {}
        for name, spec, *_resto in RULES:
            if spec is None:
                lam_by_rule[name] = [1.0] * DAYS
            elif spec == "oracle":
                lam_by_rule[name] = [0.25 if p < 0 else 1.0
                                     for p in phis]
            elif spec in _lam_cache:
                lam_by_rule[name] = _lam_cache[spec]
            else:
                hs = hats_for(seen, spec[0])
                if name == "W10L10BT3" and not paths:
                    assert abs(hs[0] - phi_hat(
                        seen[WARM + 1 - 10:WARM + 1])) < 1e-9
                lam_by_rule[name] = [lam_rampa(h, spec[1])
                                     for h in hs]
                _lam_cache[spec] = lam_by_rule[name]
        paths.append((rets, lam_by_rule))
        switches.append(sum(1 for i in range(1, DAYS)
                            if phis[i] != phis[i - 1]))
        neg_frac.append(sum(1 for v in phis if v < 0) / DAYS)
    print(f"forma {shape} caminhos prontos", flush=True)
    add(f"T153-{shape}-TROCAS",
        f"forma {shape} media 30d trocas medianas em 90d "
        f"(extra=fracao mediana de dias phi<0)",
        statistics.median(switches), statistics.median(neg_frac))
    # results[combo, regra] = (navs, giros, chamadas,
    #   desvios, F medio/chamada, adiamentos, caras,
    #   desvio maximo carregado)
    results = {}
    _fixed_cache, _rates_cache = {}, {}
    for fbar, forma, gamma, xref, perm, mval, mode, nfat, cscen in COMBOS:
        if (fbar, mode) not in _fixed_cache:
            _fixed_cache[(fbar, mode)] = [
                fixed_series(rets, fbar, mode)
                for rets, _l in paths]
        fixed_by_path = _fixed_cache[(fbar, mode)]
        if (mode, cscen) not in _rates_cache:
            _rates_cache[(mode, cscen)] = [
                None if mode == "CONST" else
                rate_series(rets, *cscen)
                for rets, _l in paths]
        rates_by_path = _rates_cache[(mode, cscen)]
        for name, _spec, banda, tipo, espera, limiar, teto, cadencia, teto_desvio, lam_teto, residuo_teto, lam_banda, residuo_banda, residuo_abs, residuo_abs_teto in RULES:
            navs, turns, calls, devs, avgf = [], [], [], [], []
            waits, expens, devmaxs, resets_l = [], [], [], []
            for (rets, lam_by_rule), fixeds, rates in zip(
                    paths, fixed_by_path, rates_by_path, strict=True):
                nav, turn, nc, dev, fpaid, nw, ne, dmax, nres = run(
                    rets, lam_by_rule[name], fixeds,
                    fbar=fbar,
                    impacto_exp=gamma
                    * mval ** (2.0 - xref),
                    expoente=xref, perm=perm,
                    fatias=nfat,
                    rates=rates,
                    banda=banda, tipo=tipo, espera=espera,
                    limiar=limiar, teto=teto,
                    cadencia=cadencia,
                    teto_desvio=teto_desvio,
                    lam_teto=lam_teto,
                    residuo_teto=residuo_teto,
                    lam_banda=lam_banda,
                    residuo_banda=residuo_banda,
                    residuo_abs=residuo_abs,
                    residuo_abs_teto=residuo_abs_teto)
                navs.append(nav)
                turns.append(turn)
                calls.append(nc)
                devs.append(dev)
                avgf.append(fpaid / nc if nc else 0.0)
                waits.append(nw)
                expens.append(ne / nc if nc else 0.0)
                devmaxs.append(dmax)
                resets_l.append(nres)
            results[((fbar, forma, gamma, xref, perm, mval, mode, nfat, cscen), name)] = (
                navs, turns, calls, devs, avgf, waits, expens,
                devmaxs, resets_l)
    for fbar, forma, gamma, xref, perm, mval, mode, nfat, cscen in COMBOS:
        cbps, ckind, cw = cscen
        tag = (f"{mode}-F{int(fbar):02d}{forma}"
               f"G{int(round(gamma * 100)):02d}N{nfat}"
               f"{c_code(cbps, ckind, cw)}")
        base_med = statistics.median(
            results[((fbar, forma, gamma, xref, perm, mval, mode, nfat, cscen), "L1")][0])
        oracle_med = statistics.median(
            results[((fbar, forma, gamma, xref, perm, mval, mode, nfat, cscen), "ORABT3")][0])
        for name, _spec, *_resto in RULES:
            navs, turns, calls, devs, avgf, waits, expens, devmaxs, resets_l = \
                results[((fbar, forma, gamma, xref, perm, mval, mode, nfat, cscen), name)]
            med = statistics.median(navs)
            beat = sum(1 for a, b in zip(
                navs, results[((fbar, forma, gamma, xref, perm, mval, mode, nfat, cscen), "L1")][0], strict=True)
                if a > b) / PATHS
            captura = ((med - base_med)
                       / (oracle_med - base_med)
                       if abs(oracle_med - base_med) > 1e-9
                       else 0.0)
            base_name = name.split("E1L")[0] if "E1L" in name else name
            gross = results[((0.0, "A200M10P00", 0.0, 2.0, 0.0, 0.10, "CONST", 1, (0, "FIXO", 0.0)), base_name)][0]
            drag = statistics.median(
                [g - n for g, n in zip(gross, navs, strict=True)])
            add(f"T153-{shape}-{tag}-{name}",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} mediana NAV liquida {name} US$ "
                f"(extra=vence L1 diario mesmo modo)",
                med, beat)
            add(f"T153-{shape}-{tag}-{name}T",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} giro mediano {name} US$ "
                f"(extra=captura liquida vs ORABT3 mesmo modo)",
                statistics.median(turns), captura)
            add(f"T153-{shape}-{tag}-{name}D",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} arrasto mediano {name} US$ "
                f"(extra=arrasto/NAV inicial)",
                drag, drag / S)
            add(f"T153-{shape}-{tag}-{name}C",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} chamadas medianas em 90d {name} "
                f"(extra=desvio medio carregado)",
                statistics.median(calls),
                statistics.median(devs))
            add(f"T153-{shape}-{tag}-{name}G",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} F medio pago por chamada {name} US$ "
                f"(extra=F medio/Fbar)",
                statistics.median(avgf),
                statistics.median(avgf) / fbar if fbar else 0.0)
            add(f"T153-{shape}-{tag}-{name}W",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} adiamentos medianos em 90d {name} "
                f"(extra=fracao de chamadas caras)",
                statistics.median(waits),
                statistics.median(expens))
            add(f"T153-{shape}-{tag}-{name}M",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} desvio maximo carregado mediano "
                f"{name} (extra=p90 do desvio maximo)",
                statistics.median(devmaxs),
                statistics.quantiles(devmaxs, n=10)[8])
            add(f"T153-{shape}-{tag}-{name}H",
                f"forma {shape} gas {mode} Fbar=US$ {fbar}/chamada "
                f"cmedio={cbps}bps cforma={ckind} w={cw} forma={forma} gammaeq={gamma} m={mval} p={perm} fatias={nfat} disparos de teto medianos em 90d {name} "
                f"(extra=disparos/chamadas medianas)",
                statistics.median(resets_l),
                statistics.median(resets_l)
                / statistics.median(calls)
                if statistics.median(calls) else 0.0)

# ponto de equilibrio s* por fatia extra: razao de
# medianas (economia de NAV mediano de n contra n=1
# no mesmo p / ((n-1) * chamadas medianas em n));
# acima de s* por ordem extra, fatiar nao paga.
_by_key = {r["key"]: r for r in rows}
for _shape in SHAPES:
    for _fbar in FBARS:
        for _forma, _gamma, _xref, _perm, _mval in FORMAS:
            for _mode in MODES:
             for _cscen in C_SCEN:
                for _name in [r[0] for r in RULES
                              if r[0] != "ORABT3"]:
                    _base_forma = _forma[:-3] + "P00"
                    _base = _by_key[
                        f"T153-{_shape}-{_mode}"
                        f"-F{int(_fbar):02d}{_base_forma}"
                        f"G{int(round(_gamma * 100)):02d}"
                        f"N1{c_code(*_cscen)}-{_name}"]
                    for _n in FATIAS[1:]:
                        _tag = (f"T153-{_shape}-{_mode}"
                                f"-F{int(_fbar):02d}{_forma}"
                                f"G{int(round(_gamma * 100)):02d}"
                                f"N{_n}{c_code(*_cscen)}-{_name}")
                        if _perm == 1.0:
                            # identidade: p=1, n irrelevante
                            _eco = 0.0
                            _calls = float(_by_key[
                                f"T153-{_shape}-{_mode}"
                                f"-F{int(_fbar):02d}"
                                f"{_base_forma}"
                                f"G{int(round(_gamma * 100)):02d}"
                                f"N1{c_code(*_cscen)}-{_name}C"]["valor_usd"])
                        else:
                            _eco = (float(
                                _by_key[_tag]["valor_usd"])
                                - float(_base["valor_usd"]))
                            _calls = float(
                                _by_key[_tag + "C"]["valor_usd"])
                        _be = (_eco / ((_n - 1) * _calls)
                               if _calls else 0.0)
                        add(_tag + "BE",
                            f"forma {_shape} gas {_mode} "
                            f"Fbar=US$ {_fbar}/chamada cmedio={_cscen[0]}bps "
                            f"cforma={_cscen[1]} w={_cscen[2]} "
                            f"impacto={_forma} "
                            f"gammaeq={_gamma} m={_mval} fatias={_n} "
                            f"equilibrio s* por fatia extra "
                            f"{_name} US$ (extra=economia de "
                            f"NAV mediano vs n=1 US$)",
                            _be, _eco)
# chaves unicas: sufixo H (disparos) nao colide
# com o nome da regra de reset (sufixo R)
assert len({r["key"] for r in rows}) == len(rows)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t153_c_estresse.csv")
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
      "identidades de c-estresse, gamma, fatias, raiz, "
      "expoente, permanente e termo linear no salto "
      "unico -- custo pelo fator p+(1-p)/n^(alfa-1) "
      "em alfa 1,5/1,75, casamento exato a "
      "trade=m=10%, media de c_t=cbar e termo "
      "exato cbar*|r|/E|r| no salto +10%, "
      "n=1 qualquer p igual, "
      "custo a p=0,5 pelo fator "
      "0,5+0,5/n^(alfa-1); LIN/QUAD mesmo F medio; "
      "BT9D15UT675 mira 6,75% e A75 mira 11,25% no "
      "salto +10%, BT9D25 nao chama no salto +10% "
      "com ou sem UT45)")

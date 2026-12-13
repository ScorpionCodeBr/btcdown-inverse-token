#!/usr/bin/env python3
"""
T31 — front-running do rebalanceamento: o trade mais previsivel do
mercado precisa ser executado na hora marcada?

Premissa questionada: o pacote section-10 reancora em lote semanal,
em horario conhecido, com tamanho e direcao calculaveis por qualquer
um (NAV e preco sao publicos on-chain). O ajuste de delta e
deterministico: se o BTC andou r na epoca, o short precisa mudar
2*|r| do NAV (nocional atual NAV*(1+r), alvo NAV*(1-r)). Quem sabe
disso pode negociar na frente do vault e vender de volta para ele —
o custo aparece como slippage, nao como taxa, e nenhum cenario do
repo quantificava front-running/MEV (lacuna registrada no
DECISOES_TESES_1_4_7.md). A T31 pergunta quanto custa a
previsibilidade e o que cada defesa cobra em troca.

Mecanica modelada (diaria, 364 dias = 52 epocas semanais, NAV0 =
US$ 90.000, colateral USDC, short 1x o NAV, funding +5,6%/ano sobre
o nocional — baseline M2; preco dentro do dia interpolado
geometricamente para execucoes fracionarias):
- Em cada fronteira semanal, delta-alvo = E/P - Q (BTC). So o delta
  negocia (ajuste, nao liquidacao cheia — ponto da T20).
- Custo de um trade de nocional N, fracao q = N/E_ancora (NAV no
  inicio da epoca que gerou o delta; r de +-10% => q = 20%, r de
  +60% => q = 120% — o trade pode ser maior que o NAV restante):
  taxa = N * (s + (i + f) * q), s = 0,015% maker (tier 0
  Hyperliquid, fato do repo), i = 1% impacto proprio e f = 1%
  extracao de front-running, ambos ILUSTRATIVOS (grade, nao
  cotacao: a profundidade real e o M4; num vault de US$ 90 mil
  nenhum dos dois morde — a tese e de escala).
- SEM_FR (regua): imediato, so s. Teto do que qualquer defesa pode
  recuperar.
- FIXO (desenho atual): imediato e previsivel, s + (i+f)*q.
- PRIVADO: imediato via fluxo privado/commit-reveal, s + i*q — o
  front-running some, o impacto proprio fica. Exige suporte da
  venue e troca previsibilidade publica por confianca no canal.
- ALEAT: horario sorteado na janela de 1 dia (modelado no meio,
  +0,5 dia, com o Q velho ate la), extracao cai a 25% de f
  (grade ilustrativa), impacto cheio.
- TWAP7: 7 fatias iguais nas primeiras 24h apos a fronteira; cada
  fatia paga s + (i+f)*(q/7) (impacto decai entre fatias em horas
  — hipotese forte), e o Q chega ao alvo em 1 dia. Janela maior
  que isso deixa de ser defesa de execucao e vira mudanca de
  produto (epoca efetiva mais longa, T17/T23).
- LEILAO (RFQ): imediato, spread fixo ilustrativo de 0,10% do
  nocional, sem termo em q — o market maker internaliza impacto e
  front-running e cobra o spread em qualquer tamanho.

O preco das defesas com atraso (ALEAT/TWAP7) e deriva de exposicao:
depois de um rally o vault fica short demais ate executar, depois
de um crash, short de menos. Em tendencia que continua, atraso
perde dos dois lados; em reversao, atraso ganha. A tabela mede os
dois regimes com os mesmos parametros.

Ressalvas: i, f, o fator 25% do ALEAT e o spread do LEILAO sao
grades sem fonte (nenhum e cotacao; M4 decide); caminhos a mao sem
historia real (M9); funding constante (M8: funding e front-running
pioram juntos no estresse, nao modelado); decaimento de impacto
entre fatias do TWAP assumido, nao medido; sorteio verificavel
(VRF/commit) e suporte a fluxo privado na venue nao desenhados;
fronteira de liquidacao otimista (E <= 0), sem margem de
manutencao; mint/resgate no meio da janela de execucao nao
desenhado; o adversario e passivo (extrai f*q) — nao ataca o
oraculo nem forca o disparo.
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
FUNDING = 0.056          # baseline 2026 (M2)
S_MAKER = 0.00015        # 0,015% maker tier 0 (fato do repo)
IMPACT = 0.01            # i ilustrativo
FRONTRUN = 0.01          # f ilustrativo
ALEAT_FACTOR = 0.25      # fracao de f que sobra no horario sorteado
RFQ_SPREAD = 0.001       # 0,10% do nocional, ilustrativo
DAYS = 364
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t31_frontrun.csv")

VARIANTS = ["sem_fr", "fixo", "privado", "aleat", "twap7", "leilao"]


def trade_rate(variant, q):
    if variant == "sem_fr":
        return S_MAKER
    if variant == "fixo":
        return S_MAKER + (IMPACT + FRONTRUN) * q
    if variant == "privado":
        return S_MAKER + IMPACT * q
    if variant == "aleat":
        return S_MAKER + (IMPACT + ALEAT_FACTOR * FRONTRUN) * q
    if variant == "twap7":
        # q ja e a fracao da fatia (1/7 do delta)
        return S_MAKER + (IMPACT + FRONTRUN) * q
    if variant == "leilao":
        return RFQ_SPREAD
    raise ValueError(variant)


def frontrun_part(variant, q, notional):
    """Parcela do custo atribuivel a extracao (nao a impacto/taxa)."""
    if variant in ("fixo", "twap7"):
        return notional * FRONTRUN * q
    if variant == "aleat":
        return notional * ALEAT_FACTOR * FRONTRUN * q
    return 0.0


def schedule(variant, delta_qty, epoch_day):
    """Lista (dia_fracionario, qty BTC a somar ao short)."""
    if abs(delta_qty) < 1e-12:
        return []
    if variant in ("sem_fr", "fixo", "privado", "leilao"):
        return [(float(epoch_day), delta_qty)]
    if variant == "aleat":
        return [(epoch_day + 0.5, delta_qty)]
    if variant == "twap7":
        return [(epoch_day + (k + 0.5) / 7.0, delta_qty / 7.0)
                for k in range(7)]
    raise ValueError(variant)


def run(daily_returns, variant):
    """(NAV final, custo total de execucao, extracao front-run,
    turnover total em nocional)."""
    equity, qty, price = NAV0, NAV0 / P0, P0
    anchor = equity  # NAV no inicio da epoca corrente
    events = []  # (tempo, qty, ancora) pendentes
    cost_total = extract_total = turnover = 0.0
    # Linha do tempo: fronteiras de dia + eventos de execucao.
    # Em cada fronteira semanal (dia 7, 14, ...) o delta-alvo e
    # calculado e agendado; eventos no mesmo instante executam
    # antes do movimento seguinte.
    t = 0.0
    day = 0
    while day < DAYS:
        # Execucoes agendadas para <= inicio do dia atual + fracao:
        # processa o dia em subpassos ate cada evento e ate o fim.
        targets = sorted(e[0] for e in events
                         if day < e[0] < day + 1)
        stops = targets + [float(day + 1)]
        for stop in stops:
            dt = stop - t
            if dt > 0:
                r_day = daily_returns[day]
                new_price = price * (1.0 + r_day) ** dt
                equity -= qty * (new_price - price)
                equity += qty * price * FUNDING * dt / DAYS
                price = new_price
                t = stop
                if equity <= 0.0:
                    return 0.0, cost_total, extract_total, turnover
            due = [e for e in events if abs(e[0] - stop) < 1e-9]
            events = [e for e in events if abs(e[0] - stop) >= 1e-9]
            for _, dq, ev_anchor in due:
                notional = abs(dq) * price
                q = notional / ev_anchor
                cost = notional * trade_rate(variant, q)
                equity -= cost
                cost_total += cost
                extract_total += frontrun_part(variant, q, notional)
                turnover += notional
                qty += dq
                if equity <= 0.0:
                    return 0.0, cost_total, extract_total, turnover
        day += 1
        if day % 7 == 0 and day < DAYS:
            delta = equity / price - qty
            ev = schedule(variant, delta, day)
            # Imediato: executa ja na fronteira.
            for when, dq in ev:
                if when == float(day):
                    notional = abs(dq) * price
                    q = notional / anchor
                    cost = notional * trade_rate(variant, q)
                    equity -= cost
                    cost_total += cost
                    extract_total += frontrun_part(variant, q, notional)
                    turnover += notional
                    qty += dq
                else:
                    events.append((when, dq, anchor))
            anchor = equity
    return max(equity, 0.0), cost_total, extract_total, turnover


def weekly_daily(weekly_returns):
    """Retornos semanais -> diarios geometricos (364 dias)."""
    out = []
    for r in weekly_returns:
        out.extend([(1.0 + r) ** (1.0 / 7.0) - 1.0] * 7)
    assert len(out) == DAYS
    return out


def paths():
    flat = [0.0] * 52
    volatile = [0.10, -0.10 / 1.10] * 26
    small = [0.02, -0.02 / 1.02] * 26
    crash = [-0.10] * 13 + [0.0] * 39
    slide = [-0.02] * 52
    rally = [0.02] * 52
    rally_fast = [0.10] * 7 + [0.0] * 45
    ambush = [0.60] + [0.0] * 51
    return [
        ("T31-A", "Flat 52w", weekly_daily(flat)),
        ("T31-B", "Volatile +10%/-9.09% wk x52", weekly_daily(volatile)),
        ("T31-C", "Small sideways +-2% wk x52", weekly_daily(small)),
        ("T31-D", "Crash -10%/wk x13, flat", weekly_daily(crash)),
        ("T31-E", "Slide -2%/wk x52", weekly_daily(slide)),
        ("T31-F", "Rally +2%/wk x52", weekly_daily(rally)),
        ("T31-G", "Rally fast +10%/wk x7, flat", weekly_daily(rally_fast)),
        ("T31-H", "Ambush +60% wk1, flat", weekly_daily(ambush)),
    ]


def rows():
    out = []
    for key, label, daily in paths():
        r = {v: run(daily, v) for v in VARIANTS}
        out.append({
            "key": key, "path": label,
            **{f"{v}_usd": f"{r[v][0]:.2f}" for v in VARIANTS},
            "fixo_cost_usd": f"{r['fixo'][1]:.2f}",
            "fixo_extract_usd": f"{r['fixo'][2]:.2f}",
            "fixo_turnover_usd": f"{r['fixo'][3]:.2f}",
        })
    return out


def self_checks():
    by_key = {k: d for k, _, d in paths()}
    # Plano: delta so nasce do funding acumulado; todas as variantes
    # ficam a poucos dolares umas das outras e acima do NAV0.
    a = {v: run(by_key["T31-A"], v)[0] for v in VARIANTS}
    assert all(v > NAV0 for v in a.values())
    assert max(a.values()) - min(a.values()) < 25.0
    # Delta de uma epoca: r=+10% => trade de 2*10% = 20% do NAV da
    # ancora (antes de funding/custos). Checa via turnover da
    # emboscada: r=+60% => delta de 120% do NAV0 sobre o NAV
    # restante de 36.000 (q > 1: o trade e maior que o vault).
    _, _, _, turn_h = run(by_key["T31-H"], "fixo")
    assert turn_h > NAV0  # 1,2 * 90.000 menos funding/custos da semana
    # Ordem de custo no volatil entre os imediatos: regua >=
    # privado >= fixo. ALEAT/TWAP atrasam: no volatil (reversao
    # semanal) o atraso em si ganha, entao podem passar da regua —
    # defesa com atraso e aposta de regime, nao so execucao.
    b = {v: run(by_key["T31-B"], v)[0] for v in VARIANTS}
    assert b["sem_fr"] >= b["privado"] >= b["fixo"]
    assert b["aleat"] >= b["fixo"] and b["twap7"] >= b["fixo"]
    # Extracao: FIXO extrai, PRIVADO/LEILAO/SEM_FR nao, ALEAT extrai
    # menos que FIXO no mesmo caminho.
    ext = {v: run(by_key["T31-B"], v)[2] for v in VARIANTS}
    assert ext["fixo"] > ext["aleat"] > 0.0
    assert ext["privado"] == ext["leilao"] == ext["sem_fr"] == 0.0
    # Atraso em tendencia: no rally rapido, TWAP7 (Q velho short
    # demais a semana inteira) termina abaixo do FIXO apesar de
    # pagar menos slippage por fatia.
    g = {v: run(by_key["T31-G"], v)[0] for v in VARIANTS}
    assert g["twap7"] < g["fixo"]


def main():
    self_checks()
    data = rows()
    fields = (["key", "path"] + [f"{v}_usd" for v in VARIANTS] +
              ["fixo_cost_usd", "fixo_extract_usd",
               "fixo_turnover_usd"])
    print(f"{'path':<34} | " + " | ".join(f"{v:>11}" for v in VARIANTS))
    print("-" * 118)
    for r in data:
        print(f"{r['path']:<34} | " + " | ".join(
            f"{float(r[f'{v}_usd']):>11,.2f}" for v in VARIANTS))
    print()
    for r in data:
        print(f"{r['path']:<34} FIXO custo total US$ "
              f"{float(r['fixo_cost_usd']):>10,.2f} (extracao US$ "
              f"{float(r['fixo_extract_usd']):>9,.2f}), turnover US$ "
              f"{float(r['fixo_turnover_usd']):>12,.2f}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    print(f"\nSaved to {RESULTS_PATH}")
    print("Self-checks: OK (flat variants within US$25; ambush delta "
          "turnover > NAV0; sem_fr >= privado/aleat >= fixo volatile; "
          "extraction only fixo/aleat/twap; twap7 lag loses fast rally)")


if __name__ == "__main__":
    main()

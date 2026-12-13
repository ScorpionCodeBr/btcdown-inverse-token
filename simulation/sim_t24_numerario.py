#!/usr/bin/env python3
"""
T24 — o numerario: "-1x" medido em dolar ou em BTC?

Premissa questionada: o alvo -1x do DOWN e definido em dolar
(NAV_usd cai 1% quando o BTC sobe 1% no periodo), mas o deposito e o
resgate sao em BTC. Medido no numerario de quem deposita, o produto
atual nao e -1x: e aproximadamente -2x perto da ancora. Numa semana
de -10% do BTC, o pacote secao 10 (USDC, short 1x, semanal) devolve
fator de resgate (1-r)/(1+r) = 1,2222 (+22,22% em BTC); numa semana
de +10%, 0,8182 (-18,18% em BTC). A T24 pergunta: e se a ancora for
em BTC — resgate semanal exatamente -1x em BTC,
resgate = resgate0 * (2 - P/P0), zerando a +100% na semana e com
teto de 2x o resgate por semana quando P -> 0?

A aritmetica que decide: o NAV em dolar dessa promessa e
NAV = P * resgate0 * (2 - P/P0), ou seja fator semanal em dolar
(1+r)(1-r) = 1 - r^2. Em dolar ela NUNCA ganha numa semana: -50% e
+50% dao o mesmo NAV (US$ 67.500 sobre US$ 90.000). Nao e um token
inverso em dolar; e um acumulador linear de BTC. E o hedge muda de
natureza: o delta na ancora e zero (dNAV/dP = resgate0*(2-2P/P0)),
fica long conforme o BTC cai e short conforme sobe — payoff concavo
(gamma curto), que posicao estatica nenhuma replica: exige trading
dinamico ou opcoes. E o hedge delta diario nao replica: ele
super-replica. O erro discreto por passo e -0,5*V''*(dP)^2 > 0 para
payoff concavo, logo o hedge vence o alvo na oscilacao e no salto
(delta inicial zero nao perde o salto) — nao entrega a promessa, e
um negocio de gamma comprado disfarcado. O preco aparece na
continuacao: depois de re-hedgear short no topo, um segundo salto
mata o caixa (dois saltos de +60% na mesma semana zeram o hedge), e
o delta short cresce sem teto com o preco (margem nao modelada).

Trilhas (semanal, 52 semanas, NAV0 = US$ 90.000, BTC US$ 90.000,
resgate inicial 1 BTC):
  PACOTE  secao 10: fator USD (1-r) - 0,03% maker + funding
          5,6%/ano/52 sobre o nocional 1x; r >= +100% zera (terminal).
  ALVO    ancora em BTC exata, sem custo (teto teorico): fator de
          resgate (1-r), NAV_usd = resgate * P; r >= +100% zera.
  HEDGE   tentativa de replicar o ALVO com delta diario: posicao
          delta = resgate0*(2-2P/P0) BTC via perp, caixa em dolar,
          custo maker 0,015% sobre o nocional negociado a cada
          ajuste, funding assinado sobre delta*P (long paga, short
          recebe, 5,6%/ano/365 por dia). Reancora toda semana com
          resgate0 = NAV/P. Retorno semanal dividido em 7 passos
          diarios iguais, exceto emboscada/queda, que sao salto de
          1 dia seguido de plano (o hedge nao ajusta dentro do salto).

Ressalvas: caminhos a mao, sem historia real (M9); funding constante
(M8); fronteira de liquidacao otimista (fechamento semanal/diario,
sem manutencao/taxas/intradia); o HEDGE assume execucao maker diaria
sem fallback (M4) e margem infinita para o delta (a +60% o delta e
-1,2 BTC por BTC depositado e cresce sem teto no modelo); ALVO sem
custo e teto, nao produto — quem vende o payoff concavo cobra o
gamma, e esse preco nao esta modelado (comparar T15, puts).
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
SETTLE = 0.0003            # 0,03% do NAV por liquidacao semanal (pacote)
MAKER = 0.00015            # 0,015% sobre nocional negociado (hedge)
FUNDING_ANNUAL = 0.056     # baseline 2026 (M2)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t24_numerario.csv")


def pacote(weekly):
    """Pacote secao 10. Retorna (nav_usd, preco_final)."""
    nav, price = NAV0, P0
    for r in weekly:
        price *= (1.0 + r)
        if nav <= 0.0:
            continue
        if r >= 1.0:
            nav = 0.0
        else:
            # mesma convencao das T20-T22: maker sobre o NAV bruto,
            # funding sobre o nocional da ancora
            gross = nav * (1.0 - r)
            nav = gross * (1.0 - SETTLE) + nav * FUNDING_ANNUAL / 52.0
    return nav, price


def alvo(weekly):
    """Ancora em BTC exata, sem custo. Retorna (resgate_btc, preco)."""
    redeem, price = 1.0, P0
    for r in weekly:
        price *= (1.0 + r)
        if redeem <= 0.0:
            continue
        redeem = 0.0 if r >= 1.0 else redeem * (1.0 - r)
    return redeem, price


def hedge(weekly, jump_weeks=(), daily_override=None):
    """Delta hedge diario do alvo em BTC. Retorna (nav_usd, preco).

    daily_override: lista (por semana) de retornos diarios explicitos,
    para caminhos cuja semana fecha plana mas oscila dentro dela —
    e ai que o gamma curto sangra; dividir o retorno semanal em 7
    passos iguais e um caminho suave e favorece o hedge.
    """
    nav, price = NAV0, P0
    for wk, r in enumerate(weekly):
        if nav <= 0.0:
            price *= (1.0 + r)
            continue
        anchor_price = price
        redeem0 = nav / price
        if daily_override is not None:
            daily = daily_override[wk]
        elif wk in jump_weeks:
            daily = [r] + [0.0] * 6
        else:
            step = (1.0 + r) ** (1.0 / 7.0) - 1.0
            daily = [step] * 7
        delta = 0.0  # delta na ancora e zero por construcao
        for dr in daily:
            new_price = price * (1.0 + dr)
            nav += delta * (new_price - price)                 # PnL perp
            nav -= delta * new_price * FUNDING_ANNUAL / 365.0  # funding
            price = new_price
            target_delta = redeem0 * (2.0 - 2.0 * price / anchor_price)
            nav -= abs(target_delta - delta) * price * MAKER
            delta = target_delta
            if nav <= 0.0:
                nav = 0.0
                break
    return nav, price


def paths():
    flat = [0.0] * 52
    # Semana fecha plana, mas oscila +5%/-4,76% dentro dela (3 ciclos
    # + 1 dia plano): pacote e alvo veem semana plana; o hedge sangra.
    whipsaw_week = [0.05, -1.0 / 21.0] * 3 + [0.0]
    return [
        ("T24-A", "Flat 52w", flat, (), None),
        ("T24-B", "Sideways +5%/-4.76% 52w", [0.05, -1.0 / 21.0] * 26, (), None),
        ("T24-C", "Volatile +10%/-9.09% 52w", [0.10, -1.0 / 11.0] * 26, (), None),
        ("T24-D", "Crash -10%/wk x13, flat", [-0.10] * 13 + [0.0] * 39, (), None),
        ("T24-E", "Rally +5%/wk x13, flat", [0.05] * 13 + [0.0] * 39, (), None),
        ("T24-F", "Ambush +60% wk1 (1d), flat", [0.60] + [0.0] * 51, (0,), None),
        ("T24-G", "Ambush +100% wk1 (1d), flat", [1.00] + [0.0] * 51, (0,), None),
        ("T24-H", "Drop -50% wk1 (1d), flat", [-0.50] + [0.0] * 51, (0,), None),
        ("T24-I", "Rally +2%/wk x52", [0.02] * 52, (), None),
        ("T24-J", "Slide -2%/wk x52", [-0.02] * 52, (), None),
        ("T24-K", "Wide sideways +20%/-16.67% 52w",
         [0.20, -1.0 / 6.0] * 26, (), None),
        ("T24-L", "Intraweek whipsaw, weekly flat 52w", flat, (),
         [whipsaw_week] * 52),
        # Dois saltos de +60% na mesma semana (semanal +156%): alvo e
        # pacote zeram; o hedge sobrevive ao primeiro (delta zero) e
        # morre no segundo, ja re-hedgeado short em -1,2 BTC.
        ("T24-M", "Double jump +60%+60% wk1, flat",
         [1.56] + [0.0] * 51, (),
         [[0.60, 0.60, 0.0, 0.0, 0.0, 0.0, 0.0]] + [[0.0] * 7] * 51),
    ]


def self_checks():
    # Referencia da T24 (1 semana): -50% => resgate 1,5 BTC, NAV 67.500;
    # +50% => resgate 0,5 BTC, NAV 67.500 (simetrico em dolar: 1-r^2);
    # +100% => zero. Pacote na mesma semana: 135k/3 BTC e 45k/0,333 BTC
    # (bruto; aqui com maker+funding, conferido a parte).
    red, price = alvo([-0.50])
    assert abs(red - 1.5) < 1e-12 and abs(red * price - 67_500.0) < 1e-6
    red, price = alvo([0.50])
    assert abs(red - 0.5) < 1e-12 and abs(red * price - 67_500.0) < 1e-6
    red, _ = alvo([1.00])
    assert red == 0.0
    # Fator de resgate do pacote numa semana: (1-r)/(1+r) bruto;
    # -10% => +22,22% em BTC (aprox. -2x no numerario do depositante).
    assert abs((1.10 / 0.90) - 1.2222222222) < 1e-9
    assert abs((0.90 / 1.10) - 0.8181818182) < 1e-9
    # Plano: pacote = numero conhecido das T20-T22; alvo e hedge parados.
    nav, _ = pacote([0.0] * 52)
    assert abs(nav - 93_708.98) < 0.01, nav
    red, price = alvo([0.0] * 52)
    assert red == 1.0 and price == P0
    nav, _ = hedge([0.0] * 52)
    assert abs(nav - NAV0) < 1e-6, nav
    # Salto +100% com delta inicial zero: o hedge NAO zera (erro de
    # replicacao a favor do holder, contra a promessa).
    nav, price = hedge([1.00] + [0.0] * 51, jump_weeks=(0,))
    assert nav > NAV0, nav  # caixa intacto + funding do short pos-salto
    # Super-replicacao: oscilacao intra-semana com semana plana deixa
    # o hedge acima do alvo (erro discreto -0,5*V''*dP^2 > 0)...
    whip = [[0.05, -1.0 / 21.0] * 3 + [0.0]] * 52
    nav, _ = hedge([0.0] * 52, daily_override=whip)
    assert nav > NAV0, nav
    # ...mas dois saltos de +60% na mesma semana zeram o hedge.
    nav, _ = hedge([1.56] + [0.0] * 51,
                   daily_override=[[0.60, 0.60] + [0.0] * 5]
                   + [[0.0] * 7] * 51)
    assert nav == 0.0, nav


def main():
    self_checks()
    rows = []
    print(f"{'path':<34} | {'pacote US$':>12} {'pac BTC':>8} | "
          f"{'alvo US$':>12} {'alvo BTC':>8} | {'hedge US$':>12} {'hed BTC':>8}")
    print("-" * 112)
    for key, label, weekly, jumps, daily_override in paths():
        p_nav, price = pacote(weekly)
        a_red, _ = alvo(weekly)
        h_nav, _ = hedge(weekly, jumps, daily_override)
        a_nav = a_red * price
        rows.append({
            "key": key, "path": label, "preco_final": f"{price:.2f}",
            "pacote_usd": f"{p_nav:.2f}", "pacote_btc": f"{p_nav / price:.4f}",
            "alvo_usd": f"{a_nav:.2f}", "alvo_btc": f"{a_red:.4f}",
            "hedge_usd": f"{h_nav:.2f}", "hedge_btc": f"{h_nav / price:.4f}",
        })
        print(f"{label:<34} | {p_nav:>12,.2f} {p_nav / price:>8.4f} | "
              f"{a_nav:>12,.2f} {a_red:>8.4f} | {h_nav:>12,.2f} "
              f"{h_nav / price:>8.4f}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved to {RESULTS_PATH}")
    print("Self-checks: OK (alvo -50%/+50% => NAV US$ 67,500 both, "
          "redemption 1.5/0.5 BTC; +100% => 0; flat package "
          "US$ 93,708.98; delta hedge does not zero on the +100% jump)")


if __name__ == "__main__":
    main()

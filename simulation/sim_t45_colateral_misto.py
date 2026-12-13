#!/usr/bin/env python3
"""
T45 — Colateral misto: alfa em wBTC, (1-alfa) em USDC.

Premissa questionada: o colateral precisa ser um ativo so? O
desenho atual e alfa=1 (wBTC, short 2x, fronteira de liquidacao
~+50%/periodo); o pacote section-10 e alfa=0 (USDC, short 1x,
fronteira ~+100%, despeg do USDC cenario 25). O meio nunca foi
quantificado — o adendo de DECISOES_TESES_1_4_7.md (cenarios
25-26, item 3) registrou "diversificar o colateral (wBTC + USDC)
seria tese nova". Esta e essa tese.

Modelo (vault de referencia, um periodo):
- NAV inicial US$ 90.000. Colateral: alfa BTC em wBTC +
  (1-alfa)*US$ 90.000 em USDC. Long de alfa, entao o short para
  net -1x e L = 1 + alfa (nocional L*US$ 90.000).
- Payoff bruto IDENTICO para todo alfa (identidade):
      NAV(P) = alfa*P + (1-alfa)*90.000 + L*(90.000 - P)
             = 180.000 - P
  O alfa nao muda a promessa -1x; muda so (a) a fronteira de
  liquidacao, (b) qual despeg morde e quanto, (c) funding/taxas
  sobre o nocional L, (d) swap de resgate e giro de reancora.
- Fronteira (convencao do repo, cenarios 20-22): margem em dolar
  igual ao NAV; a perda do short zera a margem numa alta de
  1/L. alfa=1 -> +50%; alfa=0,5 -> +66,67%; alfa=0 -> +100%.
  Na fronteira, LIQ NAV = 0 (convencao; se o wBTC puder ser
  margem cross na venue, a fronteira muda — T32/M4).
- Despegs com BTC parado (grades): USDC a US$ 0,87 (cenario 25,
  -13% sobre a fatia USDC) e wBTC com desconto de 10% sobre o
  BTC (grade ilustrativa sem fonte: custodio/wrapper; nenhum
  desconto real foi medido). Perda = (1-alfa)*13% ou alfa*10%
  do NAV. Minimax (igualar as duas perdas): alfa* = 13/23 =
  0,5652, pior perda 5,65% do NAV contra 13%/10% nos extremos.
- Funding grade -10 bps/dia sobre o nocional (cenario 7) por
  7 dias e settle maker semanal (2 lados x 0,015% sobre L*NAV)
  escalam com L: alfa maior paga mais carry.
- Resgate total no crash -50% (NAV US$ 135.000 = 3 BTC): o vault
  ja tem alfa BTC; precisa comprar (3-alfa) BTC com o caixa
  (USDC + PnL), swap de (3-alfa)*US$ 45.000 a 100 bps grade
  (cenario 26). Reancora apos o crash: restaurar a fracao alfa
  sobre o NAV novo exige comprar alfa*US$ 90.000 em BTC.

Caveats: desconto do wBTC e grade sem fonte (M4 — medir
wBTC/BTC em estresse; tBTC/cbBTC seriam outros alfas com outros
descontos e decimais, WHITEPAPER secao de riscos); despeg e
desconto simultaneos tabelados, correlacao real desconhecida;
fronteira LIQ=0 e a convencao otimista do repo sem margem de
manutencao; funding constante (M8); mint com deposito em BTC
exige vender (1-alfa) na entrada e o resgate em BTC exige o
swap — custo de giro alem do tabelado nao modelado; caminhos a
mao, sem historia (M9).
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
USDC_DEPEG = 0.13        # cenario 25 (US$ 0,87)
WBTC_DISCOUNT = 0.10     # grade ilustrativa, sem fonte (M4)
FUNDING_BPS_DAY = -10.0  # cenario 7: short paga
MAKER = 0.00015          # 0,015%/lado, grade ja citada
SWAP_BPS = 100.0         # cenario 26, grade de estresse
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t45_colateral_misto.csv")

ALPHAS = [0.0, 0.25, 0.50, 13.0 / 23.0, 0.75, 1.0]


def nav_bruto(alpha, price):
    """Identidade: 180.000 - P para todo alfa."""
    lev = 1.0 + alpha
    return alpha * price + (1.0 - alpha) * NAV0 + lev * (P0 - price)


def fronteira(alpha):
    """Alta que zera a margem em dolar: 1/L."""
    return 1.0 / (1.0 + alpha)


def nav_liq(alpha, price):
    """Convencao do repo: cruzou a fronteira, LIQ NAV = 0."""
    if price / P0 - 1.0 >= fronteira(alpha):
        return 0.0
    return nav_bruto(alpha, price)


def nav_despeg_usdc(alpha):
    return NAV0 - (1.0 - alpha) * USDC_DEPEG * NAV0


def nav_desconto_wbtc(alpha):
    return NAV0 - alpha * WBTC_DISCOUNT * NAV0


def main():
    # Self-checks
    # Identidade do payoff: crash e rally iguais p/ todo alfa.
    for a in ALPHAS:
        assert abs(nav_bruto(a, 45_000.0) - 135_000.0) < 1e-9
        assert abs(nav_bruto(a, 135_000.0) - 45_000.0) < 1e-9
    # Extremos reproduzem o repo: alfa=0 despeg = cenario 25
    # (78.300); alfa=1 fronteira +50% (cenarios 20-22).
    assert nav_despeg_usdc(0.0) == 78_300.0
    assert fronteira(1.0) == 0.50
    assert fronteira(0.0) == 1.00
    assert abs(fronteira(0.5) - 2.0 / 3.0) < 1e-12
    # Minimax: alfa* = 13/23 iguala as duas perdas em 5,65%.
    a_star = USDC_DEPEG / (USDC_DEPEG + WBTC_DISCOUNT)
    assert abs(a_star - 13.0 / 23.0) < 1e-12
    assert abs(nav_despeg_usdc(a_star)
               - nav_desconto_wbtc(a_star)) < 1e-9
    assert abs((NAV0 - nav_despeg_usdc(a_star)) / NAV0
               - 0.13 * 0.10 / 0.23) < 1e-12
    # +60%: alfa<=0,5 sobrevive com 36.000; alfa>=0,75 morre.
    assert nav_liq(0.5, 144_000.0) == 36_000.0
    assert nav_liq(0.75, 144_000.0) == 0.0
    # +70%: so alfa<=0,25 sobrevive (27.000); alfa=0,5 morre.
    assert nav_liq(0.25, 153_000.0) == 27_000.0
    assert nav_liq(0.5, 153_000.0) == 0.0

    print("T45 — Colateral misto: alfa wBTC / (1-alfa) USDC")
    print(f"Vault US$ {NAV0:,.0f}; payoff bruto 180.000-P p/ todo "
          f"alfa; despeg USDC -13% (cenario 25), desconto wBTC "
          f"-10% (grade M4)")
    header = (f"{'alfa':>6} | {'L':>5} | {'fronteira':>9} | "
              f"{'crash-50':>10} | {'alta+60':>10} | {'alta+70':>10} | "
              f"{'despegUSDC':>11} | {'desc.wBTC':>10} | {'pior':>10} | "
              f"{'ambos':>10}")
    print(header)
    print("-" * len(header))
    out = []
    for a in ALPHAS:
        lev = 1.0 + a
        crash = nav_liq(a, 45_000.0)
        alta60 = nav_liq(a, 144_000.0)
        alta70 = nav_liq(a, 153_000.0)
        despeg = nav_despeg_usdc(a)
        desconto = nav_desconto_wbtc(a)
        pior = min(despeg, desconto)
        ambos = NAV0 - ((1.0 - a) * USDC_DEPEG
                        + a * WBTC_DISCOUNT) * NAV0
        funding_semana = (abs(FUNDING_BPS_DAY) / 10_000.0
                          * lev * NAV0 * 7)
        settle_maker = 2 * MAKER * lev * NAV0
        swap_usd = (3.0 - a) * 45_000.0
        swap_custo = swap_usd * SWAP_BPS / 10_000.0
        giro_reancora = a * NAV0
        print(f"{a:>6.4f} | {lev:>5.2f} | {fronteira(a)*100:>8.2f}% | "
              f"{crash:>10,.2f} | {alta60:>10,.2f} | {alta70:>10,.2f} | "
              f"{despeg:>11,.2f} | {desconto:>10,.2f} | {pior:>10,.2f} | "
              f"{ambos:>10,.2f}")
        out.append({
            "key": f"T45-a{a:.4f}",
            "alfa_wbtc": f"{a:.4f}",
            "short_L": f"{lev:.4f}",
            "fronteira_alta_pct": f"{fronteira(a)*100:.2f}",
            "crash_menos50_usd": f"{crash:.2f}",
            "alta_mais60_usd": f"{alta60:.2f}",
            "alta_mais70_usd": f"{alta70:.2f}",
            "despeg_usdc13_usd": f"{despeg:.2f}",
            "desconto_wbtc10_usd": f"{desconto:.2f}",
            "pior_despeg_usd": f"{pior:.2f}",
            "ambos_despegs_usd": f"{ambos:.2f}",
            "funding_semana_menos10bps_usd": f"{funding_semana:.2f}",
            "settle_maker_semanal_usd": f"{settle_maker:.2f}",
            "swap_resgate_crash_usd": f"{swap_usd:.2f}",
            "swap_custo_100bps_usd": f"{swap_custo:.2f}",
            "giro_reancora_crash_usd": f"{giro_reancora:.2f}",
        })

    print("\nCarry e giro por alfa (funding -10 bps/dia x 7d; "
          "settle maker; swap resgate crash a 100 bps; "
          "compra p/ reancorar apos crash):")
    for r in out:
        print(f"  alfa={r['alfa_wbtc']}: funding "
              f"US$ {float(r['funding_semana_menos10bps_usd']):,.2f}/sem, "
              f"settle US$ {float(r['settle_maker_semanal_usd']):,.2f}, "
              f"swap US$ {float(r['swap_resgate_crash_usd']):,.2f} "
              f"(custo US$ {float(r['swap_custo_100bps_usd']):,.2f}), "
              f"giro US$ {float(r['giro_reancora_crash_usd']):,.2f}")
    print(f"\nMinimax alfa* = 13/23 = {a_star:.4f}: pior despeg "
          f"US$ {nav_despeg_usdc(a_star):,.2f} "
          f"(-{(NAV0-nav_despeg_usdc(a_star))/NAV0*100:.2f}% do NAV), "
          f"fronteira +{fronteira(a_star)*100:.2f}%")

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"\nSalvo em {RESULTS_PATH}")


if __name__ == "__main__":
    main()

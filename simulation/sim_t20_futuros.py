#!/usr/bin/env python3
"""
T20 — futuros datados (trimestrais) em vez de perp: quantificacao da
Tese 13 do RELATORIO_VIABILIDADE.md, que existia sem nenhum numero.

Premissa questionada: o carry do short precisa ser funding flutuante
de perp. Num futuro datado nao ha funding: o carry e a BASE
(futuro vs spot) travada na abertura. Em contango (base positiva) o
short VENDE acima do spot e a convergencia no vencimento paga a ele;
em backwardation (base negativa) ele paga. Arbitragem amarra
base ~ funding esperado + juros, entao a T20 nao cria carry gratis:
ela TROCA carry flutuante (funding, 20,1% das horas negativas em
2026) por carry fixo por trimestre, ao preco de venue com futuros
datados liquidos (centralizada, na pratica — Tese 13) e da rolagem.

Tres trilhas, colateral USDC, short 1x (pacote secao 10), passos
semanais, 52 semanas, NAV0 = US$ 90.000:

  PERP     pacote semanal: payoff bruto semanal NAV0*(2 - P/P0),
           maker 0,03% do NAV por liquidacao semanal, funding
           constante +5,6%/ano sobre o nocional 1x (baseline 2026,
           M2; constante aqui — a versao correlacionada e o cenario
           31/M8). Funding nao ressuscita NAV zerado.
  FUT-ADJ  futuro trimestral com ajuste semanal de delta: posicao
           q = NAV/P_anchor BTC; preco do futuro
           F = P * (1 + base_anual * semanas_ate_vencimento/52),
           base decaindo linearmente ate zero no vencimento.
           PnL semanal = q*(F_inicio - F_fim). Taxa maker 0,015%
           so sobre o DELTA negociado (|q_novo - q_velho| * P),
           nao sobre o nocional inteiro. Rolagem trimestral
           (fecha+abre) 0,03% do NAV nas semanas 13/26/39.
  FUT-HOLD mesmo futuro segurado o trimestre inteiro sem ajuste
           (q fixo): a alavancagem deriva como na T17, fronteira de
           margem ~+100% no trimestre. Rolagem igual.

Base padrao da tabela de caminhos: +5,6%/ano (igual ao funding
baseline — a comparacao neutra). A tabela de sensibilidade varia a
base de -10% a +20%/ano no caminho plano e resolve numericamente a
base de equilibrio (FUT-ADJ plano = PERP plano).

Ressalvas: fechamentos semanais (liquidacao intradia invisivel —
frequencia e piso); base decaindo linear e sem saltos (base real
salta em estresse e na rolagem); margem de variacao diaria de venue
centralizada nao modelada; contrato inverso (margem em BTC, payoff
nao-linear) fora; liquidez on-chain de futuro datado nao verificada
(Tese 13 diz que quase nao existe); caminhos a mao, sem historia
real (M9). Nenhum numero aqui e cotacao de base de mercado.
"""

import csv
import os

P0 = 90_000.0
NAV0 = 90_000.0
WEEKS = 52
QUARTER = 13
MAKER_SIDE = 0.00015        # 0,015%/lado (Hyperliquid tier 0)
SETTLE_WEEKLY = 0.0003      # 0,03% do NAV (fecha+abre 1x, pacote)
ROLL_FEE = 0.0003           # fecha+abre 1x na rolagem trimestral
FUNDING_ANNUAL = 0.056      # baseline 2026 sobre o nocional (M2)
BASIS_DEFAULT = 0.056       # base neutra = funding baseline
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t20_futuros.csv")


def fut_price(spot, weeks_to_expiry, basis_annual):
    return spot * (1.0 + basis_annual * weeks_to_expiry / 52.0)


def run_perp(prices):
    nav = NAV0
    for w in range(1, len(prices)):
        if nav <= 0:
            return 0.0
        gross = nav * (2.0 - prices[w] / prices[w - 1])
        if gross <= 0:
            return 0.0  # +100% na semana: terminal, sem funding
        nav = gross * (1.0 - SETTLE_WEEKLY) + nav * FUNDING_ANNUAL / 52.0
    return nav


def run_fut_adj(prices, basis_annual):
    nav = NAV0
    q = nav / prices[0]
    wte = QUARTER
    for w in range(1, len(prices)):
        if nav <= 0:
            return 0.0
        f_start = fut_price(prices[w - 1], wte, basis_annual)
        f_end = fut_price(prices[w], wte - 1, basis_annual)
        nav = nav + q * (f_start - f_end)
        if nav <= 0:
            return 0.0
        # ajuste semanal de delta: taxa so sobre o delta negociado
        q_new = nav / prices[w]
        nav -= MAKER_SIDE * abs(q_new - q) * prices[w]
        q = nav / prices[w]
        wte -= 1
        if wte == 0:
            if w < len(prices) - 1:  # rola (na ultima semana, vence)
                nav *= (1.0 - ROLL_FEE)
                q = nav / prices[w]
            wte = QUARTER
    return nav


def run_fut_hold(prices, basis_annual):
    nav = NAV0
    q = nav / prices[0]
    nav_quarter = nav
    f_quarter = fut_price(prices[0], QUARTER, basis_annual)
    for w in range(1, len(prices)):
        wte = QUARTER - (w % QUARTER)
        if w % QUARTER == 0:
            wte = 0
        nav = nav_quarter + q * (f_quarter - fut_price(prices[w], wte,
                                                       basis_annual))
        if nav <= 0:
            return 0.0
        if w % QUARTER == 0 and w < len(prices) - 1:
            nav *= (1.0 - ROLL_FEE)
            nav_quarter = nav
            q = nav / prices[w]
            f_quarter = fut_price(prices[w], QUARTER, basis_annual)
    return nav


def weekly_path(returns):
    prices = [P0]
    for r in returns:
        prices.append(prices[-1] * (1.0 + r))
    return prices


def main():
    paths = [
        ("T20-A", "Flat 52w", weekly_path([0.0] * 52)),
        ("T20-B", "Sideways +5%/-4.76% 52w",
         weekly_path([0.05, -0.05 / 1.05] * 26)),
        ("T20-C", "Crash -10%/wk x13, flat",
         weekly_path([-0.10] * 13 + [0.0] * 39)),
        ("T20-D", "Rally +5%/wk x13, flat",
         weekly_path([0.05] * 13 + [0.0] * 39)),
        ("T20-E", "Ambush +50% wk1, flat",
         weekly_path([0.50] + [0.0] * 51)),
        ("T20-F", "Drop -50% wk1, flat",
         weekly_path([-0.50] + [0.0] * 51)),
        ("T20-G", "+100% wk1, flat", weekly_path([1.0] + [0.0] * 51)),
        ("T20-H", "Rally +2%/wk x52", weekly_path([0.02] * 52)),
    ]

    print("== T20 — dated quarterly futures vs weekly USDC perp package ==")
    print(f"Basis {BASIS_DEFAULT:.1%}/yr (= 2026 funding baseline, neutral). "
          "PERP: weekly settle 0.03% NAV + funding 5.6%/yr on 1x.")
    print("FUT-ADJ: weekly delta adjustment, maker 0.015% on delta only, "
          "quarterly roll 0.03%. FUT-HOLD: no adjustment within quarter.")
    print(f"{'path':<26} | {'BTC end':>10} | {'perp':>12} | "
          f"{'fut-adj':>12} | {'fut-hold':>12}")
    print("-" * 88)
    rows = []
    for key, label, prices in paths:
        perp = run_perp(prices)
        adj = run_fut_adj(prices, BASIS_DEFAULT)
        hold = run_fut_hold(prices, BASIS_DEFAULT)
        rows.append((key, label, prices[-1], perp, adj, hold))
        print(f"{label:<26} | {prices[-1]:>10,.0f} | {perp:>12,.2f} | "
              f"{adj:>12,.2f} | {hold:>12,.2f}")

    # --- sensitivity: flat path, basis sweep ---
    flat = paths[0][2]
    print()
    print("Flat 52w sensitivity to annualized basis (perp funding fixed "
          "at +5.6%/yr):")
    print(f"{'basis/yr':>9} | {'perp':>12} | {'fut-adj':>12} | "
          f"{'fut-hold':>12}")
    print("-" * 88)
    sens = []
    for basis in (-0.10, -0.05, 0.0, 0.056, 0.10, 0.20):
        adj = run_fut_adj(flat, basis)
        hold = run_fut_hold(flat, basis)
        sens.append((basis, run_perp(flat), adj, hold))
        print(f"{basis:>+8.1%} | {run_perp(flat):>12,.2f} | {adj:>12,.2f} | "
              f"{hold:>12,.2f}")

    # break-even basis on the flat path (bisection)
    target = run_perp(flat)
    lo, hi = -0.20, 0.20
    for _ in range(60):
        mid = (lo + hi) / 2
        if run_fut_adj(flat, mid) < target:
            lo = mid
        else:
            hi = mid
    breakeven = (lo + hi) / 2
    print(f"\nBreak-even basis (flat, fut-adj = perp): {breakeven:+.2%}/yr "
          f"vs funding baseline +{FUNDING_ANNUAL:.1%}/yr — the gap is the "
          "weekly full-settle fee the delta adjustment avoids, minus "
          "rolls. It is NOT free carry: arbitrage ties basis to expected "
          "funding; T20 locks the carry per quarter instead of floating.")

    # --- self-checks (hand arithmetic) ---
    by_key = {r[0]: r for r in rows}
    # reference example on a 1-week path (the 52w table compounds a
    # year of carry after the move): -50% week, q=1 BTC short, spot
    # PnL = 1*(90,000-45,000) = 45,000 -> gross NAV 135,000
    # (DOWN US$150, redemption 3 BTC); one week of basis decay minus
    # the delta fee moves fut-adj by <0.2%
    assert abs(run_fut_adj(weekly_path([-0.50]), 0.0) - 135_000.0) < 20.0
    assert abs(135_000.0 / 45_000.0 - 3.0) < 1e-9
    # with positive basis the -50% week pays MORE than gross: the
    # dollar basis halves with the price and the short keeps the
    # compression (effective exposure slightly above 1x)
    assert run_fut_adj(weekly_path([-0.50]), BASIS_DEFAULT) > 135_000.0
    # +50% week: gross 45,000, no liquidation on 1x tracks
    assert abs(run_fut_adj(weekly_path([0.50]), 0.0) - 45_000.0) < 20.0
    # +100% week: zero everywhere, terminal
    assert by_key["T20-G"][3] == 0.0 and by_key["T20-G"][4] == 0.0
    assert by_key["T20-G"][5] == 0.0
    # flat, basis 0: fut-adj loses only the 3 roll fees (delta ~0)
    adj0 = run_fut_adj(flat, 0.0)
    assert abs(adj0 - NAV0 * (1 - ROLL_FEE) ** 3) < 1.0, adj0
    # flat, basis = funding: fut-adj beats perp (delta fees < weekly
    # full settle) and fut-hold gains ~basis/4 per quarter compounded
    assert by_key["T20-A"][4] > by_key["T20-A"][3] > NAV0
    hold_flat = NAV0 * (1 + BASIS_DEFAULT / 4) ** 4 * (1 - ROLL_FEE) ** 3
    assert abs(by_key["T20-A"][5] - hold_flat) < 1.0, by_key["T20-A"][5]
    # backwardation -10%/yr flat: fut-adj loses ~10% of NAV over the
    # year — basis risk is symmetric, not a one-way saving
    assert sens[0][2] < NAV0 * 0.91
    # break-even below funding baseline, above zero
    assert 0.0 < breakeven < FUNDING_ANNUAL
    # sideways ends where it started in spot, all tracks below flat
    assert abs(paths[1][2][-1] - P0) < 0.01
    assert by_key["T20-B"][4] < by_key["T20-A"][4]

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "label", "btc_end_usd", "perp_nav_usd",
                    "fut_adj_nav_usd", "fut_hold_nav_usd",
                    "basis_annual", "breakeven_basis_annual"])
        for key, label, btc_end, perp, adj, hold in rows:
            w.writerow([key, label, f"{btc_end:.2f}", f"{perp:.2f}",
                        f"{adj:.2f}", f"{hold:.2f}",
                        f"{BASIS_DEFAULT:.4f}", f"{breakeven:.6f}"])
        for basis, perp, adj, hold in sens:
            w.writerow([f"T20-S{basis:+.3f}", "Flat 52w basis sensitivity",
                        f"{P0:.2f}", f"{perp:.2f}", f"{adj:.2f}",
                        f"{hold:.2f}", f"{basis:.4f}",
                        f"{breakeven:.6f}"])
    print(f"\nResults saved to {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()

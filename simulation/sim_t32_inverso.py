#!/usr/bin/env python3
"""
T32 — contrato inverso (margem em BTC): a fronteira de +50% e do
desenho ou da moeda da margem?

Premissa questionada: o C1 (liquidacao a ~+50% por periodo com
colateral wBTC e short 2x) vale porque nas venues candidatas
(GMX v2, Hyperliquid) a margem do short e fixa em dolar — wBTC
postado e convertido para USDC, entao a perda de 2x o movimento
zera a margem a +50%. O pacote section-10 contorna dobrando a
fronteira para ~+100%, mas ao preco de trocar o colateral para
USDC (despeg, cenario 25; swap de resgate, cenario 26; identidade
"lastreado em BTC" perdida). A T20 registrou "contrato inverso
fora do modelo". A T32 simula o contrato inverso: perp com margem
e liquidacao em BTC, contratos denominados em dolar (o formato
classico coin-margined).

A identidade que decide: vault com 1 BTC de margem e short inverso
de C = 2*NAV0 dolares em contratos a P0. PnL do short em BTC =
C*(1/P - 1/P0). Equity em BTC = 1 + 2*P0*(1/P - 1/P0)
= 2*P0/P - 1. Em dolar: P*(2*P0/P - 1) = 2*P0 - P — exatamente o
NAV do modelo, e o resgate em BTC sai da propria margem, sem
swap. Pela metade: 3 BTC; +50%: 0,3333 BTC; +100%: zero. O payoff
bruto e identico ao linear; o que muda e ONDE a margem zera: a
perda em BTC do short encolhe quando o preco sobe (convexidade do
1/P), entao a equity em BTC so zera a +100%, nao a +50%. Com
margem de manutencao mm sobre o nocional em BTC (C/P), a
liquidacao vem quando equity_BTC = mm*C/P, ou seja P/P0 =
2*(1-mm): mm = 1% ilustrativo => fronteira +98%.

Mecanica modelada (semanal, NAV0 = US$ 90.000, 52 semanas, mesma
convencao das T20-T31; cada semana e (retorno de fechamento,
retorno de pico intra-semana, funding anualizado, choque de
colateral) — o pico existe porque liquidacao e intra-periodo,
nao no fechamento):
- LINEAR2 (desenho atual, margem USDC): nocional 2x NAV, settle
  maker 0,06% do NAV/semana (0,015% x 2 lados x 2x), funding
  2*f sobre o NAV, fronteira pico >= +50% terminal (otimista:
  manutencao puxa para baixo, C1).
- INVERSO2 (margem BTC): nocional 2x NAV em contratos dolar,
  settle 0,06%/semana e funding 2*f — MESMAS grades do linear,
  ilustrativas: taxa e funding de venue inversa nao sao cotacao
  do repo e o funding inverso e outro mercado (a taxa pode
  diferir da linear; o modelo isola fronteira/colateral, nao
  promete carry). Fronteira pico >= +100% terminal.
- INVERSO_MM1: igual, fronteira +98% (mm = 1% do nocional em
  BTC, derivado acima; mm real depende da venue/tamanho).
- PACOTE (section-10, colateral USDC, short 1x): settle
  0,03%/semana, funding f, fronteira +100% (plano = US$
  93.708,98, baseline conhecido). So ele sofre o choque de
  despeg do caminho K (x0,87 na semana 1, cenario 25).

Liquidacao e terminal com NAV zero (convencao do repo, cenarios
20-22). Funding constante por caminho (M8 fora, salvo o caminho
de funding negativo, que mostra o carry dobrado dos dois lados).

Ressalvas: nenhuma venue inversa foi cotada — taxa, funding,
mm, tamanho de contrato, liquidez e profundidade sao grades ou
desconhecidos (M4); perp inverso liquido hoje e sobretudo
centralizado (custodia/KYC, margem sai do vault, ADL/socializacao
possivel), e on-chain ele e escasso — a T32 nao afirma que exista
venue compativel com o desenho, so mede o que o formato compra;
indice/mark price da venue pode divergir do oraculo do vault
(base, nao modelada); funding em BTC sobre nocional em dolar tem
valor em dolar constante no modelo, mas a taxa real flutua e pode
ter teto/piso proprios; caminhos a mao sem historia real (M9 —
frequencia de picos intra-semana acima de +50%/+98% nao medida);
mint/resgate com margem em venue centralizada nao desenhado.
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
BASE_FUNDING = 0.056   # baseline 2026 (M2), sobre o nocional
MM = 0.01              # margem de manutencao ilustrativa (nocional)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t32_inverso.csv")

# variante -> (multiplo do nocional, settle/semana, fronteira pico)
VARIANTS = {
    "linear2": (2.0, 0.0006, 0.50),
    "inverso2": (2.0, 0.0006, 1.00),
    "inverso_mm1": (2.0, 0.0006, 2.0 * (1.0 - MM) - 1.0),
    "pacote": (1.0, 0.0003, 1.00),
}


def equity_btc_inverse(nav_anchor_usd, p_anchor, p):
    """Equity em BTC: margem BTC + PnL do short inverso 2x."""
    margin_btc = nav_anchor_usd / p_anchor
    contracts_usd = 2.0 * nav_anchor_usd
    pnl_btc = contracts_usd * (1.0 / p - 1.0 / p_anchor)
    return margin_btc + pnl_btc


def run(weeks, variant):
    """NAV final em US$. weeks: (r_close, r_peak, funding, depeg)."""
    mult, settle, frontier = VARIANTS[variant]
    nav = NAV0
    for r_close, r_peak, funding, depeg in weeks:
        anchor = nav
        if r_peak >= frontier:
            return 0.0
        nav = anchor * (1.0 - r_close) * (1.0 - settle) \
            + anchor * mult * funding / 52.0
        if variant == "pacote" and depeg:
            nav *= depeg
        if nav <= 0.0:
            return 0.0
    return max(nav, 0.0)


def wk(r_close, r_peak=None, funding=BASE_FUNDING, depeg=None):
    return (r_close, r_close if r_peak is None else r_peak,
            funding, depeg)


def paths():
    flat = [wk(0.0)] * 52
    volatile = [wk(0.10), wk(-0.10 / 1.10)] * 26
    crash = [wk(-0.10)] * 13 + [wk(0.0)] * 39
    rally = [wk(0.02)] * 52
    ambush60 = [wk(0.60)] + [wk(0.0)] * 51
    ambush90 = [wk(0.90)] + [wk(0.0)] * 51
    ambush99 = [wk(0.99)] + [wk(0.0)] * 51
    ambush100 = [wk(1.00)] + [wk(0.0)] * 51
    spike60 = [wk(0.0, r_peak=0.60)] + [wk(0.0)] * 51
    spike99 = [wk(0.0, r_peak=0.99)] + [wk(0.0)] * 51
    flat_neg = [wk(0.0, funding=-0.20)] * 52
    depeg = [wk(0.0, depeg=0.87)] + [wk(0.0)] * 51
    return [
        ("T32-A", "Flat 52w", flat),
        ("T32-B", "Volatile +10%/-9.09% wk x52", volatile),
        ("T32-C", "Crash -10%/wk x13, flat", crash),
        ("T32-D", "Rally +2%/wk x52", rally),
        ("T32-E", "Ambush +60% wk1, flat", ambush60),
        ("T32-F", "Ambush +90% wk1, flat", ambush90),
        ("T32-G", "Ambush +99% wk1, flat", ambush99),
        ("T32-H", "Ambush +100% wk1, flat", ambush100),
        ("T32-I", "Spike +60% intra-wk1, revert", spike60),
        ("T32-J", "Spike +99% intra-wk1, revert", spike99),
        ("T32-K", "Flat, funding -20% 52w", flat_neg),
        ("T32-L", "Flat, USDC depeg -13% wk1", depeg),
    ]


def rows():
    out = []
    for key, label, weeks in paths():
        r = {v: run(weeks, v) for v in VARIANTS}
        out.append({
            "key": key, "path": label,
            **{f"{v}_usd": f"{r[v]:.2f}" for v in VARIANTS},
        })
    return out


def self_checks():
    # Identidade do payoff: equity BTC = 2*P0/P - 1 por 1 BTC de
    # margem; em dolar, 2*P0 - P (o NAV do modelo).
    assert abs(equity_btc_inverse(NAV0, P0, P0 / 2) - 3.0) < 1e-9
    assert abs(equity_btc_inverse(NAV0, P0, P0 * 1.5)
               - 1.0 / 3.0) < 1e-9
    assert abs(equity_btc_inverse(NAV0, P0, P0 * 2)) < 1e-9
    for p in (30_000.0, 45_000.0, 90_000.0, 135_000.0, 171_000.0):
        assert abs(equity_btc_inverse(NAV0, P0, p) * p
                   - (2 * P0 - p)) < 1e-6
    # Fronteira com manutencao: P/P0 = 2*(1-mm); mm=1% => +98%.
    assert abs(VARIANTS["inverso_mm1"][2] - 0.98) < 1e-12
    by_key = {k: w for k, _, w in paths()}
    # Baseline conhecido do pacote no plano.
    assert abs(run(by_key["T32-A"], "pacote") - 93_708.98) < 0.01
    # Sem liquidacao, linear e inverso sao o mesmo numero (mesmas
    # grades): a diferenca e so a fronteira e a moeda da margem.
    for key in ("T32-A", "T32-B", "T32-C", "T32-D", "T32-K"):
        assert abs(run(by_key[key], "linear2")
                   - run(by_key[key], "inverso2")) < 0.01
    # Emboscada/pike: linear morre a +60%, inverso vive; a +99%
    # o mm1 morre e o inverso bruto vive; a +100% todos morrem.
    assert run(by_key["T32-E"], "linear2") == 0.0
    assert run(by_key["T32-E"], "inverso2") > 0.0
    assert run(by_key["T32-I"], "linear2") == 0.0
    assert run(by_key["T32-I"], "inverso2") > NAV0
    assert run(by_key["T32-J"], "inverso_mm1") == 0.0
    assert run(by_key["T32-J"], "inverso2") > NAV0
    assert all(run(by_key["T32-H"], v) == 0.0 for v in VARIANTS)
    # Despeg so toca o pacote.
    assert abs(run(by_key["T32-L"], "inverso2")
               - run(by_key["T32-A"], "inverso2")) < 0.01
    assert run(by_key["T32-L"], "pacote") \
        < run(by_key["T32-A"], "pacote")


def main():
    self_checks()
    data = rows()
    cols = list(VARIANTS)
    print(f"{'path':<34} | " + " | ".join(f"{c:>11}" for c in cols))
    print("-" * 96)
    for r in data:
        print(f"{r['path']:<34} | " + " | ".join(
            f"{float(r[c + '_usd']):>11,.2f}" for c in cols))
    fields = ["key", "path"] + [f"{c}_usd" for c in cols]
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    print(f"\nSaved to {RESULTS_PATH}")
    print("Self-checks: OK (payoff identity 3 / 0.3333 / 0 BTC; "
          "mm frontier +98%; pacote flat 93,708.98; linear == "
          "inverso without liquidation; +60% kills only linear; "
          "+99% spike kills mm1; +100% kills all; depeg pacote-only)")


if __name__ == "__main__":
    main()

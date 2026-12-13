#!/usr/bin/env python3
"""
T49 — Oraculo parado (preco velho): a pausa por divergencia
pega os dois feeds congelados juntos?

Premissa questionada: o desenho pausa se Chainlink e Pyth
divergirem >1% (invariante). Divergencia mede um feed contra
o outro, nao contra o mercado: se os dois congelam juntos
(mesma fonte subjacente, mesma falha de rede/sequencer, mesmo
heartbeat perdido), a divergencia e zero e a pausa nunca
dispara — mas o BTC real andou. Mint/resgate precificados
pelo preco velho viram opcao gratuita contra quem fica: quem
observa o mercado real escolhe o lado depois de ver o
movimento (cunhar barato apos queda real, resgatar caro apos
alta real) e nunca exerce o lado perdedor. Difere da T34
(erro de ancora no instante do lote semanal), da T47 (mark da
venue vs index) e da T42 (impairment nao reconhecido): aqui o
ativo esta integro, o preco de fluxo e que esta velho.

Mecanica (episodio unico, pacote USDC + short 1x): NAV
publicado S0 = US$ 90.000, 900 DOWN a US$ 100 pelo preco
velho. BTC real moveu r desde o ultimo print; equity
verdadeira E = S0*(1-r) (funding/settle do episodio fora —
janela curta). Fluxo f = fracao do NAV (mint deposita f*S0)
ou do supply (resgate queima f do supply), precificado a
US$ 100 velho:
- mint: lucro do ator = -S0*f*r/(1+f) (positivo se r<0);
  dilui quem ja estava.
- resgate: lucro = S0*f*r (positivo se r>0), linear e sem
  teto de diluicao — drena tudo se f >= 1-r.
Assimetria: mint e limitado pelo denominador (1+f), resgate
nao. Variantes de politica (extracao do ator = perda de quem
fica, fluxo f=10% salvo coluna f=50%):
- sem_pausa: ator escolhe o lado lucrativo.
- pausa_total: mint e resgate pausados com preco velho.
- pausa_so_mint: resgate velho continua (vaza na alta).
- pausa_so_resgate: mint velho continua (vaza na queda).
- gatilho_1pct_observavel: pausa se |r|>1% E a divergencia
  for observavel (um feed vivo) — teto ideal do invariante.
- ambos_congelados: divergencia zero, gatilho nunca dispara
  = sem_pausa (o buraco do invariante).
- taxa_0_1pct: sem pausa, taxa de fluxo de 0,1% sobre o
  fluxo (teto do desenho) — quanto ela cobre do vazamento.

Grades sem fonte: r e f sao estresse, nao medicao (nenhuma
serie de idade de feed/heartbeat no repo — M4/M9); frequencia
do episodio nao modelada (extracao por episodio, nao por
ano); custo de pausa falsa (liquidez, T40) fora; ator sem
custo de capital/gas; rehedge do deposito fora.
"""

import csv
import os

S0 = 90_000.0
SUPPLY = 900.0
FEE = 0.001
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t49_oraculo_parado.csv")


def mint_profit(r, f):
    return -S0 * f * r / (1.0 + f)


def redeem_profit(r, f):
    # Payout limitado a equity verdadeira: nao se extrai mais
    # do que existe (f >= 1-r drena e o resto fica com zero).
    payout = min(f * S0, max(S0 * (1.0 - r), 0.0))
    fair = f * max(S0 * (1.0 - r), 0.0)
    return payout - fair


def extraction(r, variant, f=0.10):
    mint = max(mint_profit(r, f), 0.0) + 0.0
    redeem = max(redeem_profit(r, f), 0.0) + 0.0
    if variant == "sem_pausa" or variant == "ambos_congelados":
        return max(mint, redeem)
    if variant == "pausa_total":
        return 0.0
    if variant == "pausa_so_mint":
        return redeem
    if variant == "pausa_so_resgate":
        return mint
    if variant == "gatilho_1pct_observavel":
        return 0.0 if abs(r) > 0.01 else max(mint, redeem)
    if variant == "taxa_0_1pct":
        return max(max(mint, redeem) - FEE * f * S0, 0.0)
    raise ValueError(variant)


def holder_price_after(r, f=0.10):
    """Preco por DOWN de quem fica, apos o fluxo lucrativo."""
    equity = max(S0 * (1.0 - r), 0.0)
    if r < 0:  # mint velho: entra f*S0, supply cresce f
        return (equity + f * S0) / (SUPPLY * (1.0 + f))
    if r > 0:  # resgate velho: sai f*S0 (ou tudo), supply cai f
        payout = min(f * S0, equity)
        return (equity - payout) / (SUPPLY * (1.0 - f))
    return S0 / SUPPLY


VARIANTS = ["sem_pausa", "pausa_total", "pausa_so_mint",
            "pausa_so_resgate", "gatilho_1pct_observavel",
            "ambos_congelados", "taxa_0_1pct"]

SCENARIOS = [
    ("T49-A", "BTC real 0% (controle)", 0.0),
    ("T49-B", "BTC real -1%", -0.01),
    ("T49-C", "BTC real +1%", 0.01),
    ("T49-D", "BTC real -5%", -0.05),
    ("T49-E", "BTC real +5%", 0.05),
    ("T49-F", "BTC real -20%", -0.20),
    ("T49-G", "BTC real +20%", 0.20),
    ("T49-H", "BTC real -50%", -0.50),
    ("T49-I", "BTC real +50%", 0.50),
    ("T49-J", "BTC real +90%", 0.90),
]


def main():
    rows = []
    for key, label, r in SCENARIOS:
        row = {"key": key, "cenario": label,
               "equity_verdadeira_usd": f"{max(S0*(1.0-r),0.0):.2f}",
               "preco_quem_fica_usd": f"{holder_price_after(r):.2f}"}
        for v in VARIANTS:
            row[v + "_usd"] = f"{extraction(r, v):.2f}"
        row["sem_pausa_f50_usd"] = f"{extraction(r, 'sem_pausa', 0.50):.2f}"
        rows.append(row)

    by_key = {row["key"]: row for row in rows}

    def val(key, col):
        return float(by_key[key][col])

    # Self-checks: identidades e fronteiras.
    # Controle: sem movimento real nao ha o que extrair.
    assert val("T49-A", "sem_pausa_usd") == 0.0
    assert abs(val("T49-A", "preco_quem_fica_usd") - 100.0) < 0.01
    # Mint velho apos -20% (f=10%): 90000*0,1*0,2/1,1 = 1.636,36.
    assert abs(val("T49-F", "sem_pausa_usd") - 1_636.36) < 0.01
    # Resgate velho apos +20% (f=10%): 90000*0,1*0,2 = 1.800,00
    # — resgate vaza mais que mint no mesmo |r| (sem denominador).
    assert abs(val("T49-G", "sem_pausa_usd") - 1_800.00) < 0.01
    assert val("T49-G", "sem_pausa_usd") > val("T49-F", "sem_pausa_usd")
    # Pausar so mint deixa o vazamento maior aberto (+50%:
    # 4.500,00); pausar so resgate deixa o menor (-50%:
    # 4.090,91). Pausa total zera tudo.
    assert abs(val("T49-I", "pausa_so_mint_usd") - 4_500.00) < 0.01
    assert abs(val("T49-H", "pausa_so_resgate_usd") - 4_090.91) < 0.01
    for key, _, _ in SCENARIOS:
        assert val(key, "pausa_total_usd") == 0.0
        # Ambos congelados = sem pausa: o gatilho de divergencia
        # nao ve o congelamento comum.
        assert abs(val(key, "ambos_congelados_usd")
                   - val(key, "sem_pausa_usd")) < 0.01
    # Gatilho observavel limita a extracao ao episodio de 1%:
    # teto de 90,00 (resgate) / 81,82 (mint) a f=10%.
    assert abs(val("T49-C", "gatilho_1pct_observavel_usd") - 90.00) < 0.01
    assert abs(val("T49-B", "gatilho_1pct_observavel_usd") - 81.82) < 0.01
    assert val("T49-I", "gatilho_1pct_observavel_usd") == 0.0
    # Taxa de 0,1% sobre fluxo de US$ 9.000 = US$ 9,00: nao cobre
    # nem o episodio de 5% (450,00 -> 441,00).
    assert abs(val("T49-E", "taxa_0_1pct_usd") - 441.00) < 0.01
    # Drenagem: +90% real, resgate de 10% do supply a preco
    # velho leva os US$ 9.000 inteiros da equity verdadeira;
    # quem fica fica com zero. f=50% drena ja no +50%.
    assert abs(val("T49-J", "sem_pausa_usd") - 8_100.00) < 0.01
    assert val("T49-J", "preco_quem_fica_usd") == 0.0
    assert abs(val("T49-I", "sem_pausa_f50_usd") - 22_500.00) < 0.01
    assert abs(val("T49-H", "sem_pausa_f50_usd") - 15_000.00) < 0.01
    # Opcao gratuita: media dos episodios simetricos de 5% e
    # (409,09+450,00)/2 = 429,55 por episodio a f=10% — o ator
    # nunca exerce o lado perdedor, entao nem movimento
    # simetrico zera a extracao esperada.
    media5 = (val("T49-D", "sem_pausa_usd")
              + val("T49-E", "sem_pausa_usd")) / 2.0
    assert abs(media5 - 429.55) < 0.01

    fieldnames = (["key", "cenario", "equity_verdadeira_usd",
                   "preco_quem_fica_usd"]
                  + [v + "_usd" for v in VARIANTS]
                  + ["sem_pausa_f50_usd"])
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    cols = VARIANTS + ["sem_pausa_f50"]
    print(f"{'cenario':<28} | {'equity_real':>12} | "
          + " | ".join(f"{c:>24}" for c in cols)
          + f" | {'preco_fica':>10}")
    for row in rows:
        print(f"{row['cenario']:<28} | "
              f"{float(row['equity_verdadeira_usd']):>12,.2f} | "
              + " | ".join(f"{float(row[c+'_usd']):>24,.2f}"
                           for c in cols)
              + f" | {float(row['preco_quem_fica_usd']):>10,.2f}")
    print(f"\nResultados salvos em {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()

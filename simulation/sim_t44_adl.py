#!/usr/bin/env python3
"""
T44 — ADL: a venue fecha o short lucrativo a forca no crash?

Premissa questionada: o short do pacote section-10 (1x, colateral
USDC, lote semanal) sobrevive a semana inteira e realiza o payoff
-1x. Numa perp, quando os longs sao liquidados em cascata e o
fundo de seguro da venue nao cobre o deficit, a venue pode fechar
a forca posicoes lucrativas do outro lado (auto-deleveraging,
ADL) — tipicamente as mais lucrativas/alavancadas primeiro. O
vault e exatamente o short lucrativo no crash: o ADL trunca o
payoff justamente no evento que o DOWN promete pagar. Citado de
passagem na T28/T32, nunca quantificado no pacote.

Modelo (holder/vault de referencia, uma semana):
- NAV inicial US$ 90.000, short de 1 BTC aberto a US$ 90.000.
- Sem ADL: NAV final = 90.000 + (90.000 - Pf).
- ADL fecha a fracao f do short ao preco Pa (lucro travado nessa
  fracao); o resto segue ate Pf:
      NAV = 90.000 + f*(90.000 - Pa) + (1-f)*(90.000 - Pf)
  Perda vs sem ADL = f*(Pa - Pf) se Pf < Pa. O MOMENTO do ADL
  domina: fechar cedo (Pa alto) trunca mais que fechar tarde.
- Politicas:
  SEM_ADL            regua (payoff prometido)
  ADL_SEM_REHEDGE    detecta so no lote semanal (status quo)
  ADL_REHEDGE        keeper detecta o encolhimento do nocional e
                     reabre a fracao fechada a Pa (taxa maker
                     0,015% sobre o nocional reaberto — grade)
  DUAS_VENUES        short dividido em 2 venues (T27), ADL so
                     numa: fracao efetiva f/2, sem rehedge
  HAIRCUT20          em vez de fechar, a venue socializa 20% do
                     lucro final do short (grade; h=20%)

f, Pa e h sao GRADES ilustrativas sem fonte: regra de fila de
ADL, tamanho do fundo de seguro e historico de ADL da venue
escolhida sao M4. O que a tese entrega e a forma (perda =
f*(Pa-Pf), deteccao/rehedge como defesa barata) e o parametro
que falta medir — nao uma probabilidade.

Caveats: ADL repetido (rehedge e novo ADL na mesma cascata) fora
do modelo; rehedge assume execucao a Pa justamente no estresse
(liquidez/fallback M4); funding da semana omitido; o ADL pode
fechar a preco pior que o mark (Pa efetivo menor ajuda o short
fechado, piora o rehedge); caminhos a mao, sem historia (M9).
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
MAKER = 0.00015          # 0,015%/lado, grade (tier 0 ja citado)
HAIRCUT = 0.20           # grade ilustrativa, sem fonte (M4)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t44_adl.csv")


def nav_sem_adl(pf):
    return NAV0 + (P0 - pf)


def nav_adl(pa, pf, f):
    """ADL fecha fracao f a Pa; resto segue ate Pf. Sem rehedge."""
    return NAV0 + f * (P0 - pa) + (1.0 - f) * (P0 - pf)


def nav_adl_rehedge(pa, pf, f):
    """Reabre a fracao fechada a Pa: payoff restaurado menos taxa."""
    fee = MAKER * f * pa
    return nav_adl(pa, pf, f) + f * (pa - pf) - fee


def nav_haircut(pf, h=HAIRCUT):
    profit = P0 - pf
    return NAV0 + profit - h * max(profit, 0.0)


# (key, rotulo, Pa, Pf, f)
ROWS = [
    ("T44-A", "crash -50%, ADL 50% a -30%", 63_000.0, 45_000.0, 0.50),
    ("T44-B", "crash -50%, ADL 25% a -30%", 63_000.0, 45_000.0, 0.25),
    ("T44-C", "crash -50%, ADL 100% a -10% (cedo)", 81_000.0, 45_000.0, 1.00),
    ("T44-D", "crash -75%, ADL 50% a -30%", 63_000.0, 22_500.0, 0.50),
    ("T44-E", "crash -50% e rebote a 90k, ADL 50% a -30%",
     63_000.0, 90_000.0, 0.50),
    ("T44-F", "wick -10% e volta a 90k, ADL 50% a -10%",
     81_000.0, 90_000.0, 0.50),
]


def main():
    # Self-checks
    # f=0 ou Pa=Pf: ADL nao muda nada (identidades).
    assert nav_adl(63_000.0, 45_000.0, 0.0) == nav_sem_adl(45_000.0)
    assert nav_adl(45_000.0, 45_000.0, 0.5) == nav_sem_adl(45_000.0)
    # Perda = f*(Pa-Pf): 0,5*(63k-45k) = 9.000 no caso A.
    assert nav_sem_adl(45_000.0) - nav_adl(63_000.0, 45_000.0, 0.5) == 9_000.0
    # ADL total e cedo: so o lucro ate Pa sobrevive (+10%, nao +50%).
    assert nav_adl(81_000.0, 45_000.0, 1.0) == 99_000.0
    # Rehedge restaura o payoff menos a taxa maker do nocional.
    assert abs(nav_adl_rehedge(63_000.0, 45_000.0, 0.5)
               - (135_000.0 - MAKER * 0.5 * 63_000.0)) < 1e-9
    # No rebote o ADL sem rehedge AJUDA (lucro travado, menos short
    # na volta): 103.500 > 90.000; rehedge desfaz a ajuda.
    assert nav_adl(63_000.0, 90_000.0, 0.5) == 103_500.0
    assert nav_adl_rehedge(63_000.0, 90_000.0, 0.5) < 90_000.0
    # Duas venues = metade da fracao efetiva (identidade).
    assert nav_adl(63_000.0, 45_000.0, 0.25) == 130_500.0

    print("T44 — ADL: fechamento forcado do short lucrativo no crash")
    print(f"Vault US$ {NAV0:,.0f}, short 1 BTC a US$ {P0:,.0f}; "
          f"grades f/Pa/h sem fonte (M4); rehedge maker {MAKER*100:.3f}%")
    header = (f"{'caso':<42} | {'sem ADL':>11} | {'ADL s/rehedge':>13} | "
              f"{'ADL c/rehedge':>13} | {'2 venues':>11} | {'haircut20':>11}")
    print(header)
    print("-" * len(header))
    out = []
    for key, label, pa, pf, f in ROWS:
        sem = nav_sem_adl(pf)
        adl = nav_adl(pa, pf, f)
        reh = nav_adl_rehedge(pa, pf, f)
        duas = nav_adl(pa, pf, f / 2.0)
        hair = nav_haircut(pf)
        print(f"{label:<42} | {sem:>11,.2f} | {adl:>13,.2f} | "
              f"{reh:>13,.2f} | {duas:>11,.2f} | {hair:>11,.2f}")
        out.append({
            "key": key, "caso": label,
            "pa_usd": f"{pa:.0f}", "pf_usd": f"{pf:.0f}",
            "fracao_adl": f"{f:.2f}",
            "sem_adl_usd": f"{sem:.2f}",
            "adl_sem_rehedge_usd": f"{adl:.2f}",
            "adl_com_rehedge_usd": f"{reh:.2f}",
            "duas_venues_usd": f"{duas:.2f}",
            "haircut20_usd": f"{hair:.2f}",
            "perda_adl_usd": f"{sem - adl:.2f}",
        })

    # Fundo de seguro para cobrir a truncagem (caso A e C) e valor
    # esperado condicional a probabilidade grade p de ADL no crash.
    print("\nReserva p/ cobrir a perda do ADL (sobre NAV inicial):")
    for label, pa, pf, f in [("A: 50% a -30%, crash -50%", 63_000.0, 45_000.0, 0.5),
                             ("C: 100% a -10%, crash -50%", 81_000.0, 45_000.0, 1.0)]:
        perda = nav_sem_adl(pf) - nav_adl(pa, pf, f)
        print(f"  {label:<30} perda US$ {perda:>10,.2f} "
              f"= {perda/NAV0*100:.1f}% do NAV")
    print("Esperado no crash -50% (caso A) por p(ADL) grade:")
    for p in (0.10, 0.25, 0.50):
        esp = nav_sem_adl(45_000.0) - p * 9_000.0
        print(f"  p={p:.0%}: US$ {esp:,.2f}")

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"\nSalvo em {RESULTS_PATH}")


if __name__ == "__main__":
    main()

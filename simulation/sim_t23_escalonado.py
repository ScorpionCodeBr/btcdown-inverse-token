#!/usr/bin/env python3
"""
T23 — tranches escalonadas: questiona a premissa do lote semanal unico.

Ideia: o pacote secao 10 (USDC, short 1x, liquidacao semanal maker)
cobra espera de ate T+7 no mint/resgate (Tese 12) porque o vault
inteiro tem uma unica ancora semanal. E se o vault fosse 7 tranches
iguais, cada uma rebalanceando num dia diferente da semana? Cada
tranche continua liquidando 1x por semana (mesmo custo maker total,
0,03% do NAV/semana) e recebendo funding sobre o nocional 1x, mas o
NAV agregado existe todo dia — mint/resgate diario volta a ser
possivel sem liquidacao diaria. O preco: o entrante nao compra -1x
puro a partir da entrada; compra a media de 7 ancoras de idades
diferentes, logo a alavancagem efetiva L_eff desvia de 1 conforme as
ancoras se dispersam. Tambem muda a liquidacao: numa alta gradual as
tranches morrem uma a uma (knock-out escalonado, primo da Tese 7),
mas num salto instantaneo de +100% morrem todas juntas.

Modelo (passos diarios, 364 dias, NAV0 = US$ 90.000, BTC US$ 90.000):
  SEMANAL  1 tranche, rebalanceia a cada 7 dias (pacote secao 10).
  ESC-7    7 tranches iguais, tranche i rebalanceia nos dias
           i+1, i+8, ... (primeira semana com periodos de 1..7 dias).
  DIARIO   1 tranche, rebalanceia todo dia (regua: mint diario com
           liquidacao diaria maker, custo 0,03%/dia).
Tranche entre rebalanceamentos: NAV_i = A_i*(2 - P/P_ancora) +
funding acumulado (A_i * 5,6%/ano / 365 por dia, baseline 2026).
No rebalanceamento: custo maker 0,03% do NAV da tranche, nova
ancora A_i = NAV_i - custo, P_ancora = P. Se P >= 2*P_ancora no
fechamento, a tranche liquida e zera (terminal; sem ressurreicao —
fundo de seguro nao modelado). Pesos das tranches derivam livremente
(sem re-equalizacao). L_eff = sum(A_i*P/P_ancora_i) / NAV_total,
medido no fechamento antes do rebalanceamento do dia.

Tambem: dispersao de fase — ciclo de 10 dias de retorno liquido zero
(+8% num dia, queda suave nos outros 9) rotacionado em 10 fases; o
SEMANAL depende do dia da ancora, o ESC-7 deveria depender menos
(nao depende: ver tese). E o ciclo semanal liquido zero como caminho:
o ESC-7 paga um transiente unico de bootstrap (primeira semana com
periodos de 1..7 dias), que nao se repete no ano 2.

Ressalvas: caminhos a mao, sem historia real (M9); funding constante
(M8: em crash tende negativo); fronteira de liquidacao otimista
(fechamento diario, sem manutencao/taxas/intradia); mint/resgate
diario sobre NAV agregado nao desenhado em contrato (alocacao do
dinheiro novo entre tranches, fila se uma tranche liquidou); custo
operacional de 7 rebalanceamentos/semana (keeper/gas) nao precificado
— se cada liquidacao tiver custo fixo, o ESC-7 paga 7x esse custo.
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
SETTLE = 0.0003            # 0,03% do NAV da tranche por liquidacao
FUNDING_ANNUAL = 0.056     # baseline 2026 sobre o nocional 1x (M2)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t23_escalonado.csv")


def run(returns, offsets, period=7, costs=True):
    """offsets: dia (1..period) do primeiro rebalanceamento de cada
    tranche. Retorna (nav_final, liquidacoes, max|Leff-1|, media|Leff-1|)."""
    n = len(offsets)
    price = P0
    tranches = [{"A": NAV0 / n, "Pa": P0, "fund": 0.0, "alive": True,
                 "next": offsets[i]} for i in range(n)]
    liquidations = 0
    dev_max, dev_sum, dev_days = 0.0, 0.0, 0
    for day, r in enumerate(returns, start=1):
        price *= (1.0 + r)
        nav_total, delta_total = 0.0, 0.0
        for t in tranches:
            if not t["alive"]:
                continue
            if price >= 2.0 * t["Pa"]:
                t["alive"] = False
                t["A"] = 0.0
                t["fund"] = 0.0
                liquidations += 1
                continue
            if costs:
                t["fund"] += t["A"] * FUNDING_ANNUAL / 365.0
            nav_i = t["A"] * (2.0 - price / t["Pa"]) + t["fund"]
            nav_total += nav_i
            delta_total += t["A"] * price / t["Pa"]
        if nav_total > 0:
            dev = abs(delta_total / nav_total - 1.0)
            dev_max = max(dev_max, dev)
            dev_sum += dev
            dev_days += 1
        for t in tranches:
            if not t["alive"] or day != t["next"]:
                continue
            nav_i = t["A"] * (2.0 - price / t["Pa"]) + t["fund"]
            if costs:
                nav_i *= (1.0 - SETTLE)
            t["A"], t["Pa"], t["fund"] = nav_i, price, 0.0
            t["next"] += period
    nav_final = sum(t["A"] * (2.0 - price / t["Pa"]) + t["fund"]
                    for t in tranches if t["alive"])
    dev_mean = dev_sum / dev_days if dev_days else 0.0
    return nav_final, liquidations, dev_max, dev_mean


def paths():
    flat = [0.0] * 364
    sideways = [0.02, -0.02 / 1.02] * 182          # par volta ao inicio
    crash = [-0.03] * 14 + [0.0] * 350
    rally = [0.03] * 14 + [0.0] * 350
    rally_fast = [0.10] * 7 + [0.0] * 357
    ambush60 = [0.0] * 99 + [0.60] + [0.0] * 264
    ambush100 = [0.0] * 99 + [1.00] + [0.0] * 264
    drop50 = [0.0] * 99 + [-0.50] + [0.0] * 264
    return [
        ("T23-A", "Flat 364d", flat),
        ("T23-B", "Sideways +2%/-1.96% daily 364d", sideways),
        ("T23-C", "Crash -3%/d x14, flat", crash),
        ("T23-D", "Rally +3%/d x14, flat", rally),
        ("T23-E", "Rally +10%/d x7, flat", rally_fast),
        ("T23-F", "Ambush +60% day100, flat", ambush60),
        ("T23-G", "Ambush +100% day100, flat", ambush100),
        ("T23-H", "Drop -50% day100, flat", drop50),
        ("T23-I", "Weekly net-zero cycle 364d",
         ([0.08] + [-0.02] * 5 + [1.0 / (1.08 * 0.98 ** 5) - 1.0]) * 52),
    ]


def phase_dispersion():
    """Ciclo de 10 dias liquido zero rotacionado em 10 fases."""
    down = (1.0 / 1.08) ** (1 / 9) - 1.0
    cycle = [0.08] + [down] * 9
    sem, esc = [], []
    for phase in range(10):
        rot = cycle[phase:] + cycle[:phase]
        rets = (rot * 37)[:364]
        sem.append(run(rets, [7])[0])
        esc.append(run(rets, [1, 2, 3, 4, 5, 6, 7])[0])
    return sem, esc


def self_checks():
    # referencia bruta (sem custos/funding): -50% na semana -> 135k,
    # +50% -> 45k, +100% num dia -> 0 (exemplo do whitepaper)
    wk_down = [(0.5) ** (1 / 7) - 1] * 7
    wk_up = [(1.5) ** (1 / 7) - 1] * 7
    assert abs(run(wk_down, [7], costs=False)[0] - 135_000) < 0.01
    assert abs(run(wk_up, [7], costs=False)[0] - 45_000) < 0.01
    assert run([1.0] + [0.0] * 6, [7], costs=False)[0] == 0.0
    # ESC degenerado (todas as tranches no mesmo dia) == SEMANAL
    rets = [0.02, -0.02 / 1.02] * 182
    assert abs(run(rets, [7] * 7)[0] - run(rets, [7])[0]) < 0.01
    # plano: ancoras nao se dispersam; desvio so do funding acumulado
    # no NAV sem delta correspondente (< 0,11% = 1 semana de funding)
    _, _, dev_max, _ = run([0.0] * 364, [1, 2, 3, 4, 5, 6, 7])
    assert dev_max < 0.0011
    print("self-checks OK")


def main():
    self_checks()
    rows = []
    print(f"{'path':<34} | {'semanal':>12} | {'esc-7':>12} | "
          f"{'diario':>12} | liq S/E/D | max|Leff-1| esc")
    print("-" * 104)
    for key, label, rets in paths():
        sem = run(rets, [7])
        esc = run(rets, [1, 2, 3, 4, 5, 6, 7])
        dia = run(rets, [1], period=1)
        print(f"{label:<34} | {sem[0]:>12,.2f} | {esc[0]:>12,.2f} | "
              f"{dia[0]:>12,.2f} | {sem[1]}/{esc[1]}/{dia[1]}     | "
              f"{esc[2] * 100:.2f}% (media {esc[3] * 100:.2f}%)")
        rows.append({"key": key, "path": label, "semanal": f"{sem[0]:.2f}",
                     "esc7": f"{esc[0]:.2f}", "diario": f"{dia[0]:.2f}",
                     "liq_semanal": sem[1], "liq_esc7": esc[1],
                     "liq_diario": dia[1],
                     "leff_dev_max_pct": f"{esc[2] * 100:.2f}",
                     "leff_dev_mean_pct": f"{esc[3] * 100:.2f}",
                     "leff_sem_dev_max_pct": f"{sem[2] * 100:.2f}",
                     "leff_sem_dev_mean_pct": f"{sem[3] * 100:.2f}"})
    sem, esc = phase_dispersion()
    print(f"\nDispersao de fase (ciclo de 10 dias liquido zero, 10 rotacoes):")
    print(f"  semanal: min {min(sem):,.2f}  max {max(sem):,.2f}  "
          f"amplitude {max(sem) - min(sem):,.2f}")
    print(f"  esc-7:   min {min(esc):,.2f}  max {max(esc):,.2f}  "
          f"amplitude {max(esc) - min(esc):,.2f}")
    rows.append({"key": "T23-J", "path": "Phase dispersion 10d min",
                 "semanal": f"{min(sem):.2f}", "esc7": f"{min(esc):.2f}",
                 "diario": "", "liq_semanal": "", "liq_esc7": "",
                 "liq_diario": "", "leff_dev_max_pct": "",
                 "leff_dev_mean_pct": "", "leff_sem_dev_max_pct": "",
                 "leff_sem_dev_mean_pct": ""})
    rows.append({"key": "T23-K", "path": "Phase dispersion 10d max",
                 "semanal": f"{max(sem):.2f}", "esc7": f"{max(esc):.2f}",
                 "diario": "", "liq_semanal": "", "liq_esc7": "",
                 "liq_diario": "", "leff_dev_max_pct": "",
                 "leff_dev_mean_pct": "", "leff_sem_dev_max_pct": "",
                 "leff_sem_dev_mean_pct": ""})
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResults saved to {RESULTS_PATH}")


if __name__ == "__main__":
    main()

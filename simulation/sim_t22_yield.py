#!/usr/bin/env python3
"""
T22 — rendimento do colateral (yield): questiona a premissa de que o
colateral fica parado.

Ideia: o pacote secao 10 (USDC, short 1x, semanal) tem arrasto de
liquidacao maker -1,55%/ano e funding +5,6%/ano (baseline 2026).
Se o colateral USDC rendesse, o rendimento compensaria parte do
decaimento lateral. O problema: o colateral E a margem do short.
Rende-lo fora da venue exige segregar uma fracao f do NAV; a margem
cai para (1-f)*NAV, a alavancagem sobre a margem sobe para
1/(1-f) e a fronteira de liquidacao semanal cai de +100% para
+(1-f) (antes de margem de manutencao e taxas de liquidacao, que a
puxam para baixo). Em compensacao, a fracao segregada sobrevive a
liquidacao: o piso apos liquidacao e f*NAV, nao zero — mas o short
morre e precisa ser reaberto (keeper, timing, whipsaw intradia).

Duas variantes, passos semanais, 52 semanas, NAV0 = US$ 90.000:
  BASE       pacote secao 10: liquidacao cheia maker 0,03% do NAV
             por semana, funding +5,6%/ano sobre o nocional 1x.
  SEG-f      fracao f segregada rendendo y/ano (grade ilustrativa,
             NAO e cotacao de nenhum protocolo), margem (1-f).
             Se r >= 1-f na semana: liquidacao, NAV = f*NAV_inicio
             (+ rendimento da semana), short reaberto na semana
             seguinte com o NAV restante. Sem liquidacao, payoff
             igual ao BASE + rendimento f*y/52 sobre o NAV inicial.
  MARGEM-y   rendimento sobre 100% da margem dentro da venue (se a
             venue pagasse; hipotese, nao fato): fronteira +100%
             intacta, mas rendimento e NAV morrem juntos no +100%.

Tambem: rendimento de equilibrio para zerar o decaimento lateral
(com f=0,5), evento de perda no emprestimo (haircut h sobre a fracao
segregada: quantos anos de rendimento um evento apaga) e whipsaw
intradia (+60% intradia, fecha plano: BASE nem percebe; SEG-0,5
liquida a +50% e o resultado depende de quando o keeper reabre).

Ressalvas: y e grade ilustrativa sem fonte (nenhum protocolo foi
cotado; rendimento real varia, pode ir a zero e vem com risco de
credito/contrato/liquidez); fronteira de liquidacao otimista (sem
manutencao/taxas); funding constante +5,6%/ano (M8: em crash tende
negativo); resgate com fracao segregada iliquida nao modelado (fila
de resgate); caminhos a mao, sem historia real (M9). Rendimento nao
e gratis: e premio por risco de terceiro sobre o lastro.
"""

import csv
import math
import os

NAV0 = 90_000.0
SETTLE_WEEKLY = 0.0003      # 0,03% do NAV/semana (pacote secao 10)
FUNDING_ANNUAL = 0.056      # baseline 2026 sobre o nocional 1x (M2)
Y_DEFAULT = 0.04            # grade ilustrativa, nao cotacao
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t22_yield.csv")


def run(returns, frac=0.0, y=Y_DEFAULT, on_margin=False):
    """frac segregada rendendo y; on_margin=True rende sobre 100%."""
    nav = NAV0
    liquidations = 0
    for r in returns:
        boundary = 1.0 if on_margin else 1.0 - frac
        earn_frac = 1.0 if on_margin else frac
        if r >= boundary:
            liquidations += 1
            if on_margin or frac == 0.0:
                return 0.0, liquidations
            # margem zerada, fracao segregada sobrevive + rendimento;
            # short reabre na semana seguinte (liquidacao cobrada)
            nav = nav * frac * (1.0 + y / 52.0) * (1.0 - SETTLE_WEEKLY)
            continue
        gross = nav * (1.0 - r)
        nav = (gross * (1.0 - SETTLE_WEEKLY)
               + nav * FUNDING_ANNUAL / 52.0
               + nav * earn_frac * y / 52.0)
    return nav, liquidations


def breakeven_yield(returns, frac):
    """y que iguala NAV final ao NAV0 (bisseccao; monotono em y)."""
    lo, hi = 0.0, 5.0
    if run(returns, frac, hi)[0] < NAV0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if run(returns, frac, mid)[0] < NAV0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def main():
    paths = [
        ("T22-A", "Flat 52w", [0.0] * 52),
        ("T22-B", "Sideways +5%/-4.76% 52w", [0.05, -0.05 / 1.05] * 26),
        ("T22-C", "Volatile +10%/-9.09% 52w", [0.10, -0.10 / 1.10] * 26),
        ("T22-D", "Crash -10%/wk x13, flat", [-0.10] * 13 + [0.0] * 39),
        ("T22-E", "Rally +5%/wk x13, flat", [0.05] * 13 + [0.0] * 39),
        ("T22-F", "Ambush +60% wk1, flat", [0.60] + [0.0] * 51),
        ("T22-G", "Ambush +100% wk1, flat", [1.0] + [0.0] * 51),
        ("T22-H", "Rally +30%/wk x4, flat", [0.30] * 4 + [0.0] * 48),
    ]
    print("== T22 — collateral yield vs section-10 package ==")
    print(f"USDC weekly; settle 0.03%/wk; funding +5.6%/yr; "
          f"illustrative yield y={Y_DEFAULT:.0%}/yr (not a quote).")
    print("SEG-f: fraction f segregated earning y, margin (1-f), "
          "liquidation boundary +(1-f)/wk, floor f*NAV.")
    print(f"{'path':<28} | {'base':>12} | {'seg-0.25':>12} | "
          f"{'seg-0.5':>12} | {'seg-0.75':>12} | {'margem-y':>12}")
    print("-" * 104)
    rows = []
    for key, label, rets in paths:
        base, _ = run(rets)
        s25, l25 = run(rets, 0.25)
        s50, l50 = run(rets, 0.50)
        s75, l75 = run(rets, 0.75)
        marg, _ = run(rets, on_margin=True)
        rows.append((key, label, base, s25, s50, s75, marg,
                     l25, l50, l75))
        print(f"{label:<28} | {base:>12,.2f} | {s25:>12,.2f} | "
              f"{s50:>12,.2f} | {s75:>12,.2f} | {marg:>12,.2f}")

    print()
    print("Liquidation boundaries (weekly, before maintenance/fees):")
    for f in (0.0, 0.25, 0.50, 0.75):
        lev = 1.0 / (1.0 - f)
        print(f"  f={f:.2f}: margin {(1-f):.0%} of NAV, margin leverage "
              f"{lev:.2f}x, boundary +{1-f:.0%}/wk, floor {f:.0%} of NAV")

    print()
    print("Break-even yield on segregated half (f=0.5) to end at NAV0:")
    be = {}
    for key, label, rets in paths[:3]:
        be[key] = breakeven_yield(rets, 0.50)
        print(f"  {label:<28} y* = {be[key]:.2%}/yr on the segregated half")

    print()
    print("Lending loss event (one-off haircut h on segregated f=0.5, "
          f"y={Y_DEFAULT:.0%}):")
    loss_rows = []
    for h in (0.10, 0.20, 0.50, 1.00):
        nav_hit = 0.50 * h
        years = -math.log(1.0 - nav_hit) / (0.50 * Y_DEFAULT)
        loss_rows.append((h, nav_hit, years))
        print(f"  h={h:.0%}: NAV hit -{nav_hit:.1%}, "
              f"erases {years:.1f} years of yield")

    print()
    print("Intraday whipsaw: +60% intraday, closes flat (1 week, gross "
          "of weekly settle/funding/yield):")
    # BASE: fronteira +100%, fecha plano -> NAV intacto.
    # SEG-0.5: liquida a +50% com 50% do NAV; keeper reabre no pico
    # (+60%) e a volta a plano e -37,5% do pico: short ganha 37,5%.
    whip_base = NAV0
    whip_wait = NAV0 * 0.50
    whip_reopen = NAV0 * 0.50 * (1.0 + 0.60 / 1.60)
    print(f"  base (no liquidation):        {whip_base:>12,.2f}")
    print(f"  seg-0.5, keeper waits:        {whip_wait:>12,.2f}")
    print(f"  seg-0.5, reopen at peak:      {whip_reopen:>12,.2f}")

    # ---- self-checks (aritmetica a mao) ----
    # Plano 52w base: fator semanal 1 - 0,0003 + 0,056/52.
    flat_base, _ = run([0.0] * 52)
    assert abs(flat_base - NAV0 * (1 - SETTLE_WEEKLY
                                   + FUNDING_ANNUAL / 52) ** 52) < 0.01
    # SEG-0.5 plano: soma f*y/52 ao fator.
    flat_seg, _ = run([0.0] * 52, 0.50)
    assert abs(flat_seg - NAV0 * (1 - SETTLE_WEEKLY + FUNDING_ANNUAL / 52
                                  + 0.50 * Y_DEFAULT / 52) ** 52) < 0.01
    # +60% semana 1: base sobrevive com 40% bruto; seg-0.5 liquida e
    # fica com o piso de 50% (mais rendimento, menos liquidacao).
    amb_base, _ = run([0.60] + [0.0] * 51)
    amb_seg, amb_liq = run([0.60] + [0.0] * 51, 0.50)
    assert amb_liq == 1 and amb_seg > amb_base, (amb_seg, amb_base)
    # +100%: base e margem-y zeram; seg-0.5 fica com o piso.
    assert run([1.0] + [0.0] * 51)[0] == 0.0
    assert run([1.0] + [0.0] * 51, on_margin=True)[0] == 0.0
    assert run([1.0] + [0.0] * 51, 0.50)[0] > 0.0
    # Equilibrio lateral exige y muito acima da grade ilustrativa.
    assert be["T22-B"] > 0.15 and be["T22-C"] > be["T22-B"]
    # Whipsaw: reabrir no pico recupera so parte do piso perdido.
    assert whip_wait < whip_reopen < whip_base
    print()
    print("Self-checks: OK")

    with open(RESULTS_PATH, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "path", "base", "seg_0.25", "seg_0.5",
                    "seg_0.75", "margem_y", "liq_0.25", "liq_0.5",
                    "liq_0.75", "y_default"])
        for key, label, base, s25, s50, s75, marg, l25, l50, l75 in rows:
            w.writerow([key, label, f"{base:.2f}", f"{s25:.2f}",
                        f"{s50:.2f}", f"{s75:.2f}", f"{marg:.2f}",
                        l25, l50, l75, Y_DEFAULT])
        for key, label, _ in paths[:3]:
            w.writerow([key + "-BE", label + " breakeven y (f=0.5)",
                        f"{be[key]:.6f}", "", "", "", "", "", "", "",
                        Y_DEFAULT])
        for h, nav_hit, years in loss_rows:
            w.writerow([f"T22-LOSS-{h:.0%}", "lending haircut f=0.5",
                        f"{nav_hit:.4f}", f"{years:.2f}", "", "", "",
                        "", "", "", Y_DEFAULT])
        w.writerow(["T22-WHIP", "intraday +60% closes flat",
                    f"{whip_base:.2f}", "", f"{whip_wait:.2f}",
                    f"{whip_reopen:.2f}", "", "", "", "", Y_DEFAULT])
    print(f"Wrote {RESULTS_PATH}")


if __name__ == "__main__":
    main()

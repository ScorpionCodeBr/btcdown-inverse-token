#!/usr/bin/env python3
"""
T38 — composabilidade: DOWN como colateral em loop de emprestimo.

Premissa questionada: o DOWN e um ativo terminal, segurado ate o
resgate. Um ERC-20 transferivel e componivel: o holder pode depositar
DOWN num mercado de emprestimo, tomar USDC emprestado contra ele,
comprar mais DOWN e repetir (loop). O vault continua solvente e a
fronteira dele continua +100%/semana (pacote section-10) — mas a
fronteira do HOLDER desaba: com LTV alvo l, a posicao e
equity/(1-l) (exposicao efetiva -1/(1-l): LTV 50% -> -2x, 75% ->
-4x) e a liquidacao do mercado de emprestimo dispara numa alta
semanal do BTC de r_liq = 1 - l/LTV_liq. Com LTV_liq ilustrativo de
85%: LTV 50% liquida a +41,18%/semana, 67% a +21,57%, 75% a
+11,76% — uma semana comum de alta, nao uma emboscada. E a
liquidacao forcada vende DOWN no secundario justamente na alta,
pressionando desconto contra o NAV (efeito sistemico fora do
modelo: aqui so o holder em loop e medido).

Variantes (equity inicial US$ 90.000, 52 semanas, retorno semanal
do DOWN = pacote section-10: (1-r)*(1-settle) + funding/52, com
funding +5,6%/ano e settle maker 0,03% — convencao das T20-T37;
sem_loop reproduz o pacote, plano US$ 93.708,98):
- SEM_LOOP: holder -1x (regua).
- LOOP50 / LOOP67 / LOOP75: LTV alvo 50% / 2/3 / 75%, re-alavanca
  toda semana de volta ao alvo. Divida em USDC a 8%/ano
  (ilustrativo, nao cotacao — taxa de mercado de emprestimo nao
  foi medida; e o parametro que decide o carry).
- Liquidacao: se no caminho semanal (monotono, simplificacao) o
  LTV cruza 85%, a posicao e vendida no limiar com desconto
  ilustrativo de 2% sobre o valor do colateral no limiar; o que
  sobra vira caixa parado pelo resto do ano. Custo de montar/
  re-alavancar o loop omitido (teto otimista do loop).

Morte/liquidacao so no fechamento semanal ou no limiar monotono:
pico intra-semana que reverte nao e modelado (fronteiras
otimistas para o loop). Caminhos a mao, sem historia real (M9):
a frequencia de semanas de +12%/+22%/+41% decide quantas vezes
cada loop liquida de verdade. Nenhum mercado de emprestimo
aceitou DOWN como colateral — LTV, LTV_liq, taxa e desconto sao
grades, nao fatos (M4).
"""

import csv
import os

EQUITY0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
BORROW = 0.08          # ilustrativo, nao cotacao
LTV_LIQ = 0.85         # ilustrativo
LIQ_DISCOUNT = 0.02    # ilustrativo
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t38_loop.csv")
VARIANTS = ["sem_loop", "loop50", "loop67", "loop75"]
LTV = {"sem_loop": 0.0, "loop50": 0.50, "loop67": 2.0 / 3.0,
       "loop75": 0.75}


def down_factor(r):
    """Retorno semanal do DOWN (pacote section-10)."""
    if r >= 1.0:
        return 0.0
    return (1.0 - r) * (1.0 - SETTLE) + FUNDING / 52.0


def r_liq(ltv):
    """Alta semanal do BTC que cruza o LTV de liquidacao."""
    if ltv == 0.0:
        return 1.0  # sem divida: so a fronteira do vault, +100%
    return 1.0 - ltv / LTV_LIQ


def run(returns, variant):
    ltv = LTV[variant]
    equity = EQUITY0
    position = equity / (1.0 - ltv)
    debt = position - equity
    for r in returns:
        if debt > 0.0 and r >= r_liq(ltv):
            # Liquidado no limiar: colateral vale debt/LTV_LIQ
            # naquele instante; venda com desconto ilustrativo.
            collateral_at_liq = debt / LTV_LIQ
            return max(0.0, collateral_at_liq * (1.0 - LIQ_DISCOUNT)
                       - debt)
        position *= down_factor(r)
        debt *= 1.0 + BORROW / 52.0
        equity = position - debt
        if equity <= 0.0:
            return 0.0
        # Re-alavanca ao LTV alvo (custo omitido: teto do loop).
        position = equity / (1.0 - ltv)
        debt = position - equity
    return equity


def path(returns):
    return (returns + [0.0] * 52)[:52]


SCENARIOS = [
    ("T38-A", "Plano 52 sem", path([0.0] * 52)),
    ("T38-B", "Volatil +10%/-9,09% sem", path([0.10, -1.0 / 11.0] * 26)),
    ("T38-C", "Crash -10%/sem x13", path([-0.10] * 13)),
    ("T38-D", "Alta +50% x2 sem", path([0.50, 0.50])),
    ("T38-E", "Queda -50% x2 sem", path([-0.50, -0.50])),
    ("T38-F", "+50% depois -33,3% (reversao)", path([0.50, -1.0 / 3.0])),
    ("T38-G", "-50% depois +90% (rebote)", path([-0.50, 0.90])),
    ("T38-H", "+10% depois emboscada +90%", path([0.10, 0.90])),
    ("T38-I", "Alta lenta +2%/sem x52", path([0.02] * 52)),
    ("T38-J", "Queda lenta -2%/sem x52", path([-0.02] * 52)),
    ("T38-K", "Alta +15% 1 sem, depois plano", path([0.15])),
    ("T38-L", "Alta +25% 1 sem, depois plano", path([0.25])),
]


def main():
    # Self-checks: sem_loop reproduz o pacote; limiares de
    # liquidacao pela formula; exposicao efetiva -1/(1-l);
    # loop75 liquida na semana de +15% e loop50 nao; no crash o
    # loop amplifica, no plano o carry da divida cobra.
    assert abs(run(path([0.0] * 52), "sem_loop") - 93_708.98) < 0.01
    assert abs(r_liq(0.50) - (1.0 - 0.50 / 0.85)) < 1e-12
    assert abs(r_liq(0.75) - 0.11764705882352944) < 1e-12
    assert abs(1.0 / (1.0 - 0.75) - 4.0) < 1e-12
    assert run(path([0.15]), "loop75") < EQUITY0 * 0.5
    assert run(path([0.15]), "loop50") > run(path([0.15]), "loop75")
    assert run(path([-0.10] * 13), "loop75") > run(path([-0.10] * 13),
                                                   "sem_loop")
    assert run(path([0.0] * 52), "loop75") < EQUITY0
    # Liquidacao no limiar: nao e zero terminal do vault, e venda
    # forcada com desconto que preserva fracao da equity — maior
    # quanto maior o LTV alvo, porque o limiar chega mais cedo
    # (loop75: US$ 41.294,12 = 45,88% da equity; loop50 liquida
    # tarde e preserva so 15,29%). O custo e sair do mercado:
    # na reversao o liquidado nao participa da recuperacao.
    liq = run(path([0.90]), "loop75")
    assert abs(liq - 41_294.12) < 0.01
    assert abs(run(path([0.90]), "loop50") - 13_764.71) < 0.01

    rows = []
    print(f"{'cenario (equity US$ 90 mil)':<38} | "
          + " | ".join(f"{v:>11}" for v in VARIANTS))
    print("-" * 104)
    for key, label, returns in SCENARIOS:
        vals = {v: run(returns, v) for v in VARIANTS}
        rows.append({"key": key, "scenario": label,
                     **{f"{v}_usd": f"{vals[v]:.2f}" for v in VARIANTS}})
        print(f"{label:<38} | "
              + " | ".join(f"{vals[v]:>11,.2f}" for v in VARIANTS))
    print("\nLimiar de liquidacao (alta semanal do BTC): "
          + ", ".join(f"{v} +{r_liq(LTV[v]) * 100:.2f}%"
                      for v in VARIANTS))
    print("Exposicao efetiva: "
          + ", ".join(f"{v} -{1.0 / (1.0 - LTV[v]):.2f}x"
                      for v in VARIANTS))
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResultados em {RESULTS_PATH}")


if __name__ == "__main__":
    main()

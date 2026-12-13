#!/usr/bin/env python3
"""
T25 — reserva de suavizacao intertemporal: o seguro se autofinancia?

Premissa questionada: cada semana/coorte do DOWN se sustenta sozinha.
E se o vault reter parte dos ganhos das semanas boas numa reserva
(with-profits) e usa-la para amortecer as semanas ruins — um fundo de
seguro que nasce dos proprios ganhos, em vez de ser pre-financiado
segregando colateral (T22) ou cobrado como taxa (Tese 9)?

Mecanica modelada (pacote secao 10, semanal, 52 semanas, NAV0 =
US$ 90.000): o NAV do holder H fica investido como no pacote; a
reserva R fica em caixa (USDC, sem rendimento). A cada semana, sobre
o resultado do H:
  ganho G > 0: transfere retain*G de H para R;
  perda L < 0: transfere min(R, cover*|L|) de R para H.
Variantes: SUAVE (retain 30%, cover 50%) e FORTE (retain 50%,
cover 100%). Total economico = H + R (a reserva pertence a coorte;
se ela fica fora do preco de mint/resgate, quem entra/sai arbitra —
ver a tese). Semana de +100% liquida H; R sobrevive em caixa, mas
so se ja existia: emboscada na semana 1 encontra R = 0.

A aritmetica que decide: suavizar nao cria dinheiro. O total H+R so
difere do pacote pelo arrasto do caixa (R fora do short nao ganha
funding nem o crash, e nao perde o rally) e pela fronteira (+100%
zera H, nao R). O que a reserva compra e a FORMA do caminho do H
(volatilidade menor, piso pos-liquidacao) pago com participacao
menor nos ganhos — e o preco e transferencia entre coortes: quem
financiou a reserva no crash subsidia quem entrar depois, salvo
regra de entrada/saida que precifique R (ai a suavizacao vira
contabilidade, nao seguro).

Ressalvas: caminhos a mao, sem historia real (M9); funding constante
(M8); fronteira otimista; coorte unica sem entrada/saida na tabela
(o arbitrio de coorte e quantificado a parte, em aritmetica);
reserva em caixa sem rendimento e sem risco de emissor; parametros
30/50 e 50/100 a priori, sem busca em grade; reabertura pos-
liquidacao com R nao modelada (total fica em caixa).
"""

import csv
import os

NAV0 = 90_000.0
SETTLE = 0.0003
FUNDING_ANNUAL = 0.056
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t25_reserva.csv")


def weekly_factor(r):
    return (1.0 - r) * (1.0 - SETTLE) + FUNDING_ANNUAL / 52.0


def pacote(weekly):
    nav = NAV0
    for r in weekly:
        if nav <= 0.0:
            continue
        nav = 0.0 if r >= 1.0 else nav * weekly_factor(r)
    return nav


def suavizado(weekly, retain, cover):
    """Retorna (H, R, max_R, semanas_com_cobertura)."""
    h, reserve, max_r, covered = NAV0, 0.0, 0.0, 0
    for r in weekly:
        if h <= 0.0:
            continue
        if r >= 1.0:
            h = 0.0
            continue
        new_h = h * weekly_factor(r)
        pnl = new_h - h
        if pnl > 0.0:
            move = retain * pnl
            h, reserve = new_h - move, reserve + move
        else:
            move = min(reserve, cover * (-pnl))
            if move > 0.0:
                covered += 1
            h, reserve = new_h + move, reserve - move
        max_r = max(max_r, reserve)
    return h, reserve, max_r, covered


def paths():
    return [
        ("T25-A", "Flat 52w", [0.0] * 52),
        ("T25-B", "Sideways +5%/-4.76% 52w", [0.05, -1.0 / 21.0] * 26),
        ("T25-C", "Volatile +10%/-9.09% 52w", [0.10, -1.0 / 11.0] * 26),
        ("T25-D", "Crash -10%/wk x13, flat", [-0.10] * 13 + [0.0] * 39),
        ("T25-E", "Rally +5%/wk x13, flat", [0.05] * 13 + [0.0] * 39),
        ("T25-F", "Ambush +60% wk1, flat", [0.60] + [0.0] * 51),
        ("T25-G", "Ambush +100% wk1, flat", [1.00] + [0.0] * 51),
        ("T25-H", "Crash then ambush +100%", [-0.10] * 13 + [1.00] + [0.0] * 38),
        ("T25-I", "Rally +2%/wk x52", [0.02] * 52),
        ("T25-J", "Slide -2%/wk x52", [-0.02] * 52),
        ("T25-K", "Wide sideways +20%/-16.67% 52w", [0.20, -1.0 / 6.0] * 26),
        # Ordem importa: mesmo conjunto de semanas, sequencias opostas.
        ("T25-L", "Crash first, rally after", [-0.10] * 13 + [0.05] * 13 + [0.0] * 26),
        ("T25-M", "Rally first, crash after", [0.05] * 13 + [-0.10] * 13 + [0.0] * 26),
    ]


def self_checks():
    # Pacote plano = numero conhecido das T20-T24.
    assert abs(pacote([0.0] * 52) - 93_708.98) < 0.01
    # Emboscada semana 1: reserva ainda nao existe, total = pacote = 0.
    h, r, _, _ = suavizado([1.00] + [0.0] * 51, 0.30, 0.50)
    assert h == 0.0 and r == 0.0
    # Uma semana de -50%: ganho bruto do pacote; SUAVE retem 30% dele.
    gain = NAV0 * weekly_factor(-0.50) - NAV0
    h, r, _, _ = suavizado([-0.50], 0.30, 0.50)
    assert abs(r - 0.30 * gain) < 1e-6
    assert abs(h + r - NAV0 * weekly_factor(-0.50)) < 1e-6
    # Conservacao no instante da transferencia nao e conservacao no
    # tempo: no crash longo o total suavizado fica ABAIXO do pacote
    # (caixa fora do short), no rally longo fica ACIMA (caixa fora
    # da perda) — e exatamente o arrasto, nao criacao de valor.
    crash = [-0.10] * 13 + [0.0] * 39
    h, r, _, _ = suavizado(crash, 0.30, 0.50)
    assert h + r < pacote(crash)
    # Rally puro: nenhuma semana de ganho, reserva nunca nasce e o
    # total e IDENTICO ao pacote — a suavizacao nao protege quem
    # entra no topo; ela so existe para quem ja ganhou antes.
    rally = [0.05] * 13  # sem cauda plana: funding financiaria R
    h, r, _, _ = suavizado(rally, 0.30, 0.50)
    assert r == 0.0 and abs(h - pacote(rally)) < 1e-6
    # Crash antes da emboscada: a reserva vira piso; sem crash, zero.
    h, r, _, _ = suavizado([-0.10] * 13 + [1.00] + [0.0] * 38, 0.30, 0.50)
    assert h == 0.0 and r > 0.0


def main():
    self_checks()
    rows = []
    print(f"{'path':<34} | {'pacote':>12} | {'suave H':>12} {'R':>10} "
          f"{'total':>12} | {'forte H':>12} {'R':>10} {'total':>12}")
    print("-" * 122)
    for key, label, weekly in paths():
        p = pacote(weekly)
        sh, sr, smax, scov = suavizado(weekly, 0.30, 0.50)
        fh, fr, fmax, fcov = suavizado(weekly, 0.50, 1.00)
        rows.append({
            "key": key, "path": label, "pacote_usd": f"{p:.2f}",
            "suave_h": f"{sh:.2f}", "suave_r": f"{sr:.2f}",
            "suave_total": f"{sh + sr:.2f}", "suave_max_r": f"{smax:.2f}",
            "suave_semanas_cobertura": scov,
            "forte_h": f"{fh:.2f}", "forte_r": f"{fr:.2f}",
            "forte_total": f"{fh + fr:.2f}", "forte_max_r": f"{fmax:.2f}",
            "forte_semanas_cobertura": fcov,
        })
        print(f"{label:<34} | {p:>12,.2f} | {sh:>12,.2f} {sr:>10,.2f} "
              f"{sh + sr:>12,.2f} | {fh:>12,.2f} {fr:>10,.2f} "
              f"{fh + fr:>12,.2f}")
    # Arbitrio de coorte (aritmetica): apos o crash de 13 semanas, a
    # reserva SUAVE por US$ 90.000 iniciais e sr; um entrante novo de
    # mesmo tamanho que nao pague pela reserva dilui a cobertura dos
    # antigos pela metade se R for socializada pro-rata ao H.
    _, sr_crash, _, _ = suavizado([-0.10] * 13, 0.30, 0.50)
    h_crash, _, _, _ = suavizado([-0.10] * 13, 0.30, 0.50)
    print(f"\nCohort check after 13w crash: H={h_crash:,.2f} "
          f"R={sr_crash:,.2f} R/H={sr_crash / h_crash:.2%}; a same-size "
          f"entrant paying nothing for R halves incumbents' cover "
          f"if R is socialised pro-rata.")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved to {RESULTS_PATH}")
    print("Self-checks: OK (flat package US$ 93,708.98; week-1 +100% "
          "ambush zeroes both tracks, R not yet funded; crash-then-"
          "ambush leaves R as floor; totals differ from package only "
          "by cash drag)")


if __name__ == "__main__":
    main()

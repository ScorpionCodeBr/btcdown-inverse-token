# Tese 116 — Reset total no gatilho de teto

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t116_reset_teto.py`
> (semente fixa 116), cenário 129 cruza os mesmos.

## A pergunta

A T115 mediu o híbrido banda larga OU teto de
desvio, mas o trade do teto continuava parcial
(λ W10L10): o desvio pós-decisão passava do teto
nominal (D15 entregava ~17,5%, não 15%), porque o
trade parcial deixa (1−λ) do desvio. A ressalva
deixou "reset total (λ = 1) só no gatilho de teto"
fora da grade. Se o teto é a promessa, por que
corrigir só uma fração dela? Reset total quando o
desvio pré-chamada ≥ teto×NAV (delta volta a
−NAV naquele dia); banda sozinha segue parcial.
Quanto custa, em giro e NAV, zerar em vez de
amortecer?

## O desenho medido

Pares parciais da T115 (BT6D15, BT9D15/D20/D25,
BT12D15/D20) contra os mesmos pares com reset
(sufixo R), tudo com W10L10. Referências L1
diário, BT6/BT9/BT12 sem teto e oráculo BT3. Gas
LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, c = 10 bps sobre
|trade|, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de
90 dias por forma (σ = 3,5%/dia, histórico prévio
de 90 dias, fase inicial aleatorizada 0–60 dias,
NAV inicial US$ 90.000). Resets medianos em
90 dias: D15 7–10, D20 4, D25 2 — o reset é
evento raro, não rotina. Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de
48,9%/50,0%/50,0%.

## Os números

- **O reset entrega o teto no p90, não na
  mediana.** Desvio máximo carregado p90 cai para
  logo abaixo do teto nominal em todos os pares:
  D15 24,8–25,8% → 14,9% do NAV, D20
  27,3–28,1% → 19,8%, D25 30,0–30,9% → 24,7%
  (LIN/QUAD × 3 formas × F̄ ∈ {10; 50}). A mediana
  do desvio máximo mal se move no D20/D25
  (19,9% → 18,8–18,9%; 24,1–24,2% →
  22,8–22,9%) e cai mais no D15 (17,3–17,8% →
  14,3–14,4%): o máximo mediano costuma ser o dia
  anterior ao gatilho ou um salto de um dia, que
  nenhum fechamento diário desfaz. Quem promete
  p90 ganha; quem promete mediana, pouco.
- **Menos chamadas, mais giro.** Chamadas medianas
  caem 1–3 em todos os pares (BT9D20 16–17 → 15;
  BT12D20 13–14 → 11; BT9D15 20 → 16–17; BT6D15
  25–26 → 22–23) e o desvio médio carregado cai
  ~1 ponto (BT9D20 6,2–6,3% → 5,2%), mas o giro
  mediano sobe US$ 12,6 mil a US$ 38,0 mil em
  90 dias conforme o par (D25 o menor, D15 o
  maior) — o reset negocia o desvio inteiro de
  uma vez, a c = 10 bps.
- **NAV mediano ambíguo, confiabilidade sobe
  sempre.** Contra o par parcial, o reset muda o
  NAV mediano de −US$ 859,43 a +US$ 370,67
  conforme par/F̄/célula, sem sinal consistente
  (BT9D20: −US$ 655,59 a +US$ 251,68 a F̄ = 10,
  −US$ 380,16 a +US$ 229,45 a F̄ = 50) — dentro ou
  perto do ruído de 2.000 caminhos. Já a fração
  vencendo o L1 sobe nas 72 células par × modo ×
  forma × F̄ (+0,45 a +7,25 pontos; BT9D20 a
  F̄ = 50: 82,3–91,0% → 86,7–96,2%): o reset
  troca dose de λ por fidelidade de delta, e o
  resultado fica mais confiável mesmo quando a
  mediana não sobe.
- **Reset não resgata banda larga demais.**
  BT12D20R perde da BT6 sem teto em NAV nas 6
  células a F̄ = 10 (−US$ 1.064,47 a −US$ 119,38)
  e em 4 de 6 a F̄ = 50; BT9D15R perde da BT9D20
  parcial nas 12 células. A dominância BT12D20 ×
  BT6 da T115 era do par parcial — com reset, o
  candidato volta a ser BT9D20R/BT9D25R se a
  promessa é p90 ≤ teto, ou o par parcial da T115
  se a promessa é mediana.

## Leitura

O candidato (banda, teto) da T115 ganha um
terceiro eixo: (banda, teto, reset?). Reset total
no teto é a forma barata de prometer p90 de
desvio máximo ≤ teto nominal — custa giro, não
chamadas, e o NAV mediano fica dentro do ruído —
mas não melhora a mediana do desvio máximo no
D20/D25 nem autoriza alargar a banda além do par
da T115. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T115 e do pacote
§10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos e a regra de reset são grade, não
estimativa nem cotação de keeper/gas (M4) — teto
com keeper intradia de verdade (checagem
subdiária), teto < 15%, BT15/BT18 com teto/reset,
reset parcial reforçado (λ = 0,75 no teto em vez
de 1), reset também na banda e c ≠ 10 bps fora
da grade; vencedor de grade tem viés de seleção
e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é p90 e fração
vencendo o L1, 72/72, não o NAV mediano); desvio
máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada maiores;
parte do ganho da banda larga é dose de λ, não
economia de custo, e pode não sobreviver a outra
janela/largura de rampa; funding fora do NAV; se
a chamada diária já acontece por outro motivo, o
F marginal é ~zero e o reset só custa giro;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de
medianas contra oráculo sem teto/reset; piso
zero, liquidação C1 não modelada além do zero do
NAV.

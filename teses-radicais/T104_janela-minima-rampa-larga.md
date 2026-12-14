# Tese 104 — Janela mínima e rampa larga

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t104_janela_minima.py`
> (semente fixa 104), cenário 117 cruza os mesmos.

## A pergunta

A T103 deixou o ótimo na borda da grade: a janela
10 era a melhor ou empatava nas três formas, e
ressalvou que janela ainda menor (5/7 dias) e
janela curta com rampa mais larga — para domar o
ruído do estimador — não foram medidas. Onde a
variância do φ̂ começa a cobrar, e a rampa larga
compensa a janela mínima?

## O desenho medido

Janelas 5/7/10 cruzadas com larguras de rampa
0,10/0,20/0,30 (λ = 0,25 já em φ̂ ≤ −largura,
λ = 1 em φ̂ ≥ 0) sob três formas de mesma média
de 30 dias (GEOM, MIN25, FIXO; φ = −0,4/+0,4,
metade dos dias em cada), 2.000 caminhos AR(1)
de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada
0–60 dias). Trocas medianas 3 e fração mediana
de dias φ<0 de 50,0% nas três formas.

## Os números

- **Janela 5 perde nas três formas; o ótimo é
  interior (7–10).** Na largura 0,10 a captura da
  janela 5 é 42,2% (GEOM), 29,9% (MIN25) e 31,5%
  (FIXO), contra 54,8%/38,3%/48,7% da janela 7 e
  56,9%/49,3%/48,4% da janela 10. A variância do
  estimador cobra exatamente onde a T103 previu:
  λ médio de 0,50 e λ < 0,99 em 71,1% dos dias na
  janela 5, contra 0,58 e 60–61% na janela 10 —
  o ruído corta exposição também onde φ > 0.
- **Rampa larga ajuda a janela 5, mas não
  resgata.** Alargar de 0,10 para 0,20/0,30 sobe
  a captura da janela 5 para 48,9%/47,8% (GEOM),
  31,8%/34,4% (MIN25) e 32,1%/38,0% (FIXO) — ganho
  real de até ~6,7 pontos, ainda abaixo de
  qualquer célula das janelas 7/10. Domar o ruído
  com a rampa não substitui observar mais dias.
- **Nas janelas 7/10 a largura é quase neutra na
  mediana e cobra giro.** O melhor de cada forma
  é W7L20 na GEOM (58,7%, US$ 88.463,29), W10L10
  na MIN25 (49,3%, US$ 86.084,65) e W10L30 na
  FIXO (52,0%, US$ 85.854,77) — diferenças dentro
  do ruído de amostragem entre células vizinhas.
  O giro mediano, porém, sobe monotonicamente com
  a largura (FIXO janela 10: US$ 281.319,62 →
  US$ 292.855,84 → US$ 305.071,09), enquanto a
  fração de caminhos vencendo o λ = 1 também sobe
  (73,6% → 75,8% → 77,5%): rampa larga é dose
  menor — vence mais vezes, gira mais, e a
  mediana quase não anda.

## Leitura

Fecha a grade da T103: encurtar além de ~7 dias
destrói o que a janela curta ganhou, e a rampa
larga é ajuste de dose, não conserto de janela.
O desenho que sai da sequência T90–T104 é janela
de 7–10 dias (um quarto a um terço da duração
típica de 30) com largura 0,10–0,20, casada com a
distribuição de durações que o M9 medir — não
janela mínima. Nada disto decide a Fase 2;
prepara a decisão junto da T26, T36, T90–T103 e
do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/janelas/
larguras são grade, não estimativa; φ e durações
simétricos entre regimes; captura é razão de
medianas; medianas de 2.000 caminhos têm erro de
amostragem e diferenças abaixo de ~0,5% não são
ranking (as células 7/10 empatam dentro disso);
NAV bruto de funding/custos, piso zero,
liquidação C1 não modelada além do zero do NAV
bruto; giro no CSV, sem custo de troca de λ
precificado além do giro do próprio reset.

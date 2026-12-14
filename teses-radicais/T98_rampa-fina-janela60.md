# Tese 98 — Rampa fina e janela 60: a janela decide, a largura não

> Tese radical (2026-12-13), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t98_rampa_janela.py`
> (semente fixa 98), cenário 111 cruza os mesmos.

## A pergunta

A T97 mediu rampas de largura 0,10/0,15/0,20 com
janela 30 e ressalvou explicitamente: sem varredura
fina nem janela 60. Larguras finas (0,05/0,075)
recuperam o resto da captura sem devolver a dose?
E a janela 60, que na T95 empatou com o oráculo a
φ fixo, melhora a rampa — ou só atrasa a saída
quando o regime troca?

## O desenho medido

Rampas 0,05/0,075/0,10 com janela 30 e 0,10/0,15
com janela 60, contra λ = 1, binário janela 30/60
e oráculo. 2.000 caminhos AR(1) de 90 dias por
regime (σ = 3,5%/dia, histórico prévio de 90 dias):
φ fixo em {−0,4; −0,1; 0; +0,1; +0,4} e troca de
sinal no dia 45 nos dois sentidos.

## Os números

- **Largura fina compra pouco e cobra dose.** A
  φ = −0,4 a captura sobe de 94,9% (largura 0,10,
  US$ 90.184,58) para 95,4% (0,075) e 96,1% (0,05,
  US$ 90.242,45), ainda abaixo dos 97,2% do
  binário; a φ = −0,1 não há ganho monotônico
  (68,4%/71,0%/69,6% contra 71,7% do binário —
  diferenças dentro do ruído de amostragem). O
  preço aparece onde φ ≥ 0: λ mediano a φ = 0 de
  0,60/0,63/0,65 (binário 0,56) e a φ = +0,1 de
  0,77/0,79/0,81 (binário 0,72). Afinar a rampa é
  andar de volta para o binário, sem chegar lá.
- **Janela 60 com φ estável é a melhor dose da
  família.** Rampa 0,10 janela 60 captura 100,0%
  a φ = −0,4 (US$ 90.429,36, mediana do oráculo) e
  λ mediano 0,71 a φ = 0 e 0,94 a φ = +0,1,
  contra 0,65/0,81 da janela 30; o binário janela
  60 captura 87,2% a φ = −0,1, o melhor número
  nesse regime. Ressalva: a rampa janela 60 a
  φ = −0,1 captura só 68,6% — com φ̂ perto de
  −0,1 ela mora dentro da rampa e dilui, enquanto
  o binário já está no canto.
- **Janela 60 na troca de regime é desastrosa.**
  Na troca − → + no dia 45, a rampa 0,10 janela
  60 captura −2,3% do ganho do oráculo (US$
  85.439,29, abaixo do λ = 1) contra 46,5% da
  janela 30; na troca + → −, 32,6% contra 68,7%.
  A janela longa passa metade da segunda metade
  do caminho lendo o regime antigo. É a T95 de
  novo, agora com a rampa: janela é aposta sobre
  a taxa de troca de regime, não sobre φ.

## Leitura

A varredura fina fecha a pergunta da largura:
0,10 segue o compromisso defensável, porque
afinar devolve dose por ~1 ponto de captura num
regime só. A pergunta que sobra é a janela, e ela
não se resolve em sintético: janela 60 domina se
o regime dura, e perde feio se troca a cada
~45 dias. Isso é exatamente o que o M9 precisa
medir — nível de φ **e** taxa de troca — antes de
qualquer λ adaptativo. Sem essa medição, janela
30 é o padrão prudente (nunca o melhor, nunca o
desastre). Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T97 e do pacote
§10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ são grade, não
estimativa; troca de regime é degrau único no
dia 45 (taxas de troca intermediárias não
medidas), histórico prévio de 90 dias no φ
inicial é generoso com a janela 60; medianas de
2.000 caminhos têm erro de amostragem e
diferenças abaixo de ~0,5% não são ranking (a
φ = −0,1 as larguras finas empatam); NAV bruto
de funding/custos, piso zero, liquidação C1 não
modelada além do zero do NAV bruto; giro no CSV,
sem custo de troca de λ precificado além do giro
do próprio reset.

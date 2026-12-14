# Tese 103 — Janela curta resgata o estimador

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t103_janela_curta.py`
> (semente fixa 103), cenário 116 cruza os mesmos.

## A pergunta

A T102 ressalvou que a janela (30) igual à duração
média (30) maximiza a ressonância da forma FIXO e
que janela menor sob duração regular não foi
medida. Encolher a janela resgata a captura — e
a que custo de dose, já que janela curta tem
estimador mais ruidoso?

## O desenho medido

Rampas 0,10 com janelas 10/15/20/30 sob três
formas de mesma média de 30 dias (GEOM, MIN25,
FIXO; φ = −0,4/+0,4, metade dos dias em cada),
2.000 caminhos AR(1) de 90 dias por forma
(σ = 3,5%/dia, histórico prévio de 90 dias, fase
inicial aleatorizada 0–60 dias). Trocas medianas 3
e fração mediana de dias φ<0 de 50,0% nas três
formas.

## Os números

- **Janela curta resgata, monotonicamente.** Na
  FIXO a captura sai de −4,9% (janela 30) para
  37,3% (20), 50,2% (15) e 55,2% (10), vencendo o
  λ = 1 em 73,8% dos caminhos contra 42,2% da
  janela 30. Na MIN25: −11,9% → 29,5% → 38,5% →
  36,4%. E nem a GEOM precisava da janela 30:
  48,4% → 52,3% → 57,8% → 63,1%.
- **O custo é dose, não giro.** A janela 10 mantém
  λ médio de 0,57–0,58 e λ < 0,99 em 60–61% dos
  dias, contra 0,62–0,63 e 54% da janela 30 — o
  ruído do estimador corta exposição também onde
  φ > 0. O giro mediano, porém, cai (FIXO:
  US$ 283.545,38 na janela 10 contra
  US$ 306.934,02 na 30): enxergar melhor gira
  menos que enxergar mal.
- **O ótimo medido é a borda da grade.** A janela
  10 é a melhor ou empata nas três formas; janela
  ainda menor (5/7 dias) não foi medida e é onde
  a variância do φ̂ deve começar a cobrar.

## Leitura

A cegueira da T102 era da janela, não do λ
adaptativo: com janela de um terço da duração
típica, mesmo regime perfeitamente regular volta
a ser legível. Isso muda a pergunta do M9 — não é
só medir a distribuição de durações, é casar a
janela com ela (janela ≲ duração típica/2 já
recupera metade do prêmio na FIXO). Nada disto
decide a Fase 2; prepara a decisão junto da T26,
T36, T90–T102 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/janelas são
grade, não estimativa; janela < 10 não medida;
largura da rampa fixa em 0,10 (janela curta com
rampa mais larga, para domar o ruído, não foi
medida); φ e durações simétricos entre regimes;
captura é razão de medianas; medianas de 2.000
caminhos têm erro de amostragem e diferenças
abaixo de ~0,5% não são ranking; NAV bruto de
funding/custos, piso zero, liquidação C1 não
modelada além do zero do NAV bruto; giro no CSV,
sem custo de troca de λ precificado além do giro
do próprio reset.

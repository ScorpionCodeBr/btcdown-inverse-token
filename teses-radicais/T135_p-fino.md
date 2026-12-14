# Tese 135 — p fino (0,25/0,75) sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t135_p_fino.py`
> (semente fixa 135), cenário 148 cruza os mesmos.

## A pergunta

A T134 ressalvou p fino (0,25/0,75) fora da grade:
mediu só p ∈ {0; 0,5; 1} e achou a razão
s*(p = 0,5)/s*(p = 0) com mediana 0,53–0,54, perto
do 0,5 da fórmula. Aqui p ∈ {0; 0,25; 0,5; 0,75}
(P00/P25/P50/P75), α ∈ {1,5; 1,75} (A150/A175),
impacto γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1))
casado com a quadrática a m = 10% do NAV,
γ-eq = 0,08, n ∈ {1; 4; 8} fatias, c = 10 bps,
s = 0 com s* derivado por célula. A pergunta é se
a razão s*(p)/s*(0) segue (1−p) também nos quartos
(0,75/0,50/0,25 previstos) ou se há curvatura que
a grade grossa da T134 escondia. A n = 1 o p é
irrelevante (células redundantes não simuladas; a
base de todo p > 0 é a linha P00 n = 1; p = 1 é a
identidade da T134). Pares BT9D15, BT9D20 (âncora)
e BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e
A75 no BT9D20; L1 diário e oráculo BT3 na mesma
forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de 50,0%
nas três. Identidades em self-check: n = 1 qualquer
p igual; p = 1 qualquer n igual a n = 1; custo a
p ∈ {0,25; 0,5; 0,75} pelo fator p + (1−p)/n^(α−1)
nos dois α, além das identidades de expoente da
T133.

## Os números

- **Sem curvatura: a razão segue (1−p) nos quartos.**
  Âncora, n = 4, mediana das 12 células: s* cai de
  US$ 18,46 (A150P00) para 13,33/9,00/4,51
  (P25/P50/P75) e de US$ 27,53 (A175P00) para
  19,92/12,29/5,93. A razão s*(p)/s*(0) por célula
  tem mediana 0,72/0,49/0,25 (A150) e 0,72/0,47/0,24
  (A175) a n = 4, e 0,75/0,48/0,24 e 0,76/0,48/0,23
  a n = 8 — contra 0,75/0,50/0,25 previstos, ou
  seja, levemente abaixo da reta (a T134, com outra
  semente, achou 0,53–0,54 a p = 0,5, levemente
  acima; o desvio troca de sinal entre sementes, o
  que o marca como ruído de razão de medianas, não
  curvatura). A economia mediana segue o mesmo
  desconto (A150 n = 4: US$ 831 → 600/405/203;
  A175: US$ 1.239 → 896/553/267).
- **A vantagem da banda a n = 1 replica.** Vantagem
  mediana da âncora sobre o L1 de US$ 4.266 (A150)
  e US$ 4.054 (A175); arrasto mediano da âncora
  US$ 2.661/2.885 contra US$ 5.945/5.910 do L1.
- **Dose forte segue sem separação — e esta semente
  mostra por quê.** UT45 contra a âncora: diferença
  mediana de NAV entre −US$ 77 e +US$ 5 nas 18
  combinações α × n × p, vencendo de 3 a 7 das 12
  células conforme a combinação. Na T134 a mesma
  diferença foi de −US$ 247 a −171 em todo p; a
  oscilação entre sementes é maior que o efeito,
  confirmando que contagem de células do UT45 é
  ruído de limiar, não ranking — nem resgate nem
  condenação robusta saem desta grade.
- **O teto não se move, de novo.** BT9D15UT675
  ganha fração vencendo da âncora em 12/12 células
  e BT9D25 em 0/12, com p90 do desvio máximo de
  14,9% (D15) e 24,7% (D25) do NAV, também a
  n = 4 com p = 0,75. p fino é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva da T134 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP é
s*(α, n)·(1−p) aproximadamente em todo o intervalo
de p medido (quartos inclusive), sem curvatura
detectável — interpolar linearmente em (1−p) entre
p = 0 e p = 1 é seguro dentro do ruído desta grade.
Cotar a venue (M4) continua precisando da curva
inteira (forma/expoente, nível, p, s); esta grade
só mostra que nenhum p fino resgata o diário nem
separa a dose forte. UT45 fora do candidato até
evidência fora do ruído — e a comparação T134 ×
T135 quantifica esse ruído. Teto D15/D20 pela
promessa declarada, como na T126. Nada disto decide
a Fase 2; prepara a decisão junto da T26, T36,
T90–T134 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ-eq fixo em
0,08, m fixo em 10% (m ≠ 10% com α ≠ 3/2 segue
fora da grade) e p estilizado (permanente real pode
ser descoberta de preço, não custo), hedge parcial
e movimento de preço durante o TWAP não modelados,
impacto como fração do NAV (supõe profundidade
escalando com o vault; capacidade é a T43), s* é
razão de medianas e não mediana da razão, c
correlacionado com |r|, rebate maker (c negativo),
teto entre 15% e 25%, alvo só-teto entre 4,5% e
6,75% e piso entre 0,50 e 0,75 fora da grade;
vencedor de grade tem viés de seleção e medianas
de 2.000 caminhos têm erro de amostragem —
diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é a razão seguindo (1−p) nos
quartos nos dois α e o p90 imóvel, não o NAV
mediano célula a célula nem a contagem do UT45,
que oscilou entre as sementes 134 e 135); desvio
máximo medido só no fechamento diário pós-decisão,
pico intradia e pré-chamada maiores; parte do ganho
do reforço é dose de λ, não economia de custo, e
pode não sobreviver a outra janela/largura de
rampa; funding fora do NAV; se a chamada diária já
acontece por outro motivo, o F marginal é ~zero e
teto apertado/dose forte vencem por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de medianas
contra oráculo sem teto/piso; piso zero, liquidação
C1 não modelada além do zero do NAV.

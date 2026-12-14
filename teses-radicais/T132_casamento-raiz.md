# Tese 132 — Ponto de casamento do impacto raiz

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t132_casamento_raiz.py`
> (semente fixa 132), cenário 145 cruza os mesmos.

## A pergunta

A T131 ressalvou que casar a raiz de Almgren com a
quadrática num trade de 10% do NAV é escolha da
grade: outro ponto muda o nível relativo das formas
e poderia inverter a leitura ("a raiz barateia a
banda"). Aqui κ = γ·√m com m ∈ {5%; 10%; 20%} do
NAV (R05/R10/R20), γ-eq = 0,08 fixo, contra a
quadrática pura; n ∈ {1; 4; 8}, c = 10 bps, s = 0
com s* derivado por célula. Casar a 5% barateia a
raiz em todo trade acima de 5% do NAV (κ menor);
casar a 20% encarece tudo abaixo de 20%. Pares
BT9D15, BT9D20 (âncora) e BT9D25 em UT675, UT45 nos
pares BT9D20/BT9D25 e A75 no BT9D20; L1 diário e
oráculo BT3 na mesma forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de 50,0%.
Identidades em self-check: casamento exato a
trade = m nos três m; razão raiz/quadrática √(m/x);
κ crescente em m (R05 < R10 < R20 ponto a ponto);
fatiar a raiz por 4 corta esse custo pela metade.
Identidade medida no CSV: R20 com n = 4 é
exatamente R05 com n = 1 (κ/√n igual; diferença
máxima 0,0 nas 768 linhas comparáveis), e o mesmo
vale para R10 n = 8 ≡ R05 n = 4 e R20 n = 8 ≡
R10 n = 4 — dobrar m duas vezes equivale a fatiar
por 4, como a aritmética manda.

## Os números

- **O ponto de casamento não inverte a banda — ele
  a reforça.** Vantagem mediana da âncora sobre o
  L1 diário a n = 1 (mediana das 12 células):
  quadrática US$ 3.765, R05 US$ 3.860, R10
  US$ 4.237, R20 US$ 4.785. A leitura da T131 não
  era artefato do casamento a 10%: quanto mais alto
  o casamento, maior a vantagem relativa da banda,
  porque o trade típico do L1 (~US$ 4,7 mil, 5,2%
  do NAV inicial) fica cada vez mais abaixo de m e
  paga a razão √(m/x) cheia, enquanto o da âncora
  (~US$ 12,1 mil, 13,4%) fica perto ou acima. A
  R20 a âncora até paga mais arrasto absoluto que
  na quadrática (US$ 3.364 contra US$ 3.134), mas o
  L1 paga muito mais (US$ 7.190 contra US$ 5.906).
- **O orçamento de TWAP escala com √m e segue
  abaixo do quadrático.** Âncora, n = 4, mediana
  das 12 células: s* = US$ 12,86 (R05), US$ 18,61
  (R10), US$ 26,02 (R20), contra US$ 35,03 na
  quadrática — razão ~√2 por dobra de m, como a
  identidade κ/√n prevê. Mesmo casando a 20% do
  NAV, fatiar a raiz paga ~3/4 do orçamento
  quadrático, antes do desconto (1−p) da T130. O
  L1 segue uma ordem abaixo (s* n = 4: US$ 3,81 a
  US$ 7,72 conforme m; US$ 8,04 na quadrática).
- **Dose forte segue sem licença.** UT45 contra a
  âncora a n = 1: diferença mediana de NAV entre
  +US$ 14 (R10) e +US$ 72 (R20), com fração
  vencendo o L1 maior em só 3–4 das 12 células em
  toda forma — o mesmo ruído de limiar da T130/T131,
  agora com sinal mediano levemente positivo e
  contagem contrária. Nenhum m separa o UT45 do
  UT675 de forma robusta.
- **O teto não se move, de novo.** BT9D15UT675
  ganha fração vencendo da âncora em 12/12 células
  nas quatro formas, BT9D25 perde em 0/12, e o p90
  do desvio máximo é imóvel: 14,9% (D15) e
  24,7% (D25) do NAV. O ponto de casamento é
  decisão de execução/orçamento, não de promessa.

## Leitura

A ressalva da T131 fecha a favor do candidato:
BT9D20UT675 segue, e a vantagem da banda sobre o
diário não depende do ponto de casamento escolhido
— ela cresce com m. O que m muda é o preço do
TWAP: s* ∝ √m (âncora n = 4: ~US$ 13 a m = 5%,
~US$ 19 a 10%, ~US$ 26 a 20%, sempre abaixo dos
~US$ 35 quadráticos), antes do (1−p) da T130.
Cotar a venue (M4) continua precisando da curva
inteira (forma, nível, p, s); esta grade só mostra
que nenhuma calibração razoável da raiz resgata o
diário nem a dose forte. UT45 fora do candidato até
evidência fora do ruído. Teto D15/D20 pela promessa
declarada, como na T126. Nada disto decide a
Fase 2; prepara a decisão junto da T26, T36,
T90–T131 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/m/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ-eq fixo em
0,08 (a T131 cobriu 0,04 a m = 10%), expoente entre
3/2 e 2, impacto permanente p > 0 sob a raiz
(compõe com a T130, não medido junto), hedge
parcial e movimento de preço durante o TWAP não
modelados, impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é a
T43), s* é razão de medianas e não mediana da
razão, c correlacionado com |r|, rebate maker
(c negativo), teto entre 15% e 25%, alvo só-teto
entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora
da grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é a vantagem da banda crescendo
com m, o s* ∝ √m abaixo do quadrático e o p90
imóvel, não o NAV mediano célula a célula nem a
contagem de células do UT45); desvio máximo medido
só no fechamento diário pós-decisão, pico intradia
e pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa; funding
fora do NAV; se a chamada diária já acontece por
outro motivo, o F marginal é ~zero e teto
apertado/dose forte vencem por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de medianas
contra oráculo sem teto/piso; piso zero, liquidação
C1 não modelada além do zero do NAV.

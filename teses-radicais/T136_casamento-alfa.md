# Tese 136 — ponto de casamento m sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t136_casamento_alfa.py`
> (semente fixa 136), cenário 149 cruza os mesmos.

## A pergunta

A T135 ressalvou m ≠ 10% com α ≠ 3/2 fora da grade:
a T132 variou o ponto de casamento m só na raiz
(α = 1,5) e as T133–T135 fixaram m = 10% do NAV.
Aqui α ∈ {1,5; 1,75} (A150/A175), m ∈ {5%; 10%;
20%} do NAV (M05/M10/M20), p ∈ {0; 0,5} (P00/P50),
impacto γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1))
casado com a quadrática a trade = m, γ-eq = 0,08,
n ∈ {1; 4} fatias, c = 10 bps, s = 0 com s*
derivado por célula. Como o coeficiente escala com
m^(2−α), a previsão é s*(m)/s*(10%) ≈
(m/0,10)^(2−α): 0,71/1,41 em A150 e 0,84/1,19 em
A175 para m = 5%/20%, com o desconto (1−p) da
T134/T135 compondo por cima. A pergunta é se a
razão segue esse expoente nos dois α e se algum m
resgata o diário, separa a dose forte ou move o
teto. A n = 1 o p é irrelevante (células redundantes
não simuladas; a base de todo p > 0 é a linha P00
n = 1 do mesmo α/m). Pares BT9D15, BT9D20 (âncora)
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
três formas; fração mediana de dias φ<0 de
51,1%/50,0%/50,0%. Identidades em self-check:
casamento exato a trade = m nos dois α e três m,
coeficiente escalando com (m/0,10)^(2−α) em
qualquer trade, n = 1 qualquer p igual, custo a
p = 0,5 pelo fator 0,5 + 0,5/n^(α−1), além das
identidades de expoente da T133. No CSV,
A150M20P00 a n = 4 é exatamente A150M05P00 a n = 1
(√0,20/2 = √0,05: fatiar por 4 a p = 0 equivale a
casar quatro vezes mais baixo sem fatiar).

## Os números

- **A razão segue (m/0,10)^(2−α) nos dois α.**
  Âncora, n = 4, p = 0, mediana das 12 células:
  s* vai de US$ 13,29 (M05) para 20,03 (M10) e
  27,38 (M20) em A150, e de 22,34 para 28,14 e
  34,02 em A175. A razão s*(m)/s*(10%) por célula
  tem mediana 0,68/1,44 (A150, p = 0) e 0,65/1,42
  (p = 0,5), e 0,81/1,22 (A175, p = 0) e 0,85/1,20
  (p = 0,5) — contra 0,71/1,41 e 0,84/1,19
  previstos. O desconto (1−p) compõe: a p = 0,5 o
  s* cai a cerca de metade em todo m (A150:
  6,54/9,39/13,72; A175: 12,25/13,63/16,33).
- **A vantagem da banda cresce com m, mais devagar
  em α maior.** Vantagem mediana da âncora sobre o
  L1 a n = 1: US$ 4.072 → 4.466 → 4.929 em A150 e
  US$ 4.045 → 4.144 → 4.274 em A175 (m = 5/10/20%).
  Casar mais alto encarece o impacto de todos, mas
  o diário — trades pequenos e frequentes, abaixo
  de m — paga proporcionalmente mais quando α < 2,
  e esse efeito encolhe quando α → 2. Nenhum m
  resgata o diário: a vantagem nunca cai abaixo de
  ~US$ 4,0 mil nesta grade.
- **Dose forte segue sem separação — agora com o
  sinal trocado.** UT45 contra a âncora: diferença
  mediana de NAV entre −US$ 87 e +US$ 102 nas 18
  combinações α × m × p/n, vencendo de 3 a 10 das
  12 células conforme a combinação (131/216 no
  total, mediana geral +US$ 33). Na T134 a mesma
  diferença foi negativa em todo p e na T135 ficou
  em torno de zero; a oscilação entre sementes
  continua maior que o efeito. O único padrão
  interno é a n = 1 com m = 20% o UT45 ficar
  negativo (−US$ 36 A150, −US$ 87 A175) e a n = 4
  positivo — coerente com a dose forte pagando
  mais impacto sem fatiar, mas dentro do ruído
  entre sementes, não é ranking.
- **O teto não se move, de novo.** BT9D15UT675
  ganha fração vencendo da âncora em 216/216
  células e BT9D25 em 0/216, com p90 do desvio
  máximo mediano de 14,9% (D15) e 24,7% (D25) do
  NAV, em todo α/m/p/n. m é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva da T135 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP é
s*(α, n)·(1−p)·(m/0,10)^(2−α) aproximadamente em
todo o retângulo medido (α de 1,5 a 1,75, m de 5%
a 20%, p em quartos) — as três escalas compõem sem
interação detectável além do ruído. Cotar a venue
(M4) continua precisando da curva inteira
(forma/expoente, nível/casamento, p, s); esta grade
só mostra que nenhum m resgata o diário nem separa
a dose forte, e que errar m por 2x erra o s* por
~1,2–1,4x, não por ordem de grandeza. UT45 fora do
candidato até evidência fora do ruído — e a
comparação T134 × T135 × T136 quantifica esse
ruído (sinal negativo, zero e positivo em três
sementes). Teto D15/D20 pela promessa declarada,
como na T126. Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T135 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ-eq fixo em
0,08 (γ-eq ≠ 0,08 sob α < 2 segue fora da grade),
p fino sob m ≠ 10% e n = 8 fora da grade e p
estilizado (permanente real pode ser descoberta de
preço, não custo), hedge parcial e movimento de
preço durante o TWAP não modelados, impacto como
fração do NAV (supõe profundidade escalando com o
vault; capacidade é a T43), s* é razão de medianas
e não mediana da razão, c correlacionado com |r|,
rebate maker (c negativo), teto entre 15% e 25%,
alvo só-teto entre 4,5% e 6,75% e piso entre 0,50
e 0,75 fora da grade; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é a razão seguindo
(m/0,10)^(2−α) nos dois α e o p90 imóvel, não o
NAV mediano célula a célula nem a contagem do
UT45, que trocou de sinal entre as sementes 134,
135 e 136); desvio máximo medido só no fechamento
diário pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho do reforço é dose de λ,
não economia de custo, e pode não sobreviver a
outra janela/largura de rampa; funding fora do NAV;
se a chamada diária já acontece por outro motivo, o
F marginal é ~zero e teto apertado/dose forte
vencem por construção; fronteira de liquidação com
delta derivado não medida além do desvio; captura é
razão de medianas contra oráculo sem teto/piso;
piso zero, liquidação C1 não modelada além do zero
do NAV.

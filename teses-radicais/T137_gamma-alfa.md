# Tese 137 — nível γ-eq sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t137_gamma_alfa.py`
> (semente fixa 137), cenário 150 cruza os mesmos.

## A pergunta

A T136 ressalvou γ-eq ≠ 0,08 sob α < 2 fora da
grade: as T128/T131 variaram o nível γ só a α = 2
e na raiz, e as T133–T136 fixaram γ-eq = 0,08.
Aqui α ∈ {1,5; 1,75} (A150/A175), γ-eq ∈ {0,04;
0,08; 0,16} (G04/G08/G16 — 20/40/80 bps extras
num trade de 10% do NAV), m = 10% do NAV,
p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), n ∈ {1; 4}
fatias, c = 10 bps, s = 0 com s* derivado por
célula. Como o custo é linear em γ, a previsão é
s*(γ)/s*(0,08) ≈ γ/0,08 (0,5/2,0), com o desconto
(1−p) das T134/T135 compondo por cima. A pergunta
é se a razão segue γ nos dois α e se algum γ
resgata o diário, separa a dose forte ou move o
teto. A n = 1 o p é irrelevante (células
redundantes não simuladas; a base de todo p > 0 é
a linha P00 n = 1 do mesmo α/γ). Pares BT9D15,
BT9D20 (âncora) e BT9D25 em UT675, UT45 nos pares
BT9D20/BT9D25 e A75 no BT9D20; L1 diário e oráculo
BT3 na mesma forma/n (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 50,0% nas três. Identidades em
self-check: custo linear em γ nos dois α,
casamento exato a trade = m = 10%, n = 1 qualquer
p igual, custo a p = 0,5 pelo fator
0,5 + 0,5/n^(α−1), além das identidades de
expoente da T133.

## Os números

- **A razão segue γ, levemente superlinear.**
  Âncora, n = 4, p = 0, mediana das 12 células:
  s* vai de US$ 9,65 (G04) para 17,86 (G08) e
  38,46 (G16) em A150, e de 13,74 para 26,25 e
  56,38 em A175. A razão s*(γ)/s*(0,08) por célula
  tem mediana 0,53/2,18 (A150, p = 0) e 0,46/2,20
  (p = 0,5), e 0,51/2,13 (A175, p = 0) e 0,44/2,17
  (p = 0,5) — contra 0,50/2,00 previstos. O excesso
  de ~10% a G16 é realimentação de NAV (impacto
  maior encolhe o NAV e o trade relativo cresce),
  não curvatura da fórmula, que é linear em γ por
  construção. O desconto (1−p) compõe: a p = 0,5
  o s* cai a cerca de metade em todo γ (A150:
  3,98/9,05/19,59; A175: 5,93/13,29/27,04).
- **A vantagem da banda cresce com γ.** Vantagem
  mediana da âncora sobre o L1 a n = 1: US$ 3.663
  → 4.335 → 5.463 em A150 e US$ 3.551 → 3.978 →
  4.965 em A175 (γ = 0,04/0,08/0,16). Impacto mais
  caro pune mais o diário (trades pequenos e
  frequentes pagam proporcionalmente mais quando
  α < 2); nenhum γ desta grade resgata o diário —
  nem a G04 a vantagem cai abaixo de ~US$ 3,5 mil.
- **Dose forte negativa nas 18 combinações — e o
  sinal segue trocando entre sementes.** UT45
  contra a âncora: diferença mediana de NAV entre
  −US$ 245 e −US$ 49 nas 18 combinações
  α × γ × p/n (42/216 células vencendo, mediana
  geral −US$ 140), pior a G16 (−US$ 132 a −245)
  que a G04 (−US$ 52 a −119) — coerente com a dose
  forte pagando mais impacto. Mas na T136 a mesma
  diferença foi positiva na mediana geral (+US$
  33) e na T135 ficou em torno de zero: o nível
  entre sementes oscila mais que o efeito, e só o
  gradiente interno em γ é legível, não um ranking
  absoluto.
- **O teto não se move, de novo.** BT9D15UT675
  ganha fração vencendo da âncora em 216/216
  células e BT9D25 em 0/216, com p90 do desvio
  máximo mediano de 14,9% (D15) e 24,7% (D25) do
  NAV, em todo α/γ/p/n. γ é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva da T136 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP é
s*(α, n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08)
aproximadamente em todo o retângulo medido
(α de 1,5 a 1,75, m de 5% a 20%, p em quartos,
γ de 0,04 a 0,16) — as quatro escalas compõem sem
interação detectável além do ruído e da
realimentação de ~10% a γ dobrado. Cotar a venue
(M4) continua precisando da curva inteira
(forma/expoente, nível γ e casamento m,
decomposição p, custo s); esta grade só mostra
que nenhum γ resgata o diário nem separa a dose
forte de forma estável entre sementes, e que
errar γ por 2x erra o s* por ~2,1–2,2x — é a
escala que mais importa cotar bem. UT45 fora do
candidato até evidência fora do ruído (sinal
negativo, zero, positivo e negativo nas sementes
134–137). Teto D15/D20 pela promessa declarada,
como na T126. Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T136 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ fino
(0,02/0,12), m ≠ 10% sob γ ≠ 0,08, p fino sob
γ ≠ 0,08 e n = 8 fora da grade e p estilizado
(permanente real pode ser descoberta de preço, não
custo), hedge parcial e movimento de preço durante
o TWAP não modelados, impacto como fração do NAV
(supõe profundidade escalando com o vault;
capacidade é a T43), s* é razão de medianas e não
mediana da razão, c correlacionado com |r|, rebate
maker (c negativo), teto entre 15% e 25%, alvo
só-teto entre 4,5% e 6,75% e piso entre 0,50 e
0,75 fora da grade; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é a razão seguindo γ
nos dois α, a vantagem crescendo com γ e o p90
imóvel, não o NAV mediano célula a célula nem a
contagem do UT45, que trocou de sinal entre as
sementes 134–137); desvio máximo medido só no
fechamento diário pós-decisão, pico intradia e
pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa; funding
fora do NAV; se a chamada diária já acontece por
outro motivo, o F marginal é ~zero e teto
apertado/dose forte vencem por construção;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de medianas
contra oráculo sem teto/piso; piso zero, liquidação
C1 não modelada além do zero do NAV.

# Tese 149 — γ = 0 exato (venue sem impacto), α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t149_gamma_zero.py`
> (semente fixa 149), cenário 162 cruza os mesmos.

## A pergunta

A T148 ressalvou γ = 0 exato fora da grade: as
T145/T147 desceram γ a 0,001, mas o limite γ = 0
(só c = 10 bps linear, nenhum impacto) não foi
medido. Aqui α ∈ {1,5; 1,75} (A150/A175),
γ-eq ∈ {0; 0,08} (G000/G080), m = 10% (M100),
p ∈ {0; 0,5} (P00/P50), n ∈ {1; 4} fatias, impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), c = 10 bps,
s = 0 com s* derivado por célula. A previsão
analítica: a γ = 0 o impacto é identicamente zero,
logo NAV, giro, chamadas e desvio não dependem de
α/p/n/m, a economia de fatiar é exatamente zero e
s* = 0 — qualquer custo s > 0 por ordem extra torna
fatiar estritamente perdedor e a execução colapsa
para n = 1. A pergunta é se a simulação confirma a
invariância exata, se a vantagem da âncora sobre o
L1 sobrevive sem impacto algum, e se algum α/p
separa o UT45 ou move o teto. A n = 1 o p é
irrelevante (células redundantes não simuladas).
Pares BT9D15, BT9D20 (âncora) e BT9D25 em UT675,
UT45 nos pares BT9D20/BT9D25 e A75 no BT9D20; L1
diário e oráculo BT3 na mesma forma/n (comparação
justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 51,1%/50,0%/50,0%. Identidades em
self-check: impacto identicamente zero a γ = 0 em
qualquer α/trade/p/n, custo pelo fator
p + (1−p)/n^(α−1), razão entre γ igual a γ/0,08,
economia fracionária (1−p) exata a γ > 0, n = 1
qualquer p igual, p = 1 qualquer n igual,
casamento exato a trade = m.

## Os números

- **Invariância exata a γ = 0.** O NAV mediano de
  todas as 8 regras é idêntico (spread máximo
  US$ 0,00) entre α ∈ {1,5; 1,75}, p ∈ {0; 0,5} e
  n ∈ {1; 4} nas 12 combinações forma × gas × F̄ —
  sem impacto, α/p/n/m são parâmetros mortos, como
  previsto. Exemplo GEOM/LIN/F̄ = 50: NAV da âncora
  US$ 86.242,61 nos dois α a γ = 0, contra
  US$ 84.444,28 (A150) e US$ 84.295,71 (A175) a
  γ = 0,08.
- **s* = 0 exato.** Nas 336 células BE a γ = 0, a
  economia de fatiar (n = 4 contra n = 1) e o s*
  por fatia extra são exatamente US$ 0 — qualquer
  s > 0 por ordem extra (gas, keeper, latência)
  torna fatiar estritamente perdedor. A γ = 0,08 o
  s* mediano da âncora é US$ 16,81 (faixa
  US$ 8,59–33,85 nas 48 células): o orçamento de
  fatiar nasce e morre com o impacto.
- **A banda vence mesmo sem impacto.** Vantagem
  mediana da âncora sobre o L1 a γ = 0 entre
  US$ 1.283 e US$ 4.956 nas 12 combinações únicas
  forma × gas × F̄ (mediana US$ 2.875), contra
  US$ 1.591–6.090 a γ = 0,08: cerca de 2/3 da
  vantagem é gas/chamadas evitadas, não impacto
  evitado — o candidato não depende de a venue ter
  impacto.
- **Dose forte sem separação.** UT45 contra a
  âncora a γ = 0: diferença mediana entre
  −US$ 318 e +US$ 235 nas 24 combinações únicas
  (14 positivas); a γ = 0,08, −US$ 344 a +US$ 212
  (49/144 positivas). Sinal oscilando entre as
  sementes 134–149; nenhum α/p separa o UT45.
- **O teto não se move.** Desvio máximo mediano do
  BT9D15UT675 abaixo do da âncora em 72/72 células
  e o do BT9D25 em 0/72, nos dois γ, com p90
  mediano de 14,9% (D15) e 24,7% (D25) do NAV.
  Teto é promessa, não execução.

## Leitura

A ressalva do γ = 0 fecha a favor do candidato:
BT9D20UT675 segue, e a decisão de fatiar tem um
interruptor limpo — se a cotação da venue (M4)
mostrar impacto ≈ 0 além do c linear, n = 1 sem
perda alguma e s nem precisa ser cotado; se houver
impacto, vale o orçamento multiplicativo das
T136–T148. E a banda/teto se justificam pelo
gas/chamadas mesmo no limite sem impacto, o que
protege o desenho de uma venue "perfeita". UT45
fora do candidato até evidência fora do ruído
(sinal oscilando entre as sementes 134–149). Teto
D15/D20 pela promessa declarada, como na T126.
Nada disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T148 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ = 0 é limite
idealizado (venue real sempre tem algum
impacto/spread além do c linear modelado; spread
fixo por ordem entraria como s > 0 e reforçaria
n = 1), n = 128, c correlacionado com |r|, rebate
maker (c negativo), teto entre 15% e 25%, alvo
só-teto entre 4,5% e 6,75% e piso entre 0,50 e
0,75 fora da grade; a invariância a γ = 0 é
identidade algébrica do modelo, não descoberta
empírica — o conteúdo medido é o tamanho da
vantagem da banda sem impacto e o UT45/teto
nesse limite; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é s* = 0 exato, a
vantagem da banda acima de US$ 1,2 mil sem impacto
e o p90 imóvel, não a contagem do UT45, que oscilou
entre as sementes 134–149); desvio máximo medido
só no fechamento diário pós-decisão, pico intradia
e pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo; funding fora do
NAV; se a chamada diária já acontece por outro
motivo, o F marginal é ~zero e teto apertado/dose
forte vencem por construção; fronteira de
liquidação com delta derivado não medida além do
desvio; captura é razão de medianas contra oráculo
sem teto/piso; piso zero, liquidação C1 não
modelada além do zero do NAV.

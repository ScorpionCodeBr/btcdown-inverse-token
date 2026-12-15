# Tese 147 — γ muito baixo (abaixo de 0,005) sob α < 2

> Tese radical (2026-12-15), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t147_gamma_muito_baixo.py`
> (semente fixa 147), cenário 160 cruza os mesmos.

## A pergunta

A T146 ressalvou γ abaixo de 0,005 fora da grade:
a T145 mediu γ-eq ∈ {0,005; 0,01; 0,02; 0,08} e a
escala s*(γ) extrapolou até 0,005, sem medir uma
venue quase sem impacto. Aqui α ∈ {1,5; 1,75}
(A150/A175), γ-eq ∈ {0,001; 0,002; 0,005; 0,08}
(G001/G002/G005/G080), m = 10% (M10), p ∈ {0; 0,5}
(P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)), n ∈ {1; 4}
fatias, c = 10 bps, s = 0 com s* derivado por
célula. A previsão é a razão s*(γ)/s*(0,08)
seguindo γ/0,08 = 0,0125/0,025/0,0625 (o custo é
linear em γ na fórmula) e o s* absoluto caindo a
centavos — fatiar deixaria de pagar qualquer custo
de ordem realista, sem mover a vantagem da banda
sobre o L1, que vem de gas/chamadas e não do
impacto. A pergunta é se a extrapolação se confirma
duas ordens de grandeza abaixo da base, se algum γ
separa a dose forte ou move o teto. A n = 1 o p é
irrelevante (células redundantes não simuladas; a
base de p = 0,5 é a linha P00 n = 1 do mesmo
α/γ). Pares BT9D15, BT9D20 (âncora) e BT9D25 em
UT675, UT45 nos pares BT9D20/BT9D25 e A75 no
BT9D20; L1 diário e oráculo BT3 na mesma forma/n
(comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000
caminhos AR(1) de 90 dias por forma (σ = 3,5%/dia,
histórico prévio de 90 dias, fase inicial
aleatorizada 0–60 dias, NAV inicial US$ 90.000).
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 48,9%/50,0%/50,0%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1)
nos dois α, razão de custo entre γ igual a γ/0,08
exato em qualquer trade/p, economia fracionária
(1−fator(p,n))/(1−fator(0,n)) igual a (1−p) exato,
razão de custo entre m igual a (m/0,10)^(2−α),
n = 1 qualquer p igual, p = 1 qualquer n igual,
casamento exato a trade = m, além das identidades
de expoente da T133.

## Os números

- **A escala extrapola, e o s* vira centavos.**
  Âncora, n = 4, p = 0, s* mediano: US$ 0,20/0,38/
  1,08/20,70 (A150, γ = 0,001/0,002/0,005/0,08) e
  US$ 0,29/0,56/1,53/29,40 (A175); a p = 0,5,
  metade disso. A economia total mediana de fatiar
  a γ = 0,001 é de só US$ 8,80 (A150) e US$ 12,86
  (A175) em 90 dias, contra US$ 931/1.323 a
  γ = 0,08.
- **A razão fica um pouco abaixo da reta.** Mediana
  das razões por célula s*(γ)/s*(0,08) da âncora:
  0,009–0,010 a γ = 0,001, 0,018–0,020 a 0,002 e
  0,053–0,058 a 0,005, contra 0,0125/0,025/0,0625
  previstos — a ordem de grandeza e a monotonicidade
  se confirmam, mas com a economia absoluta na casa
  de US$ 10–70, a razão de medianas carrega ruído
  proporcionalmente maior que nos γ da T145. Não é
  evidência contra a linearidade (a identidade de
  custo é exata em self-check); é o limite de leitura
  do s* como razão de medianas.
- **Nenhum γ resgata o diário.** Vantagem mediana
  da âncora sobre o L1 acima de ~US$ 3,0 mil nas 24
  combinações α × γ × p/n (mínimo US$ 3.021, máximo
  US$ 4.206), inclusive a γ = 0,001: a banda vence
  pelo gas/chamadas, não pelo impacto.
- **Dose forte sem separação.** UT45 contra a
  âncora: diferença mediana entre −US$ 329 e
  −US$ 20 nas 48 combinações α × γ × p/n × teto
  (96/576 células vencendo). Negativa nesta semente,
  mesma ordem de grandeza das sementes 134–146
  (< 0,4% do NAV): o sinal segue oscilando e nenhum
  γ separa o UT45.
- **O teto não se move.** O desvio máximo mediano
  do BT9D15UT675 fica abaixo do da âncora em
  288/288 células e o do BT9D25 em 0/288, com p90
  do desvio máximo mediano de 14,9% (D15) e 24,7%
  (D25) do NAV, em todo α/γ/p/n. γ é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva do γ abaixo de 0,005 fecha a favor do
candidato: BT9D20UT675 segue, e o orçamento
s*(α,n)·(1−p)·(m/0,10)^(2−α)·(γ/0,08) continua
multiplicativo até γ = 0,001 — com a consequência
prática de que, numa venue com γ dessa ordem,
fatiar (TWAP) não paga nem centavos de custo de
ordem extra e a decisão n volta a ser só janela/
risco de execução, enquanto a banda contra o L1
diário continua valendo milhares. Cotar a venue
(M4) continua precisando da curva inteira (α, γ,
m, p, s), mas cada parâmetro pode ser cotado e
aplicado separadamente. UT45 fora do candidato até
evidência fora do ruído (sinal oscilando entre as
sementes 134–147; nesta semente negativo). Teto
D15/D20 pela promessa declarada, como na T126.
Nada disto decide a Fase 2; prepara a decisão
junto da T26, T36, T90–T146 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — m fino
(7,5%/15%) sob γ ≠ 0,08, γ = 0 exato (venue sem
impacto algum, só c linear) e n = 128 fora da
grade e p estilizado (permanente real pode ser
descoberta de preço, não custo), hedge parcial e
movimento de preço durante o TWAP não modelados
(o marginal medido é teto, não piso), impacto como
fração do NAV (supõe profundidade escalando com o
vault; capacidade é a T43), s* é razão de medianas
e a razão s*(γ)/s*(0,08) é mediana de razões por
célula — a γ ≤ 0,005 a economia absoluta é de
dezenas de dólares e a razão fica ~20% abaixo da
reta, leitura limitada pelo ruído —, c
correlacionado com |r|, rebate maker (c negativo),
teto entre 15% e 25%, alvo só-teto entre 4,5% e
6,75% e piso entre 0,50 e 0,75 fora da grade;
vencedor de grade tem viés de seleção e medianas de
2.000 caminhos têm erro de amostragem — diferenças
abaixo de ~0,5% não são ranking (o sinal robusto
aqui é o s* em centavos a γ ≤ 0,002, a vantagem da
banda acima de US$ 3,0 mil em toda combinação e o
p90 imóvel, não o NAV mediano célula a célula nem
a contagem do UT45, que oscilou entre as sementes
134–147); desvio máximo medido só no fechamento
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

# Tese 139 — n = 16 fatias sob expoente α < 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t139_n16_alfa.py`
> (semente fixa 139), cenário 152 cruza os mesmos.

## A pergunta

A T138 ressalvou n = 16 fora da grade: a T138
mediu o TWAP a n ∈ {1; 4; 8} sob α < 2 e achou a
segunda dobra (4→8) valendo ~1/5 da primeira.
Aqui α ∈ {1,5; 1,75} (A150/A175), γ-eq = 0,08
(G08 — 40 bps extras num trade de 10% do NAV),
m = 10% do NAV, p ∈ {0; 0,5} (P00/P50), impacto
γ·m^(2−α)·NAV·x^α·(p + (1−p)/n^(α−1)),
n ∈ {1; 4; 8; 16} fatias, c = 10 bps, s = 0 com
s* derivado por célula. A previsão é retorno
decrescente ainda mais forte: o fator de impacto
a p = 0 cai de 1 para 0,50/0,35/0,25 (A150,
n = 4/8/16) e 0,35/0,21/0,125 (A175), então o
s* marginal de 8→16 (economia extra ÷
(8 × chamadas)) deve ficar perto de 1/3 do
marginal de 4→8. A pergunta é quanto vale essa
terceira dobra, se ela separa a dose forte ou
move o teto. A n = 1 o p é irrelevante (células
redundantes não simuladas; a base de todo p > 0 é
a linha P00 n = 1 do mesmo α). Pares BT9D15,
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
de dias φ<0 de 50,0%/50,0%/48,9%. Identidades em
self-check: custo pelo fator p + (1−p)/n^(α−1) em
n = 4/8/16 nos dois α, n = 1 qualquer p igual,
p = 1 qualquer n igual, casamento exato a trade =
m = 10%, além das identidades de expoente da T133.

## Os números

- **A terceira dobra vale ~1/3 da segunda.**
  Âncora, p = 0, mediana das 12 células: s* médio
  por fatia extra vai de US$ 19,55 (n = 4) para
  10,69 (n = 8) e 5,86 (n = 16) em A150 e de
  28,27 para 15,38 e 7,70 em A175; a economia
  total sobe de US$ 880 para 1.122 e 1.319 (A150)
  e de US$ 1.272 para 1.615 e 1.734 (A175). O s*
  marginal de 8→16 tem mediana de US$ 1,52 (A150)
  e 1,31 (A175) — 34%/26% do marginal de 4→8
  (US$ 4,41/5,00 nesta semente), perto do previsto
  pela forma do fator (36%/30%). A p = 0,5 o
  marginal de 8→16 cai para US$ 0,75/0,72 (s*
  médio a n = 16: 2,88/3,71). Ou seja: se a ordem
  extra custa mais que ~US$ 1,3–1,5 (p = 0) ou
  ~US$ 0,7 (p = 0,5), parar em 8 fatias; o
  orçamento das dobras anteriores não autoriza a
  terceira, e usar a média a n = 16 superestima o
  marginal em ~4–6x.
- **Nenhum n resgata o diário.** Vantagem mediana
  da âncora sobre o L1 no mesmo n: US$ 4.367
  (n = 1) → 3.614 (n = 4) → 3.395 (n = 8) →
  3.297 (n = 16) em A150 p = 0, e US$ 4.094 →
  3.315 → 3.179 → 3.095 em A175. Fatiar ajuda o
  diário também, mas a vantagem da banda segue
  acima de ~US$ 3,0 mil em todo n.
- **Dose forte sem separação robusta, de novo.**
  UT45 contra a âncora: diferença mediana entre
  −US$ 38 e +US$ 83 nas 14 combinações α × p/n
  (87/168 células vencendo, mediana geral +US$ 9).
  O maior valor é A175 p = 0 a n = 16 (+US$ 83,
  10/12 células), mas a p = 0,5 o mesmo n = 16
  fica em +US$ 7/+US$ 8 — o nível entre sementes
  e entre p segue oscilando mais que o efeito.
  n = 16 não separa o UT45 de forma estável.
- **O teto não se move.** BT9D15UT675 ganha
  fração vencendo da âncora em 166/168 células e
  BT9D25 em 0/168, com p90 do desvio máximo
  mediano de 14,9% (D15) e 24,7% (D25) do NAV, em
  todo α/p/n. n é decisão de execução/orçamento,
  não de promessa.

## Leitura

A ressalva da T138 fecha a favor do candidato:
BT9D20UT675 segue, e o orçamento de TWAP ganha o
termo de n completo — s* médio por fatia extra
cai de ~US$ 20/28 (n = 4, p = 0) para ~US$ 6/8
(n = 16), mas a decisão de dobrar de 8 para 16
se faz pelo marginal (~US$ 1,3–1,5 a p = 0,
~US$ 0,7 a p = 0,5), não pela média. Combinado
com as escalas das T134–T138 — s*(α, n)·(1−p)·
(m/0,10)^(2−α)·(γ/0,08) —, cotar a venue (M4)
precisa da curva inteira e do custo s por ordem
extra: é o s cotado contra o marginal de cada
dobra que decide n ∈ {4; 8; 16}, e a terceira
dobra só paga se a ordem extra for quase de
graça. UT45 fora do candidato até evidência fora
do ruído (sinal oscilando entre as sementes
134–139). Teto D15/D20 pela promessa declarada,
como na T126. Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T138 e do
pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/γ/m/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ fino
(0,02/0,12), m ≠ 10% sob γ ≠ 0,08, p fino sob
γ ≠ 0,08 e n = 32 fora da grade e p estilizado
(permanente real pode ser descoberta de preço, não
custo), hedge parcial e movimento de preço durante
o TWAP não modelados (com n = 16 a janela de
execução é ainda mais longa, o que torna essa
ressalva mais pesada — o marginal medido é teto,
não piso), impacto como fração do NAV (supõe
profundidade escalando com o vault; capacidade é
a T43), s* é razão de medianas e não mediana da
razão, e o marginal 8→16 é diferença de economias
medianas, c correlacionado com |r|, rebate maker
(c negativo), teto entre 15% e 25%, alvo só-teto
entre 4,5% e 6,75% e piso entre 0,50 e 0,75 fora
da grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é o marginal ~1/3 do marginal
de 4→8 nos dois α, a vantagem da banda acima de
US$ 3 mil em todo n e o p90 imóvel, não o NAV
mediano célula a célula nem a contagem do UT45,
que oscilou entre as sementes 134–139);
desvio máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada maiores;
parte do ganho do reforço é dose de λ, não
economia de custo, e pode não sobreviver a outra
janela/largura de rampa; funding fora do NAV; se
a chamada diária já acontece por outro motivo, o
F marginal é ~zero e teto apertado/dose forte
vencem por construção; fronteira de liquidação
com delta derivado não medida além do desvio;
captura é razão de medianas contra oráculo sem
teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.

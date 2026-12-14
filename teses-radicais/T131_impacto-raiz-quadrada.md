# Tese 131 — Impacto raiz-quadrada (Almgren)

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t131_impacto_raiz.py`
> (semente fixa 131), cenário 144 cruza os mesmos.

## A pergunta

A T130 ressalvou a forma raiz-quadrada de impacto
em vez de quadrática. No modelo de Almgren o custo
de um trade cresce com |trade|^(3/2):
custo = κ·NAV·(|trade|/NAV)^(3/2), e fatiar em n
corta só por √n (contra n no quadrático da
T128–T130). Para comparar formas sem confundir
nível, κ é calibrado para igualar o custo
quadrático γ·trade²/NAV num trade de referência de
10% do NAV (κ = γ·√0,10): abaixo de 10% a raiz
cobra mais que a quadrática casada (a 5%, √2 vezes
mais), acima cobra menos (a 20%, 1/√2). Grade:
formas QUAD e RAIZ com γ-equivalente ∈ {0,04;
0,08}, n ∈ {1; 4; 8}, c = 10 bps linear, s = 0 na
grade com o equilíbrio s* derivado por célula.
Pares BT9D15, BT9D20 (âncora) e BT9D25 em UT675,
UT45 nos pares BT9D20/BT9D25 e A75 no BT9D20; L1
diário e oráculo BT3 na mesma forma/n (comparação
justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de
48,9–50,0%. Identidades em self-check: casamento
exato a trade = 10% do NAV; razão raiz/quadrática
√2 a 5% e 1/√2 a 20%; no salto único +10% o NAV
cai exatamente κ·NAV·(giro/NAV)^(3/2)/√n e fatiar
a raiz por 4 corta esse custo pela metade.

## Os números

- **O tamanho típico do trade decide quem a forma
  pune.** O trade mediano por chamada da âncora é
  ~US$ 12,0 mil (13,3% do NAV inicial, acima do
  ponto de casamento) e o do L1 diário é ~US$ 4,7
  mil (5,2%, abaixo). Resultado a γ-eq = 0,08,
  n = 1, mediana das 12 células: a raiz barateia a
  âncora (arrasto mediano US$ 2.629 contra US$
  3.113 da quadrática; NAV mediano US$ 83.797
  contra US$ 83.252) e encarece levemente o L1
  (arrasto US$ 5.967 contra US$ 5.880; NAV US$
  79.207 contra US$ 79.231). A vantagem mediana da
  banda sobre o diário alarga de US$ 3.979
  (quadrática) para US$ 4.467 (raiz) a n = 1 — sob
  impacto tipo Almgren casado a 10%, a banda ganha
  mais, não menos, porque concentra o giro em
  trades grandes que a raiz cobra proporcionalmente
  menos.
- **Fatiar paga cerca de metade do que a T129
  orçou.** Âncora, γ-eq = 0,08, n = 4, mediana das
  12 células: economia de NAV mediano US$ 906 e
  s* = US$ 20,13/fatia extra na raiz, contra US$
  1.716 e s* = US$ 38,12 na quadrática (razão
  ~0,53); a n = 8, s* US$ 11,26 contra US$ 18,94.
  A γ-eq = 0,04 o padrão repete em metade da escala
  (s* n = 4: US$ 10,05 raiz contra US$ 18,45
  quadrática). O L1 segue uma ordem abaixo (s* n =
  4: US$ 5,54 raiz contra US$ 7,97 quadrática). É a
  aritmética do √n somada ao impacto-base menor da
  banda: o orçamento de TWAP da T129/T130 é teto
  também pela forma — se a venue segue Almgren, o
  s* aplicável cai para ~metade antes mesmo de
  aplicar o (1−p) da T130.
- **Dose forte segue sem licença.** UT45 contra a
  âncora a γ-eq = 0,08: NAV mediano sempre abaixo
  (diferença mediana −US$ 205/−118/−76 a n = 1/4/8
  na raiz; −US$ 116/−76/−75 na quadrática), com a
  fração vencendo o L1 oscilando por contagem de
  células (raiz: 4/12, 7/12, 10/12; quadrática:
  2/12, 6/12, 7/12) sobre diferenças medianas de
  −0,15 a +0,42 ponto — o mesmo ruído de limiar
  que a T130 mediu entre sementes. Nenhuma forma
  separa o UT45 do UT675 de forma robusta.
- **O teto não se move, de novo.** BT9D15UT675
  ganha fração vencendo da âncora em 12/12 células
  (quadrática) e 11–12/12 (raiz), BT9D25 perde em
  0/12 nas duas formas, e o p90 do desvio máximo é
  imóvel: 14,9% (D15), 19,8% (D20), 24,6–24,7%
  (D25) do NAV. A forma do impacto é decisão de
  execução/orçamento, não de promessa.

## Leitura

A forma do impacto muda o orçamento, não o
candidato: BT9D20UT675 segue, e sob Almgren casado
a 10% a banda até ganha margem sobre o diário. O
que muda é o preço do TWAP: s* ≈ metade do
quadrático (âncora n = 4: ~US$ 20 a γ-eq = 0,08,
~US$ 10 a 0,04), antes do desconto (1−p) da T130
— cotar a venue (M4) precisa da curva inteira
(forma, nível, p, s), não de um γ pontual, porque
cada simplificação (quadrática, p = 0) infla o
orçamento na mesma direção. UT45 continua fora do
candidato até evidência fora do ruído. Teto
D15/D20 pela promessa declarada, como na T126.
Nada disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T130 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/γ-eq/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — o ponto de
casamento de 10% do NAV é escolha da grade e outro
ponto muda o nível relativo das formas (casar a 5%
baratearia a raiz em tudo; casar a 20% encareceria
a banda), expoente entre 3/2 e 2, impacto
permanente p > 0 sob a raiz (compõe com a T130,
não medido junto), hedge parcial e movimento de
preço durante o TWAP não modelados, impacto como
fração do NAV (supõe profundidade escalando com o
vault; capacidade é a T43), s* é razão de medianas
e não mediana da razão, c correlacionado com |r|,
rebate maker (c negativo), γ-eq fora de {0,04;
0,08}, teto entre 15% e 25%, alvo só-teto entre
4,5% e 6,75% e piso entre 0,50 e 0,75 fora da
grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é o s* da raiz ~metade do
quadrático, a vantagem da banda alargando sob
Almgren casado a 10% e o p90 imóvel, não o NAV
mediano célula a célula nem a contagem de células
do UT45); desvio máximo medido só no fechamento
diário pós-decisão, pico intradia e pré-chamada
maiores; parte do ganho do reforço é dose de λ,
não economia de custo, e pode não sobreviver a
outra janela/largura de rampa; funding fora do
NAV; se a chamada diária já acontece por outro
motivo, o F marginal é ~zero e teto apertado/dose
forte vencem por construção; fronteira de
liquidação com delta derivado não medida além do
desvio; captura é razão de medianas contra oráculo
sem teto/piso; piso zero, liquidação C1 não
modelada além do zero do NAV.

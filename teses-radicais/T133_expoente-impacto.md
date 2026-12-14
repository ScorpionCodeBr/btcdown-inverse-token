# Tese 133 — Expoente do impacto entre 3/2 e 2

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t133_expoente_impacto.py`
> (semente fixa 133), cenário 146 cruza os mesmos.

## A pergunta

A T132 ressalvou o expoente entre 3/2 (raiz/Almgren)
e 2 (quadrática) fora da grade: a leitura poderia
depender de um dos dois extremos. Aqui o impacto é
γ·m^(2−α)·NAV·(|trade|/NAV)^α, com α ∈ {1,5; 1,75;
2,0} (A150/A175/A200), casado com a quadrática a
trade de m = 10% do NAV nos três expoentes — A150
reproduz a raiz da T131/T132-R10 e A200 a quadrática
pura —, γ-eq = 0,08, n ∈ {1; 4; 8} fatias (fatiar
corta o custo por n^(α−1)), c = 10 bps, s = 0 com
s* derivado por célula. Expoente menor cobra mais
dos trades abaixo de m e menos dos acima: o L1
diário, de trade típico abaixo de m, é o mais
punido a α = 1,5. Pares BT9D15, BT9D20 (âncora) e
BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e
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
48,9–50,0%. Identidades em self-check: casamento
exato a trade = m nos três α; razão contra a
quadrática (m/x)^(2−α); α menor cobra mais abaixo
de m e menos acima; fatiar por 4 corta o custo por
1/2 (α = 1,5), ~0,354 (α = 1,75) e 1/4 (α = 2).

## Os números

- **A vantagem da banda estreita com α, mas segue
  larga.** Vantagem mediana da âncora sobre o L1
  diário a n = 1 (mediana das 12 células): A150
  US$ 4.574, A175 US$ 4.262, A200 US$ 4.135. O
  expoente intermediário interpola os extremos sem
  surpresa: a leitura da T131/T132 não era artefato
  de nenhum dos dois. O arrasto mediano da âncora
  sobe com α (US$ 2.696 → 2.912 → 3.166), porque o
  trade típico dela fica acima de m, e o do L1 cai
  levemente (US$ 6.009 → 5.946 → 5.916), porque o
  dele fica abaixo — mas a distância entre os dois
  arrastos continua de ~US$ 2,8–3,3 mil.
- **O orçamento de TWAP sobe com α.** Âncora,
  n = 4, mediana das 12 células: s* = US$ 19,62
  (A150), US$ 30,04 (A175), US$ 39,82 (A200) —
  fatiar corta por n^(α−1), então expoente maior
  paga mais por fatia extra, antes do desconto
  (1−p) da T130. O L1 segue uma ordem abaixo
  (s* n = 4: US$ 5,42 a 8,09 conforme α).
- **Dose forte segue sem licença, agora com sinal
  contrário nos três α.** UT45 contra a âncora a
  n = 1: diferença mediana de NAV de −US$ 123
  (A150), −US$ 170 (A175) e −US$ 178 (A200), com
  fração vencendo o L1 maior em só 3–5 das 12
  células. Nenhum expoente separa o UT45 do UT675
  a favor da dose forte.
- **O teto não se move, de novo.** BT9D15UT675
  ganha fração vencendo da âncora em 12/12 células
  nos três expoentes, BT9D25 perde em 0/12, e o
  p90 do desvio máximo é imóvel: 14,9% (D15) e
  24,7% (D25) do NAV. O expoente é decisão de
  execução/orçamento, não de promessa.

## Leitura

A ressalva da T132 fecha a favor do candidato:
BT9D20UT675 segue, e nenhum expoente entre 3/2 e 2
resgata o diário nem a dose forte — α só interpola
o tamanho da vantagem (US$ 4,6 mil a α = 1,5 →
US$ 4,1 mil a α = 2) e o preço do TWAP (s* da
âncora n = 4 de ~US$ 20 a ~US$ 40), antes do (1−p)
da T130. Cotar a venue (M4) continua precisando da
curva inteira (forma/expoente, nível, p, s); esta
grade só mostra que a interpolação é monótona e
sem inversão. UT45 fora do candidato até evidência
fora do ruído. Teto D15/D20 pela promessa declarada,
como na T126. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T132 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/α/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — γ-eq fixo em
0,08 e m fixo em 10% (a T132 cobriu m a α = 3/2;
m ≠ 10% com α ≠ 3/2 fora da grade), impacto
permanente p > 0 sob α < 2 (compõe com a T130, não
medido junto), hedge parcial e movimento de preço
durante o TWAP não modelados, impacto como fração
do NAV (supõe profundidade escalando com o vault;
capacidade é a T43), s* é razão de medianas e não
mediana da razão, c correlacionado com |r|, rebate
maker (c negativo), teto entre 15% e 25%, alvo
só-teto entre 4,5% e 6,75% e piso entre 0,50 e 0,75
fora da grade; vencedor de grade tem viés de
seleção e medianas de 2.000 caminhos têm erro de
amostragem — diferenças abaixo de ~0,5% não são
ranking (o sinal robusto aqui é a interpolação
monótona sem inversão, o s* subindo com α e o p90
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

# Tese 130 — Impacto permanente vs. temporário

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t130_impacto_permanente.py`
> (semente fixa 130), cenário 143 cruza os mesmos.

## A pergunta

A T129 ressalvou impacto permanente vs. temporário
não distinguidos: fatiar só corta por n a parte
temporária do impacto quadrático. Se uma fração p
de γ for permanente (o preço anda e não volta; custo
não recuperável mesmo fatiando), o γ efetivo de um
trade fatiado em n fatias é γ·(p + (1−p)/n): p = 0
reproduz a T129, p = 1 torna n irrelevante e n = 1
reproduz a T128 para qualquer p. Esta tese mede
p ∈ {0; 0,25; 0,50; 0,75; 1} sob γ = 0,08 (o caso
forte em que a T129 resgatava a dose), n ∈ {1; 4; 8},
c = 10 bps linear, s = 0 na grade com o equilíbrio
s* derivado por célula. Pares BT9D15, BT9D20 (âncora)
e BT9D25 em UT675, UT45 nos pares BT9D20/BT9D25 e A75
no BT9D20; L1 diário e oráculo BT3 fatiam no mesmo
n/p (comparação justa).

## O desenho medido

Gas LIN (F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, formas GEOM, MIN25 e
FIXO (média 30 dias, φ = −0,4/+0,4), 2.000 caminhos
AR(1) de 90 dias por forma (σ = 3,5%/dia, histórico
prévio de 90 dias, fase inicial aleatorizada 0–60
dias, NAV inicial US$ 90.000). Trocas medianas 3 nas
três formas; fração mediana de dias φ<0 de
50,0–51,1%. Identidades em self-check: p = 1 ⇒ NAV
não depende de n (exato); p = 0, n = 4 reproduz a
T129; p = 0,5, n = 4 tem γ efetivo 0,05 e, no salto
único +10%, a economia de fatiar a p = 0,5 é
exatamente metade da economia a p = 0.

## Os números

- **A economia de fatiar escala com (1−p), e o s*
  junto.** Âncora BT9D20UT675, n = 4, mediana das
  12 células: economia de NAV mediano US$ 1.709
  (p = 0, s* = US$ 38,26/fatia extra) → US$ 1.289
  (p = 0,25, s* = US$ 28,65) → US$ 873 (p = 0,50,
  s* = US$ 19,41) → US$ 441 (p = 0,75, s* =
  US$ 9,79) → US$ 0 (p = 1). UT45 idem (s* n = 4:
  US$ 38,37 → 30,10 → 20,47 → 9,82 → 0). O L1
  diário segue uma ordem abaixo (s* n = 4:
  US$ 7,83 → 5,97 → 3,98 → 1,91 → 0). Ou seja: o
  orçamento por ordem extra da T129 é teto, não
  estimativa — com metade do impacto permanente,
  ele cai pela metade; com três quartos, para um
  quarto. Cotar s sem cotar p (M4) superestima o
  TWAP na razão 1/(1−p).
- **O resgate da dose forte é frágil mesmo a p = 0.**
  Com semente nova, p = 0 e γ = 0,08, o UT45 ganha
  fração vencendo o L1 contra o UT675 em só 4/12
  células a n = 4 e 6/12 a n = 8 (a T129, semente
  129, mediu 9/12 e 10/12), com diferença mediana
  de fração de −0,05 e +0,02 ponto e de NAV mediano
  de −US$ 18 e +US$ 17: empate dentro do ruído, não
  resgate. A p ≥ 0,25 o UT45 fica em 2/12 células
  em todo n (γ efetivo ≥ 0,0275) e o A75 volta a
  competir (4/12 a p = 0,25/n = 4 e p = 0,5/n = 8).
  A contagem de células vencidas é métrica de limiar
  sobre diferenças de ~0,2 ponto — instável entre
  sementes; o sinal robusto da T129 é a economia de
  NAV do fatiamento (US$ 1,7–2,0 mil/90 dias na
  âncora a p = 0), não a superioridade do UT45.
- **O teto não se move, de novo.** BT9D15UT675 ganha
  fração da âncora em 12/12 células em todo p/n,
  BT9D25 perde em 0/12, e o p90 do desvio máximo é
  imóvel: 14,9% (D15), 19,8–19,9% (D20), 24,6–24,7%
  (D25) do NAV. p é decisão de execução/dose, não
  de promessa.

## Leitura

A condição da T129 ("UT45 com TWAP n ≥ 4 se a ordem
extra custar menos que s*") ganha duas correções:
(1) o s* aplicável é s*·(1−p) — a venue precisa
cotar a decomposição permanente/temporária junto
com s e γ (M4), e sob p ≥ 0,5 o orçamento por fatia
extra a n = 4 cai para ~US$ 19–20, sob p = 0,75
para ~US$ 10; (2) mesmo a p = 0, o UT45 fatiado não
se separa do UT675 de forma robusta entre sementes
— o fatiamento paga como economia de custo para
qualquer dose (âncora inclusive), não como licença
para a dose forte. Candidato condicional revisado:
BT9D20UT675 com TWAP n = 4 se s < s*·(1−p); UT45 só
com evidência adicional (mais caminhos/sementes ou
série real M9) de que a dose forte vence fora do
ruído. Teto D15/D20 pela promessa declarada, como
na T126. Nada disto decide a Fase 2; prepara a
decisão junto da T26, T36, T90–T129 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/γ/p/n,
bandas/tetos/alvos são grade, não estimativa nem
cotação de keeper/gas/venue (M4) — p é fração
estilizada do custo quadrático tratada como não
recuperável (impacto permanente real pode ser
descoberta de preço, em parte não-perda contra a
marcação, e pode depender de sinal/tamanho/tempo
entre fatias; decaimento parcial entre fatias fica
entre p e 1/n), hedge parcial e movimento de preço
durante o TWAP não modelados, forma raiz-quadrada
de impacto (Almgren) em vez de quadrática, impacto
como fração do NAV (supõe profundidade escalando
com o vault; capacidade é a T43), s* é razão de
medianas e não mediana da razão, c correlacionado
com |r|, rebate maker (c negativo), γ ≠ 0,08 com
p > 0, teto entre 15% e 25%, alvo só-teto entre
4,5% e 6,75% e piso entre 0,50 e 0,75 fora da
grade; vencedor de grade tem viés de seleção e
medianas de 2.000 caminhos têm erro de amostragem
— a divergência T129×T130 na contagem de células
(9–10/12 × 4–6/12 a p = 0) é a medida desse ruído,
e diferenças abaixo de ~0,5% não são ranking (o
sinal robusto aqui é o escalonamento (1−p) da
economia/s* e o p90 imóvel, não o NAV mediano
célula a célula); desvio máximo medido só no
fechamento diário pós-decisão, pico intradia e
pré-chamada maiores; parte do ganho do reforço é
dose de λ, não economia de custo, e pode não
sobreviver a outra janela/largura de rampa; funding
fora do NAV; se a chamada diária já acontece por
outro motivo, o F marginal é ~zero e teto
apertado/dose forte vencem por construção; fronteira
de liquidação com delta derivado não medida além do
desvio; captura é razão de medianas contra oráculo
sem teto/piso; piso zero, liquidação C1 não modelada
além do zero do NAV.

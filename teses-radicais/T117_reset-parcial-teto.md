# Tese 117 — Reset parcial reforçado no teto

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t117_reset_parcial_teto.py`
> (semente fixa 117), cenário 130 cruza os mesmos.

## A pergunta

A T116 mediu o reset total (λ = 1) só no gatilho
de teto: entrega o teto no p90, custa giro. A
ressalva deixou "reset parcial reforçado
(λ = 0,75 no teto em vez de 1)" fora da grade. Se
o máximo carregado costuma ser o dia anterior ao
gatilho ou um salto de um dia — que nenhum
fechamento desfaz —, talvez um piso de λ bem
menor que 1 já entregue o p90, com menos giro.
Pisos {0,50; 0,75; 0,90} no teto (trade =
max(λ da rampa, piso) × desvio; banda sozinha
segue parcial W10L10) contra o par parcial e o
reset total dos mesmos pares: quanto do benefício
da T116 cada piso captura, e a que giro?

## O desenho medido

Pares BT9D15, BT9D20 e BT12D20, cada um em cinco
variantes: parcial (sem piso), Q50/Q75/Q90
(piso no teto) e R (reset total). Referências L1
diário, BT9 sem teto e oráculo BT3. Gas LIN
(F ∝ |r|) e QUAD (F ∝ r²) da T109,
F̄ ∈ {10; 50} US$/chamada, c = 10 bps sobre
|trade|, formas GEOM, MIN25 e FIXO (média 30
dias, φ = −0,4/+0,4), 2.000 caminhos AR(1) de
90 dias por forma (σ = 3,5%/dia, histórico prévio
de 90 dias, fase inicial aleatorizada 0–60 dias,
NAV inicial US$ 90.000). Disparos de teto
medianos em 90 dias: D15 8–11, D20 4–6 conforme a
variante (parcial o maior) — o reforço é evento raro, não rotina.
Trocas medianas 3 nas três formas; fração mediana
de dias φ<0 de 50,0% nas três.

Correção de medição nesta rodada: as linhas de
disparos do CSV da T116 usavam o sufixo R, que
colidia com o nome da regra de reset (90 chaves
duplicadas; o cenário 129 lia o NAV certo só
porque a linha do reset vinha depois). Sufixo
trocado para H nos scripts da T116 e da T117,
com assert de chaves únicas, e os dois CSVs
regenerados — nenhum número da T116 muda, só a
chave das linhas de disparos.

## Os números

- **O piso 0,50 já entrega o p90.** Desvio máximo
  carregado p90: D15 parcial 24,2–25,6% do NAV →
  Q50 15,0–15,2%, Q75/Q90/R 14,9%; D20 parcial
  26,2–28,1% → Q50 19,9%, Q75/Q90/R 19,8%
  (LIN/QUAD × 3 formas × F̄ ∈ {10; 50} × 3
  pares). O resíduo pós-trade (1−piso) do desvio
  quase não aparece no p90 porque o máximo
  carregado é dominado pelo dia anterior ao
  gatilho e por saltos de um dia. Quem promete
  p90 ≤ teto não precisa de λ = 1 — precisa de
  piso ≥ 0,50 nesta grade.
- **Giro é onde o piso economiza.** Contra o
  reset total, o giro mediano em 90 dias cai
  US$ 16,5 mil a US$ 29,5 mil no Q50, US$ 9,5 mil
  a US$ 21,1 mil no Q75 e US$ 3,7 mil a
  US$ 10,6 mil no Q90, conforme o par (D15 o
  maior). Contra o parcial, o Q50 adiciona só
  US$ 3,5 mil a US$ 9,1 mil de giro — menos de
  um quarto do giro extra do reset total
  (US$ 20,3 mil a US$ 38,2 mil). Chamadas: o Q50
  já corta quase tudo que o reset corta (BT9D20
  17 → 15 em todas as variantes; BT9D15 20 → 18
  no Q50, 17 no Q75, 16–17 no Q90/R; BT12D20
  13 → 12 no Q50, 11 no Q90/R).
- **Confiabilidade sobe com o piso, sem degrau.**
  A fração vencendo o L1 sobe contra o parcial
  nas 36 células de cada piso (3 pares × 12
  células): Q50 +0,20 a +3,40 pontos, Q75 +1,15
  a +4,80, Q90 +0,95 a +5,75, R +0,10 a +5,35.
  Contra o reset total, o Q50 fica abaixo
  (BT9D20 −2,70 a −1,45 pontos), o Q75 empata
  dentro do ruído (−1,10 a +1,75 no conjunto) e
  o Q90 também (−0,70 a +1,30). O desvio médio
  carregado é o que o piso maior continua
  comprando: BT9D20 parcial 6,15–6,25% → Q50
  5,67–5,77%, Q75 5,35–5,42%, Q90 5,21–5,28%,
  R 5,14–5,23%.
- **NAV mediano ambíguo em todas as variantes.**
  Contra o parcial: Q50 −US$ 298,31 a +US$ 358,71,
  Q75 −US$ 232,25 a +US$ 433,97, Q90 −US$ 385,88
  a +US$ 411,72, R −US$ 581,57 a +US$ 543,17 —
  sem sinal consistente, dentro ou perto do
  ruído de 2.000 caminhos. Nenhum piso domina o
  outro em NAV mediano (Q75 contra R: positivo
  em 18 de 36 células).

## Leitura

O terceiro eixo da T116 não é binário
(reset?): é dose — (banda, teto, piso de λ no
teto). Piso 0,50 entrega a promessa de p90 com
o menor giro extra; piso 0,75 é o compromisso
que empata com o reset total em confiabilidade
gastando US$ 9,5–21,1 mil a menos de giro;
reset total só se a promessa for desvio
pós-decisão zerado ou desvio médio mínimo.
Candidato a preparar: BT9D20Q50 (promessa p90,
giro mínimo) ou BT9D20Q75 (compromisso). Nada
disto decide a Fase 2; prepara a decisão junto
da T26, T36, T90–T116 e do pacote §10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F̄/c,
bandas/tetos/pisos são grade, não estimativa nem
cotação de keeper/gas (M4) — piso < 0,50, piso
adaptativo ao tamanho do desvio, teto < 15%,
BT6/BT15/BT18 com piso, reforço também na banda
e c ≠ 10 bps fora da grade; vencedor de grade
tem viés de seleção e medianas de 2.000 caminhos
têm erro de amostragem — diferenças abaixo de
~0,5% não são ranking (o sinal robusto aqui é o
p90 entregue já no Q50 e a fração vencendo o L1,
36/36 por piso, não o NAV mediano); desvio
máximo medido só no fechamento diário
pós-decisão, pico intradia e pré-chamada maiores
— com keeper intradia de verdade o resíduo
(1−piso) pesaria mais e o piso ótimo pode subir;
parte do ganho da banda larga é dose de λ, não
economia de custo, e pode não sobreviver a outra
janela/largura de rampa; funding fora do NAV; se
a chamada diária já acontece por outro motivo, o
F marginal é ~zero e o piso só custa giro;
fronteira de liquidação com delta derivado não
medida além do desvio; captura é razão de
medianas contra oráculo sem teto/piso; piso
zero, liquidação C1 não modelada além do zero do
NAV.

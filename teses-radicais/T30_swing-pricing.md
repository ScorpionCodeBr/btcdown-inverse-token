# Tese 30 — Swing pricing / taxa anti-diluição: quem paga o custo do fluxo?

**Data:** 2026-12-11 (rodada horária das 19:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t30_swing.py` → `simulation/results_t30_swing.csv`
(self-checks passam) · Cenário 43 da simulação principal cruza os
números.

## A premissa questionada

A taxa fixa de mint/resgate de 0,05%–0,1% (invariante do desenho)
precifica o fluxo como se ele custasse o mesmo em qualquer tamanho.
Não custa: resgatar uma fração `q` do vault exige fechar `q` do
short e trocar o produto para BTC, e o impacto de mercado cresce
com `q`. Com taxa fixa, o custo além da taxa é **socializado para
quem fica** — o NAV por token de quem não resgatou cai por causa da
saída dos outros, e sair cedo vira vantagem exatamente no estresse,
quando o impacto é maior. Fundos abertos resolvem isso há décadas
com **swing pricing / anti-dilution levy**: o preço do fluxo é
ajustado pelo custo estimado da operação, e quem fica não paga pela
saída (ou entrada) dos outros. A premissa questionada é a de que
"resgate sempre a NAV menos 0,1%" é justo em qualquer escala.

## Mecânica modelada

Aritmética de evento, NAV0 = US$ 90.000, supply 900, DOWN =
US$ 100, preço do BTC parado para isolar o efeito do fluxo (funding
e settle fora do modelo). Resgate de fração `q`: claim bruto
`q·NAV`, custo de desmontar `C = claim·(s + k·q)`, com `s = 0,10%`
(spread/taxa, igual ao teto da taxa fixa) e `k` = coeficiente de
impacto **ilustrativo** (`k = 1%` calmo, `k = 5%` estresse:
desmontar 100% do vault custaria `s + k` do claim). Nenhum `k` é
cotação — a profundidade real da venue é o M4, e um vault de
US$ 90 mil não move mercado nenhum; a tese só morde em escala.

- **FLAT** (desenho atual): resgatante recebe `claim·(1 − 0,10%)`,
  a taxa fica no vault e o vault paga `C` dos ativos. Quem fica
  absorve `claim·k·q` — a taxa cobre só o `s`.
- **SWING**: resgatante recebe `claim − C`, sem taxa extra. Quem
  fica fica inteiro por construção — se a estimativa de `C` estiver
  certa.
- **TETO**: ajuste swing limitado a 1% do claim (tetos são comuns
  para não assustar o resgatante); o excedente volta para quem fica.
- **LOTE (netting)**: mint e resgate na mesma época se compensam e
  só o fluxo líquido negocia. O lote semanal do pacote §10 já
  permite isso, mas nenhum cenário tinha medido o valor da
  compensação.
- **Mint simétrico**: dinheiro novo `M = m·NAV` entra ao preço do
  NAV; montar o short custa `C = M·(s + k·m/(1+m))`. FLAT dilui quem
  já estava; SWING cobra do entrante (menos tokens pelo mesmo
  dinheiro).
- **Corrida sequencial**: 9 holders de 10% do supply original
  resgatam um após o outro no estresse.
- **Sangria semanal**: resgate de 5% das cotas restantes por semana,
  52 semanas, preço parado.

## Números verificados (US$; "quem fica" = NAV/token após o evento)

| evento | flat fica | swing fica | teto fica | flat sai | swing sai |
|---|---:|---:|---:|---:|---:|
| Resgate 10%, calmo k=1% | 99,99 | 100,00 | 100,00 | 8.991,00 | 8.982,00 |
| Resgate 25%, calmo | 99,92 | 100,00 | 100,00 | 22.477,50 | 22.421,25 |
| Resgate 50%, calmo | 99,50 | 100,00 | 100,00 | 44.955,00 | 44.730,00 |
| Resgate 90%, calmo | 91,90 | 100,00 | 100,00 | 80.919,00 | 80.190,00 |
| Resgate 10%, estresse k=5% | 99,94 | 100,00 | 100,00 | 8.991,00 | 8.946,00 |
| Resgate 25%, estresse | 99,58 | 100,00 | 99,88 | 22.477,50 | 22.196,25 |
| Resgate 50%, estresse | 97,50 | 100,00 | 98,40 | 44.955,00 | 43.830,00 |
| Resgate 90%, estresse | **59,50** | 100,00 | 67,60 | 80.919,00 | 77.274,00 |
| Mint +50% NAV, estresse | 99,44 | 100,00 | — | 450,00 tok | 442,05 tok |
| Mint +100% NAV, estresse | 98,75 | 100,00 | — | 900,00 tok | 876,60 tok |
| Mint +200% NAV, estresse | 97,78 | 100,00 | — | 1.800,00 tok | 1.738,20 tok |
| Corrida 9×10%, estresse | 95,56 | 100,00 | 97,88 | 99,90→97,92/tok | 99,40→97,40/tok |
| Sangria 5%/sem ×52, estresse | 99,32 | 100,00 | — | 83.500,22 pago | 83.457,02 pago |
| Resgate 50% + mint 50%, estresse | — | — | — | custo bruto 1.965,00 | custo líquido 0,00 |

Leituras:

- **Fluxo pequeno não precisa de swing.** Resgate de 10% no
  estresse custa a quem fica 6 centavos por token (99,94) sob FLAT;
  a sangria de 5%/semana por um ano inteiro erode só até 99,32. A
  taxa fixa é justa enquanto `q` é pequeno — o problema é quadrático
  em `q`, não linear.
- **Fluxo grande sob FLAT é transferência, não taxa.** Resgate de
  90% no estresse deixa quem fica com US$ 59,50/token (−40,5% sem o
  BTC se mover): o resgatante saiu a 99,90/token e o custo de
  desmontar quase tudo caiu sobre os 10% que sobraram. Mesmo no
  calmo (k=1%), 90% deixa quem fica a 91,90. É o mecanismo clássico
  de corrida: sabendo disso, ninguém quer ser o último.
- **Swing protege quem fica, mas não elimina a vantagem de sair
  cedo.** Na corrida 9×10% no estresse, SWING mantém quem sobra a
  100,00 (FLAT: 95,56), mas o primeiro ainda recebe 99,40/token e o
  último 97,40 — porque a fatia de cada um cresce em relação ao
  vault que encolhe, e o custo real por token cresce junto. Swing
  para de cobrar a corrida de quem não correu; não remove o prêmio
  de correr. Remover o prêmio exigiria lote com preço único por
  época (todos os resgates da época ao mesmo preço ajustado) — o
  netting do lote semanal aponta nessa direção.
- **Teto de 1% é proteção pela metade.** No resgate de 90% no
  estresse, o TETO deixa quem fica a 67,60 (vs 59,50 FLAT e 100,00
  SWING): o teto limita o susto do resgatante devolvendo a maior
  parte do custo a quem fica justamente no evento em que ele é
  maior. Teto é decisão comercial, não proteção.
- **Netting é o ganho grátis.** Resgate de 50% e mint de 50% na
  mesma época no estresse custam US$ 1.965,00 brutos (2,18% do NAV)
  se negociados separados e US$ 0 se compensados no lote. Antes de
  discutir swing, o lote semanal do pacote §10 deveria compensar
  fluxos por desenho — isso não muda promessa nenhuma.
- **Mint grande dilui igual, ao contrário.** Entrada de +200% do NAV
  no estresse derruba quem já estava para 97,78 sob FLAT: os holders
  antigos subsidiam a montagem do short do entrante. Swing simétrico
  (entrante recebe 1.738,20 tokens em vez de 1.800,00) mantém 100,00.

## Trade-off

A favor: quem fica não paga pelo fluxo dos outros (justiça
mecânica, regra pré-comprometida); remove a transferência oculta
que premia a corrida; compõe com o lote semanal (netting primeiro,
swing sobre o líquido). Contra: quebra o invariante "taxa de
0,05%–0,1%" para fluxos grandes (o resgate de 90% no estresse paga
4,6% de ajuste — precisa ser promessa explícita, não surpresa);
exige estimar `C` antes de executar, e erro de estimativa recria
diluição ou sobrecobra (governança do parâmetro `k` vira superfície
nova); em escala pequena é complexidade sem benefício (o vault de
US$ 90 mil não tem impacto mensurável); preço de resgate variável
complica a substância jurídica e a comunicação do produto.

## Recomendação (sem decidir)

Adotar já, sem mudar promessa, a metade grátis: **netting de fluxos
no lote** do pacote §10 (compensar mint contra resgate antes de
negociar). Deixar o swing como **gatilho de escala pré-comprometido**:
abaixo de um limiar de fluxo líquido por época (ex.: 10% do NAV, onde
a erosão medida é de centavos), taxa fixa como hoje; acima, ajuste
anti-diluição sobre o líquido, sem teto ou com teto alto o bastante
para não devolver o custo a quem fica no evento extremo. O limiar e
o `k` só têm número depois do M4 medir profundidade/impacto reais —
antes disso, swing é desenho pronto para quando a escala chegar, não
regra ativa. Decidir junto com o pacote §10 e a Tese 4 (execução do
fluxo líquido é o mesmo adapter).

## O que o responsável pelo projeto precisa decidir (Tese 30)

1. Netting de mint/resgate no lote semanal entra no pacote §10 como
   desenho (sem mudar promessa), ou fluxo é sempre bruto?
2. A promessa admite ajuste anti-diluição acima de um limiar de
   fluxo (quebrando o teto de 0,1% só no evento grande), ou taxa
   fixa é inegociável e a diluição de quem fica é custo aceito?
3. Se admitir: sem teto, teto alto, ou preço único por época para
   todos os fluxos do lote (remove também o prêmio de sair cedo)?
4. Limiar/`k` só após o M4 medir impacto real, ou arquivar até o
   vault ter escala em que `q` grande seja plausível?

## Ressalvas

`k` é grade ilustrativa sem fonte (impacto real depende de tamanho
absoluto vs profundidade da venue — M4; em US$ 90 mil nada aqui
morde); preço do BTC parado isola o fluxo mas apaga a correlação
estresse/preço (resgate em massa tende a vir no rally que já machuca
o NAV, e o custo de desmontar no meio dele não foi modelado);
estimativa de `C` assumida perfeita (erro e governança do parâmetro
fora do modelo); mint/resgate contínuo vs lote muda a frequência dos
eventos e não foi combinado com a T23; substância jurídica de preço
de resgate variável em token transferível não modelada; caminhos à
mão, sem história real de fluxos (M9 não cobre fluxo).

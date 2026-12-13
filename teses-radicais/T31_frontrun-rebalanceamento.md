# Tese 31 — Front-running do rebalanceamento: o trade previsível precisa sair na hora marcada?

**Data:** 2026-12-11 (rodada horária das 20:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t31_frontrun.py` → `simulation/results_t31_frontrun.csv`
(self-checks passam) · Cenário 44 da simulação principal cruza os
números.

## A premissa questionada

O pacote §10 reancora em lote semanal, em horário conhecido, com
tamanho e direção calculáveis por qualquer um: NAV e preço são
públicos on-chain, e o ajuste de delta é determinístico — se o BTC
andou `r` na época, o short precisa mudar `2·|r|` do NAV da âncora
(nocional atual `NAV·(1+r)`, alvo `NAV·(1−r)`). Quem sabe disso pode
negociar na frente do vault e vender de volta para ele. O custo
aparece como slippage, não como taxa — e nenhum cenário do repo
quantificava front-running/MEV (lacuna registrada em
`DECISOES_TESES_1_4_7.md`). A premissa questionada é a de que
executar na hora marcada, à vista de todos, é neutro.

## Mecânica modelada

Diária, 364 dias = 52 épocas semanais, NAV0 = US$ 90.000, colateral
USDC, short 1x o NAV, funding +5,6%/ano sobre o nocional (baseline
M2), preço intradia interpolado geometricamente para execuções
fracionárias. Só o delta negocia (ajuste, não liquidação cheia —
ponto da T20). Custo de um trade de nocional `N`, com
`q = N/NAV da âncora` (época de ±10% ⇒ `q = 20%`; emboscada de +60%
⇒ `q = 120%`, o trade é maior que o NAV restante):
`N·(s + (i+f)·q)`, com `s = 0,015%` maker (tier 0, fato do repo),
`i = 1%` de impacto próprio e `f = 1%` de extração de front-running,
ambos **ilustrativos** — grade, não cotação; a profundidade real é o
M4, e num vault de US$ 90 mil nenhum dos dois morde. É tese de
escala, como a T30.

- **SEM_FR** (régua): imediato, só `s`. Teto do que qualquer defesa
  pode recuperar.
- **FIXO** (desenho atual): imediato e previsível, `s + (i+f)·q`.
- **PRIVADO**: imediato via fluxo privado/commit-reveal, `s + i·q` —
  a extração some, o impacto fica. Exige suporte da venue e troca
  previsibilidade pública por confiança no canal.
- **ALEAT**: horário sorteado numa janela de 1 dia (modelado no
  meio, +0,5 dia, com o short velho até lá), extração cai a 25% de
  `f` (grade ilustrativa), impacto cheio.
- **TWAP7**: 7 fatias iguais nas primeiras 24h; cada fatia paga
  `s + (i+f)·(q/7)` (impacto decai entre fatias em horas — hipótese
  forte), short no alvo em 1 dia. Janela maior que isso deixa de ser
  defesa de execução e vira mudança de produto (época efetiva mais
  longa, T17/T23).
- **LEILÃO** (RFQ): imediato, spread fixo ilustrativo de 0,10% do
  nocional, sem termo em `q` — o market maker internaliza impacto e
  front-running e cobra o spread em qualquer tamanho.

## Números verificados (NAV final, US$; 52 semanas)

| caminho | sem_fr | fixo | privado | aleat | twap7 | leilão |
|---|---:|---:|---:|---:|---:|---:|
| Plano | 95.180,14 | 95.180,03 | 95.180,08 | 95.179,67 | 95.179,72 | 95.175,71 |
| Volátil +10%/−9,09% sem | 59.044,05 | 56.846,91 | 57.935,46 | 61.684,55 | 62.818,53 | 58.549,16 |
| Lateral pequeno ±2% sem | 93.234,91 | 93.086,15 | 93.160,50 | 93.407,92 | 93.479,85 | 93.075,26 |
| Crash −10%/sem ×13 | 327.881,63 | 325.045,33 | 326.456,78 | 321.290,61 | 322.606,30 | 327.265,88 |
| Queda lenta −2%/sem | 266.039,84 | 265.602,07 | 265.820,70 | 264.958,18 | 265.166,36 | 265.586,42 |
| Rally +2%/sem | 33.333,35 | 33.279,79 | 33.306,58 | 33.207,89 | 33.233,94 | 33.274,91 |
| Rally rápido +10%/sem ×7 | 45.567,01 | 45.258,57 | 45.413,27 | 44.916,71 | 45.068,40 | 45.499,69 |
| Emboscada +60% sem 1 | 38.140,40 | 35.406,59 | 36.775,08 | 36.442,18 | 37.759,08 | 38.041,87 |

Custo total do FIXO (extração entre parênteses) e turnover:
volátil US$ 2.704,83 (US$ 1.301,53), turnover US$ 678.434,44
(7,5× o NAV0 no ano); lateral pequeno US$ 172,24 (US$ 72,40),
turnover US$ 182.876,61; crash US$ 1.845,33 (US$ 888,47);
emboscada US$ 2.607,06 (US$ 1.295,11) num único trade de
US$ 112.256,35 — 7,2% do NAV restante, porque `q = 120%`.

Leituras:

- **A previsibilidade custa onde o delta é grande, não onde o
  relógio é exato.** No plano, todas as variantes ficam a menos de
  US$ 5 uma da outra (delta só nasce do funding). No volátil, o FIXO
  perde US$ 2.197,14 para a régua (extração de US$ 1.301,53/ano =
  1,45% do NAV0, nas grades ilustrativas); na emboscada, um único
  rebalanceamento previsível custa US$ 2.607,06. O tamanho do delta
  (`2·|r|`) é o multiplicador — semana calma não tem o que roubar.
- **Defesa com atraso não é defesa de execução: é aposta de
  regime.** ALEAT e TWAP7 "vencem" o volátil (US$ 61.684,55 e
  US$ 62.818,53, acima até da régua sem front-running) porque
  atrasar a reancora em semana de reversão mantém o short do lado
  certo por meio dia — ganho de exposição, não de slippage. Nos
  caminhos de tendência os mesmos atrasos perdem do FIXO apesar de
  pagarem menos por trade: crash TWAP7 US$ 322.606,30 vs FIXO
  US$ 325.045,33; rally rápido ALEAT US$ 44.916,71 vs US$ 45.258,57;
  queda lenta e rally lento idem. Atraso é long-reversão/short-
  tendência com outro nome, e o tamanho do efeito (milhares) esmaga
  a extração que ele evita (centenas) nestas grades.
- **Defesa imediata compra o que promete, a preço de confiança ou
  de spread.** PRIVADO fica entre FIXO e régua em todo caminho
  (volátil US$ 57.935,46; emboscada US$ 36.775,08) sem tocar a
  exposição — se a venue suportar fluxo privado e o canal for
  confiável. LEILÃO é o melhor imediato quando `q` é grande
  (emboscada US$ 38.041,87, a US$ 98,53 da régua; crash
  US$ 327.265,88) e o pior quando `q` é pequeno (lateral
  US$ 93.075,26, abaixo do FIXO; plano, o mais baixo da tabela):
  spread fixo é seguro contra tamanho, cobrado também sem tamanho.
- **Turnover é a variável de escala.** 7,5× o NAV0/ano no volátil
  contra 2,0× no lateral pequeno: qualquer custo proporcional ao
  trade — taxa, impacto, extração — é multiplicado pelo regime,
  não pelo calendário. Medir `i` e `f` reais (M4) sem medir o
  turnover por regime (M9) não fecha a conta.

## Trade-off

A favor de tratar: a extração é transferência pura para quem lê o
relógio do vault, cresce com `q²` (custo `N·f·q`) e morde mais
justamente no evento extremo (emboscada), quando o NAV já caiu.
Contra cada defesa: PRIVADO depende de suporte da venue e cria um
canal opaco num produto cuja promessa é verificabilidade; LEILÃO
reintroduz contraparte principal e spread em todo trade, inclusive
nos pequenos; ALEAT exige sorteio verificável (VRF/commit) e, na
janela de 1 dia, muda a exposição; TWAP7 assume decaimento de
impacto em horas que ninguém mediu. Em escala de US$ 90 mil, nada
disso morde — complexidade sem benefício hoje, desenho pronto para
quando a escala chegar (mesma lógica da T30).

## Recomendação (sem decidir)

Não adotar atraso (ALEAT/TWAP) como defesa de execução: ele troca
extração mensurável por aposta de regime não declarada. Se a escala
chegar, defesa imediata com gatilho de tamanho: abaixo de um limiar
de `q`, FIXO como hoje; acima, LEILÃO/RFQ ou PRIVADO — o que a venue
da Tese 4 suportar — porque é no `q` grande que o termo `f·q`
domina. Aleatoriedade, se houver, só numa janela curta o bastante
para a deriva de exposição ser ruído (minutos/horas, não dia), e
isso precisa ser medido, não assumido. Limiar e grades só com número
depois do M4 medir impacto/extração reais e do M9 medir turnover por
regime. Decidir junto com o pacote §10 e a Tese 4.

## O que o responsável pelo projeto precisa decidir (Tese 31)

1. Defesa com atraso está fora (é aposta de regime), ou janela curta
   de sorteio entra no desenho mesmo mudando a exposição um pouco?
2. Acima de limiar de `q`: leilão/RFQ (contraparte principal),
   fluxo privado (canal opaco), ou previsibilidade pública é
   inegociável e a extração é custo aceito?
3. O limiar de `q` e as grades `i`/`f` só após M4+M9, ou arquivar
   até o vault ter escala em que `q` grande seja plausível?
4. A verificabilidade pública do horário/tamanho é parte da
   promessa do produto (argumento contra PRIVADO/ALEAT)?

## Ressalvas

`i`, `f`, o fator de 25% do ALEAT e o spread de 0,10% do LEILÃO são
grades sem fonte (nenhum é cotação; M4 decide); caminhos à mão sem
história real (M9 — turnover por regime não medido); funding
constante (M8: funding e front-running pioram juntos no estresse,
não modelado); decaimento de impacto entre fatias do TWAP assumido;
sorteio verificável e suporte a fluxo privado na venue não
desenhados; fronteira de liquidação otimista (`E ≤ 0`), sem margem
de manutenção; mint/resgate no meio da janela de execução não
desenhado; o adversário é passivo (extrai `f·q`) — não ataca o
oráculo nem força o disparo; ordem maker previsível também sofre
seleção adversa além do front-running clássico, fora do modelo.

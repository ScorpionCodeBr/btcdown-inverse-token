# Tese 42 — Corrida sob impairment não reconhecido: resgatar a NAV publicado é justo?

**Fonte:** `simulation/sim_t42_corrida.py` +
`simulation/results_t42_corrida.csv` (self-checks passam; cenário 55
da simulação principal cruza os números). **Não é decisão tomada.**

## A premissa questionada

O resgate a NAV publicado (fórmula `2·P0 − P`, menos a taxa) é
justo por construção — se o NAV for verdade. Se os ativos
sofreram um haircut `h` que o NAV ainda não reconheceu (venue
insolvente ou pausada, margem presa, PnL que não volta —
`docs/RISKS.md` lista insolvência/pause da venue; o whitepaper
tem pause do owner, mas nenhuma regra de alocação da perda entre
quem sai e quem fica), quem resgata primeiro sai a 100 e a perda
inteira concentra em quem fica: `fica/token = 100·(1−h−q)/(1−q)`,
que **zera em `q = 1−h`**. É a corrida bancária clássica dentro
do vault — e é racional mesmo para quem acredita que `h` é
pequeno, se os outros correrem. Difere da T30 (custo de
desmontar o fluxo, swing pricing): aqui o problema não é custo
de execução, é NAV defasado. Difere da T40 (desconto secundário
entre lotes): aqui o lote/resgate primário é que transfere.

## Variantes modeladas

NAV publicado US$ 90.000, 900 DOWN a US$ 100; ativos reais
`(1−h)·90.000` (mais recuperação da parcela impaired onde
dito); `q` = fração do supply que pede resgate; BTC parado,
salvo nas linhas de pausa. **FIFO** (resgate contínuo a NAV
publicado, ordem de chegada), **PRORATA** (lote com haircut
reconhecido antes de pagar: todos recebem `100·(1−h)`),
**GATE25** (no máximo 25% do supply sai a NAV publicado; depois
reconhece e marca — se o reconhecimento nunca vem, o gate só
atrasa o FIFO) e **PAUSA** (resgate suspenso 1 semana até
reconhecer, depois pro-rata, mas o short continua ligado).
Linha simétrica de mint. Sem taxa de resgate (0,10% não muda
nenhuma leitura), sem custo de desmontar (T30).

## Números (valor por token, US$)

- **A transferência é grande mesmo com `h` pequeno**: `h = 10%`,
  `q = 25%`: quem sai recebe 100, quem fica cai a **86,67**
  (pro-rata: 90 para todos). `h = 20%`, `q = 50%`: sai a 100,
  fica **60** (pro-rata 80). `h = 50%`, `q = 25%`: fica
  **33,33** (pro-rata 50).
- **O limiar é `q = 1−h`**: com `h = 20%` e `q = 80%`, quem
  fica zera — embora os ativos reais valham 80/token. Com
  `q = 90%`, até quem sai tarde perde (média de quem sai
  88,89; os últimos 10 pontos saem a zero). A corrida não
  precisa de insolvência total: precisa de `h > 0` não
  reconhecido e de uma fila.
- **Gate limita, não resolve**: GATE25 com `h = 20%` deixa
  quem fica em **73,33** para qualquer `q ≥ 25%` — entre o
  FIFO (60 a `q = 50%`, 0 a `q = 80%`) e o pro-rata (80).
  Mas se `q = 25%` o gate não morde (fica 73,33, igual ao
  FIFO) e, sem reconhecimento ao fim da semana, ele só
  escalona a mesma corrida em 4 semanas.
- **Recuperação parcial não desfaz a transferência**:
  `h = 20%` com recuperação de 50% da parcela impaired e
  `q = 50%`: pro-rata 90 para todos; no FIFO quem correu
  levou 100 e quem ficou, **80** — a recuperação inteira
  ficou com quem não correu só no papel: ela primeiro paga
  o buraco que a corrida abriu.
- **Pausa iguala e cobra exposição**: pausa de 1 semana com
  BTC +10% entrega **72** a todos (pro-rata 80 × 0,90) —
  ainda acima dos 60 de quem fica no FIFO, mas abaixo dos
  100 de quem correu; com BTC −10%, **88**. Quem queria sair
  fica preso ao −1x por mais uma semana (o custo da T40
  aplicado a todos, sem desconto para negociar).
- **O mint é o espelho**: mint novo de 50% do NAV a preço
  publicado com `h = 20%` não reconhecido: o novo paga 100
  por token que vale **86,67** ao fim do mint, e o incumbente
  sobe de 80 para os mesmos 86,67 — subsídio de US$ 6.000 do
  entrante. Mint marcado (a 80) daria 562,5 tokens ao novo,
  contra 450 a preço publicado. Pausar só o resgate e deixar
  o mint aberto é convidar o subsídio.

## Trade-off

A favor de pré-comprometer a regra: o pacote §10 já tem lote
semanal — o lote **é** o mecanismo pro-rata, desde que o
haircut seja reconhecido **antes** de precificar o lote; sem
essa cláusula, o lote só concentra a corrida num dia da semana.
A regra custa pouco em tempo normal (nada muda com `h = 0`:
controle 100 em todas as variantes) e remove o incentivo a
correr, que é o que transforma um haircut de 20% numa perda de
100% para quem fica. Contra: reconhecer `h` exige alguém ou
algo que declare o impairment (owner único no MVP = poder de
pausar e marcar; oráculo não vê margem presa na venue);
pausa/gate prendem quem tem necessidade real de sair e podem
disparar o desconto secundário da T40; e um gatilho mal
calibrado pausa o vault por ruído. Gate sem reconhecimento é
teatro: só o par (pausa curta + marcação + lote pro-rata)
fecha a transferência.

## Recomendação registrada (sem decidir)

Escrever a regra de impairment no pacote §10 antes da Fase 2:
gatilho declarado (venue pausada/insolvente, margem não
confirmada, divergência de NAV), pausa **simétrica** de mint e
resgate, marcação do haircut e reabertura só via lote pro-rata
— nunca FIFO a NAV defasado, e gate apenas como teto dentro
dessa regra, não como substituto dela. Decidir junto com o
pacote §10, a Tese 4 (pausa por divergência) e a T30/T40.

## O que o responsável pelo projeto precisa decidir (Tese 42)

1. A regra de impairment entra no pacote §10 (pausa simétrica
   + marcação + lote pro-rata), ou o resgate a NAV publicado
   continua sem cláusula de perda?
2. Quem/o que declara o impairment e marca `h` (owner, keeper,
   prova de margem na venue), e com que prazo máximo de pausa?
3. Gate de resgate (25%/semana) como teto adicional, mesmo
   sabendo que sem reconhecimento ele só atrasa a corrida?
4. Durante a pausa, o short continua ligado (exposição de
   todos, 72/88 nos cenários) ou fecha (congela o NAV e
   mata o −1x da semana)?

## Ressalvas

`h` e `q` são grades à mão, sem frequência de impairment de
venue (M4/M9 — custo condicional, não médio); recuperação
modelada como fração fixa, sem prazo nem custo jurídico;
pausa de 1 semana com movimento de ±10% ilustrativo, sem
funding/settle da semana; taxa de resgate e custo de
desmontar fora (T30 — somariam ao FIFO, não o salvam);
holders homogêneos e informados ao mesmo tempo (na prática a
corrida premia quem sabe primeiro, o que piora o FIFO);
seguro/fundo de seguro não aplicado ao haircut (se cobrir,
`h` efetivo cai — interação com a T25 não modelada).

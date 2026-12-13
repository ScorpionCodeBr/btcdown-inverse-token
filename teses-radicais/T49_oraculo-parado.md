# Tese 49 — Oráculo parado (preço velho): a pausa por divergência pega os dois feeds congelados juntos?

**Fonte:** `simulation/sim_t49_oraculo_parado.py` +
`simulation/results_t49_oraculo_parado.csv` (self-checks passam;
cenário 62 da simulação principal cruza os números). **Não é
decisão tomada.**

## A premissa questionada

O desenho pausa se Chainlink e Pyth divergirem mais de 1%
(invariante). Mas divergência mede um feed contra o outro, não
contra o mercado: se os dois congelam juntos — fonte subjacente
comum, mesma falha de rede ou de sequencer, mesmo heartbeat
perdido — a divergência é zero, a pausa nunca dispara e o BTC
real já andou. Mint/resgate precificados pelo preço velho
viram opção gratuita contra quem fica: quem observa o mercado
real escolhe o lado depois de ver o movimento (cunhar barato
após queda real, resgatar caro após alta real) e nunca exerce
o lado perdedor. Difere da T34 (erro de âncora no instante do
lote semanal), da T47 (mark da venue vs index) e da T42
(impairment não reconhecido): aqui o ativo está íntegro, o
preço de fluxo é que está velho. A pergunta de desenho: frescura
(idade máxima do print) é parâmetro declarado, ou só a
divergência entre feeds?

Mecânica (episódio único, pacote USDC + short 1x): NAV
publicado US$ 90.000,00, 900 DOWN a US$ 100,00 pelo preço
velho; BTC real moveu `r` desde o último print; equity
verdadeira `E = 90.000·(1−r)`. Fluxo `f` = fração do NAV
(mint deposita `f·90.000`) ou do supply (resgate queima `f`),
precificado a US$ 100,00 velho. Lucro do ator (= perda de quem
fica): mint `−90.000·f·r/(1+f)` (positivo se `r<0`); resgate
`90.000·f·r` (positivo se `r>0`), limitado à equity existente.
Assimetria central: o mint é limitado pelo denominador `(1+f)`
— o próprio depósito dilui o ganho —, o resgate não tem
denominador e drena tudo se `f ≥ 1−r`.

## Variantes e números (extração por episódio, fluxo f = 10%)

| BTC real desde o print | equity verdadeira | sem pausa | pausa total | pausa só mint | pausa só resgate | gatilho 1% observável | ambos congelados | taxa 0,1% | sem pausa f=50% | preço de quem fica |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0% (controle) | US$ 90.000,00 | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 0,00 | US$ 100,00 |
| −1% | US$ 90.900,00 | US$ 81,82 | US$ 0,00 | US$ 0,00 | US$ 81,82 | US$ 81,82 | US$ 81,82 | US$ 72,82 | US$ 300,00 | US$ 100,91 |
| +1% | US$ 89.100,00 | US$ 90,00 | US$ 0,00 | US$ 90,00 | US$ 0,00 | US$ 90,00 | US$ 90,00 | US$ 81,00 | US$ 450,00 | US$ 98,89 |
| −5% | US$ 94.500,00 | US$ 409,09 | US$ 0,00 | US$ 0,00 | US$ 409,09 | US$ 0,00 | US$ 409,09 | US$ 400,09 | US$ 1.500,00 | US$ 104,55 |
| +5% | US$ 85.500,00 | US$ 450,00 | US$ 0,00 | US$ 450,00 | US$ 0,00 | US$ 0,00 | US$ 450,00 | US$ 441,00 | US$ 2.250,00 | US$ 94,44 |
| −20% | US$ 108.000,00 | US$ 1.636,36 | US$ 0,00 | US$ 0,00 | US$ 1.636,36 | US$ 0,00 | US$ 1.636,36 | US$ 1.627,36 | US$ 6.000,00 | US$ 118,18 |
| +20% | US$ 72.000,00 | US$ 1.800,00 | US$ 0,00 | US$ 1.800,00 | US$ 0,00 | US$ 0,00 | US$ 1.800,00 | US$ 1.791,00 | US$ 9.000,00 | US$ 77,78 |
| −50% | US$ 135.000,00 | US$ 4.090,91 | US$ 0,00 | US$ 0,00 | US$ 4.090,91 | US$ 0,00 | US$ 4.090,91 | US$ 4.081,91 | US$ 15.000,00 | US$ 145,45 |
| +50% | US$ 45.000,00 | US$ 4.500,00 | US$ 0,00 | US$ 4.500,00 | US$ 0,00 | US$ 0,00 | US$ 4.500,00 | US$ 4.491,00 | US$ 22.500,00 | US$ 44,44 |
| +90% | US$ 9.000,00 | US$ 8.100,00 | US$ 0,00 | US$ 8.100,00 | US$ 0,00 | US$ 0,00 | US$ 8.100,00 | US$ 8.091,00 | US$ 4.500,00 | US$ 0,00 |

- **O gatilho atual é cego ao congelamento comum.** Com um feed
  vivo, a pausa por divergência de 1% limita a extração a
  US$ 90,00 (resgate) / US$ 81,82 (mint) por episódio a
  `f = 10%` — o invariante funciona no caso para o qual foi
  desenhado. Com os dois congelados juntos, a coluna é
  idêntica à de sem pausa em todo `r`: US$ 1.800,00 no
  episódio de +20%, US$ 4.500,00 no de +50%. Divergência zero
  não é preço certo; pode ser preço parado nos dois.
- **Pausar só o mint deixa o vazamento maior aberto.** O
  instinto anti-diluição pausa o mint, mas o resgate velho
  vaza mais no mesmo `|r|` (US$ 1.800,00 vs US$ 1.636,36 a
  20%; US$ 4.500,00 vs US$ 4.090,91 a 50%) e é o único lado
  que drena: a +90% real, resgatar 10% do supply pelo preço
  velho leva os US$ 9.000,00 inteiros da equity verdadeira e
  quem fica fica com US$ 0,00 por DOWN; a +50% com `f = 50%`,
  a extração é US$ 22.500,00 — metade da equity verdadeira
  sai pela porta do preço velho. Pausa assimétrica precisa
  escolher o lado certo, e o lado certo é o resgate.
- **É opção gratuita, não arbitragem simétrica.** O ator só
  exerce o lado lucrativo, então nem movimento simétrico zera
  a extração esperada: a média dos episódios de ±5% é
  US$ 429,55 por episódio a `f = 10%` (0,48% do NAV), paga
  por quem fica — preço de quem fica US$ 104,55 em vez de
  US$ 105,00 na queda e US$ 94,44 em vez de US$ 95,00 na alta.
  A taxa de fluxo de 0,1% (teto do desenho) cobre US$ 9,00
  disso: no episódio de +5%, US$ 450,00 viram US$ 441,00.
  Taxa não substitui frescura.
- **A defesa barata é idade, não divergência.** Um teto de
  idade do print (heartbeat máximo declarado; print mais
  velho que isso pausa mint e resgate, ou precifica pelo
  próximo print — fila) fecha o congelamento comum sem
  depender de um feed delatar o outro. O custo é pausa falsa:
  feed lento em mercado parado pausa fluxo sem necessidade
  (liquidez, T40), e o teto certo depende do heartbeat real
  dos feeds escolhidos — número que o repo não tem (M4).

## Trade-off

A favor de tratar: é o único vazamento do desenho que não
exige venue, keeper nem hedge falhando — só o relógio do feed
— e a correção é declarativa (idade máxima + pausa ou fila),
sem mudar exposição. Contra: pausar resgate por print velho
prende quem precisa sair justamente no estresse em que feeds
atrasam (T40/T42), fila até o próximo print muda a promessa de
preço do lote, e a frequência/duração real de congelamento
comum dos feeds candidatos não foi medida — isto é grade de
estresse por episódio, não previsão de falha de oráculo. Se o
lote semanal já precifica só no instante do lote com print
fresco conferido, a janela de exposição é a do lote, não
contínua — verificar onde mint/resgate leem preço no desenho
atual antes de pagar pela defesa.

## Recomendação registrada (sem decidir)

Declarar frescura como parâmetro ao lado da divergência:
idade máxima aceitável do print para precificar mint/resgate,
e o que acontece vencida (pausa total, pausa só de resgate —
o lado que drena — ou fila para o próximo print). Medir no
M4: heartbeat e idade típica/pior dos feeds candidatos, fontes
subjacentas compartilhadas entre eles, e onde exatamente o
fluxo lê preço (lote vs contínuo). Decidir junto com o pacote
§10, a Tese 4 (pausa/reconciliação), a T34 (âncora), a T40 e
a T42.

## O que o responsável pelo projeto precisa decidir (Tese 49)

1. Idade máxima do print para precificar mint/resgate entra
   como parâmetro declarado, ao lado da divergência de 1%?
   Qual teto (depende do heartbeat medido no M4)?
2. Print vencido pausa o quê: mint e resgate, só resgate (o
   lado que drena — US$ 8.100,00 e quem fica com zero no
   episódio de +90%), ou fila até o próximo print?
3. Pausa falsa em mercado parado é aceitável, ou o teto de
   idade só vale combinado com movimento/divergência?
4. Medir heartbeat/idade e fonte comum dos feeds no M4 antes
   de fixar o teto, ou grade basta para o desenho?

## Ressalvas honestas

`r` e `f` são grades de estresse sem fonte (nenhuma série de
idade de feed, heartbeat ou congelamento comum no repo —
M4/M9; extração por episódio, frequência não modelada, nada
anualizado). Episódio único com funding/settle fora (janela
curta); ator sem custo de capital, gás ou limite de fluxo
(teto de mint da T43 cortaria o lado mint, não o resgate);
rehedge do depósito e reação do lote seguinte fora do modelo.
Preço velho idêntico nos dois feeds é o caso extremo — feeds
com fontes independentes de verdade reduzem o congelamento
comum a falha de rede/sequencer, cuja probabilidade também
não foi medida. Caminhos à mão sem história real (M9).

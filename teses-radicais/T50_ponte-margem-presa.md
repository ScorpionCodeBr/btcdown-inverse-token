# Tese 50 — Ponte e margem presa: onde mora o colateral entre a chain do vault e a venue?

**Fonte:** `simulation/sim_t50_ponte_margem.py` +
`simulation/results_t50_ponte_margem.csv` (self-checks passam;
cenário 63 da simulação principal cruza os números). **Não é
decisão tomada.**

## A premissa questionada

O pacote §10 trata a margem como se estivesse sempre na venue
e sempre voltasse. Se a venue é outra chain (M7, já registrado
em `DECISOES_TESES_1_4_7.md`: ponte da chain do vault para a L1
da venue, custódia da conta de margem lá, e a volta para pagar
resgate em BTC — custo/latência da ponte fora do −1,55%/ano),
o colateral tem três estados que nenhum número do pacote
precifica: **em trânsito** (mint depositado ainda não virou
margem — tranche sem hedge), **preso** (ponte/sequenciador
parado com resgate pendente) e **perdido** (ponte/venue leva a
margem). A defesa candidata é um buffer local `b`: fração do
NAV que nunca atravessa, fica na chain do vault. Difere da T27
(dividir o short entre venues), da T42 (impairment não
reconhecido), da T44 (ADL) e da T48 (short ausente): aqui o
short existe e está certo — o que pode não voltar é a margem.

Mecânica (pacote semanal, funding +5,6%/ano, settle 0,03% —
convenção T20–T49; `b = 0` reproduz o pacote): short nocional
= NAV da semana, margem na venue `(1−b)·NAV`, buffer local
`b·NAV`. Enquanto o short vive, o payoff semanal é idêntico
para todo `b` — o buffer **não custa arrasto, custa
fronteira**: a margem zera em `r = 1−b` (`b = 0`: +100%;
`b = 0,2`: +80%; `b = 0,5`: +50%; manutenção ignorada,
fronteira otimista como no resto do repo). Na liquidação, a
pergunta que decide tudo: a margem é isolada **sem recurso**
ao buffer (perda truncada na margem, sobra `b·NAV` como piso)
ou há **recurso** (deficit cobrado do buffer, sobra
`max(NAV·(1−r), 0)` = o pacote)? As variantes buffer assumem
sem recurso; a coluna pacote é também a régua com recurso.
Após liquidar, o resíduo volta a ser pacote na semana seguinte
(rehedge), salvo a variante sem rehedge (caixa parado).

## Variantes e números (52 semanas, US$)

| caminho | pacote b=0 (= com recurso) | buffer 10% | buffer 20% | buffer 50% | buffer 20% sem rehedge |
|---|---:|---:|---:|---:|---:|
| plano | 93.708,98 | 93.708,98 | 93.708,98 | 93.708,98 | 93.708,98 |
| volátil +10%/−9,09% | 58.200,46 | 58.200,46 | 58.200,46 | 58.200,46 | 58.200,46 |
| crash −10% ×13 | 323.097,62 | 323.097,62 | 323.097,62 | 323.097,62 | 323.097,62 |
| emboscada +10%/+90% | 8.516,51 | 8.428,27 | 16.856,54 | 42.141,34 | 16.214,52 |
| salto +85% | 14.142,06 | 14.142,06 | 18.727,25 | 46.818,11 | 18.000,00 |
| salto +100% | 0,00 | 9.363,62 | 18.727,25 | 46.818,11 | 18.000,00 |
| alta +50% ×2 | 23.477,69 | 23.477,69 | 23.477,69 | 23.390,88 | 23.477,69 |
| reversão +60%/−50% | 56.295,94 | 56.295,94 | 56.295,94 | 70.201,98 | 56.295,94 |

Episódios de ponte (`b = 0,2`, aritmética no mesmo script):
ponte parada com resgate de 50% do supply (US$ 45.000,00) —
pago agora US$ 18.000,00 do buffer, US$ 27.000,00 na fila
(`b = 0` paga US$ 0,00 agora; vender a fila a desconto grade
de 10% custaria US$ 2.700,00, T40). Perda total da margem na
ponte/venue: resta o buffer — US$ 18.000,00 a `b = 0,2`,
US$ 45.000,00 a `b = 0,5`, zero a `b = 0`. Mint em trânsito:
fluxo de 10% do NAV (US$ 9.000,00) depositado e ainda sem
hedge enquanto o BTC cai 20% deixa gap de −US$ 1.800,00 contra
o prometido (a tranche nova não participou da queda que o
DOWN promete pagar; na alta o gap inverte — quem fica
subsidia ou é subsidiado conforme o sinal).

- **Buffer não é arrasto, é troca de fronteira por piso.**
  Plano, volátil e crash dão o mesmo número ao centavo para
  todo `b` — diferente da reserva da T25 e do júnior da T46,
  que cobram prêmio/arrasto. O preço aparece só na fronteira
  do hedge: `b = 0,5` liquida já numa semana de +50% (alta
  +50% ×2: US$ 23.390,88, quase o pacote, porque o resíduo
  rehedgeia) e o produto deixa de ser −1x contínuo — vira
  −1x até `1−b`, piso `b` depois. Se isso é defeito ou
  característica é decisão de promessa, não de matemática.
- **O piso só existe se não houver recurso — e alguém paga o
  truncamento.** Sem recurso, o salto de +100% deixa
  US$ 18.727,25 a `b = 0,2` e US$ 46.818,11 a `b = 0,5` onde o
  pacote zera, e a emboscada termina quase no dobro do pacote
  (US$ 16.856,54 vs US$ 8.516,51): a perda além da margem
  ficou com a venue (fundo de seguro dela, ADL dos outros —
  T44 — ou socialização). Venue nenhuma doa isso de graça:
  margem de manutenção liquida antes de `1−b`, taxa de
  liquidação morde o resíduo, termos podem prever recurso a
  outros ativos da mesma conta/entidade, e alavancagem
  margem→nocional de `1/(1−b)` pode esbarrar em limite/tier da
  venue. Com recurso, todas as colunas buffer colapsam no
  pacote e sobra só o benefício de liquidez do episódio de
  ponte parada. **A tese inteira é uma pergunta de M4**: qual é
  o regime de recurso e liquidação da conta de margem
  candidata?
- **Buffer pequeno pode ser o pior dos dois mundos.** Na
  emboscada, `b = 0,1` termina abaixo do pacote (US$ 8.428,27
  vs US$ 8.516,51): liquida exatamente no +90% (fronteira
  dele) e o piso de 10% não compensa o hedge morto na semana
  em que o pacote sobrevivia por um fio. Buffer é parâmetro
  com mínimo útil, não "um pouquinho por segurança".
- **O episódio que não depende de recurso é a ponte parada.**
  Mesmo com recurso total, buffer local é a única fonte de
  resgate enquanto a margem não volta: `b = 0,2` paga 40% de
  um resgate de metade do supply na hora; `b = 0` paga zero e
  a fila inteira vira desconto secundário (T40) ou corrida
  (T42). E o trânsito normal já cobra: cada mint grande
  atravessa sem hedge, gap de US$ 1.800,00 no episódio grade
  — precificar mint só quando a margem pousa, ou aceitar o
  gap como custo de fluxo (T30/T37), é desenho, não detalhe.

## Trade-off

A favor de tratar: o M7 já obriga desenhar ponte + custódia +
fallback antes da Fase 2 se a venue for outra chain; esta tese
dá o parâmetro (`b`) e os três episódios para esse desenho, e
o buffer não custa nada nos caminhos normais. Contra: se o
regime for com recurso (provável até prova em contrário), o
piso some e `b` alto só antecipa a morte do hedge; buffer
local parado pode render menos que margem (T22) e vira alvo
na chain do vault; e venue na mesma chain do vault (GMX em
Arbitrum) apaga a ponte inteira — `b` é prêmio de uma escolha
de venue, não parâmetro universal. Frequência de ponte parada
não medida: isto é grade de episódio, não previsão.

## Recomendação registrada (sem decidir)

Não fixar `b` antes de responder, no M4/M7: (i) regime de
recurso e liquidação da conta de margem (isolada sem recurso
ao buffer é real e documentado, ou não?), margem de manutenção
e taxa de liquidação que puxam a fronteira para baixo de
`1−b`; (ii) latência normal e histórico de parada da ponte
candidata, e se mint só precifica com margem pousada; (iii)
regra da fila de resgate com ponte parada (pro-rata do buffer,
ordem de chegada, desconto declarado). Se sem recurso for
real, `b` vira dial de promessa (fronteira vs piso) a decidir
com a Tese 7; se houver recurso, `b` pequeno só como liquidez
de fila — ou zero, com a fila declarada. Decidir junto com o
pacote §10, a Tese 4 (venue), a T27, a T40 e a T42.

## O que o responsável pelo projeto precisa decidir (Tese 50)

1. Buffer local `b` entra como parâmetro do desenho de ponte
   (M7)? Em que faixa — liquidez de fila (~10–20%) ou piso
   declarado (50%, fronteira +50%)?
2. Piso sem recurso é promessa que você quer vender (produto
   vira "−1x até 1−b, piso b"), ou só defesa interna sem
   manchete?
3. Mint precifica só com a margem pousada na venue (gap de
   trânsito zero, entrada mais lenta), ou precifica no
   depósito e o gap é custo de fluxo declarado?
4. Medir recurso/manutenção/latência da ponte no M4/M7 antes
   de fixar `b`, ou grade basta para o desenho?

## Ressalvas honestas

`b`, demanda de resgate (50%), perda total da margem e o
−20% em trânsito são grades de estresse sem fonte (nenhuma
série de latência/falha de ponte no repo — M4/M7; frequência
não modelada, nada anualizado). Fronteira `1−b` ignora margem
de manutenção e taxa de liquidação (otimista; fronteira real
menor e resíduo menor). Sem recurso é hipótese a verificar
nos termos da venue — com recurso, o piso não existe.
Funding/settle da semana da liquidação perdidos por hipótese.
Rendimento do buffer (T22), custo normal da ponte por fluxo e
reação de quem fica na fila fora do modelo. Caminhos à mão
sem história real (M9).

# Tese 90 — Frequência do reset: o relógio decide o produto

Data: 2026-12-13. Números de
`simulation/sim_t90_frequencia_reset.py` (self-checks OK),
cenário 103 cruza os mesmos números. Nada aplicado ao
contrato. Sem deploy, sem dinheiro real.

## A pergunta

Todas as teses anteriores aceitaram o reset diário do desenho
base: a T17 alongou o alvo para mensal, a T26 trocou o
calendário por banda de preço, o pacote §10 usa lote semanal.
Ninguém isolou a frequência do reset sobre o mesmo caminho de
preço. Como o reset só enxerga os preços nos instantes em que
acontece, mudar a frequência muda o produto sem mudar o
mercado — em três direções opostas ao mesmo tempo.

## Os números

- **Variância intradiária: o reset frequente cobra o que o
  diário ignora.** Ida e volta de +10% dentro do dia, todo dia
  por 30 dias (BTC termina onde começou): o reset diário não
  vê nada, NAV US$ 90.000,00; o reset de 12h termina em
  US$ 51.900,87 (−42,33%). Na versão calma (+2% e retorno), o
  diário segue parado e o de 12h termina em US$ 87.906,26
  (−2,33% no mês de um mercado que não foi a lugar nenhum).
  Frequência transforma variância invisível em decay.
- **Tendência suave: o reset frequente compõe a favor nos
  dois sentidos.** Queda de −2%/dia por 30 dias: 12h
  US$ 163.994,00 contra US$ 163.022,54 do diário e
  US$ 153.568,39 do semanal (94,20% do diário). Alta de
  +2%/dia: 12h US$ 49.392,07 contra US$ 49.093,59 do diário
  e US$ 45.362,04 do semanal (92,40%). O semanal é o pior nos
  dois sentidos — o lote do pacote §10 paga esse desconto de
  composição além do que já se sabia. No limite contínuo o
  NAV tende a US$ 164.990,99 / US$ 49.686,38, ou seja
  S/(1+r)^30: o inverso puro do preço. Frequência aproxima o
  1/P que o desenho declara impossível de lastrear com BTC
  finito — a aproximação é real, o preço dela são os itens
  acima e abaixo.
- **Fronteira: frequência atravessa a alta suave, não o
  salto.** Alta suave de +60% num dia: o reset horário
  termina em US$ 55.724,37, onde o diário tem NAV bruto de
  US$ 36.000,00 e NAV liquidado zero (fronteira C1 de +50%
  por período). Alta suave de +100% num dia: horário
  US$ 44.081,79, diário zero. Mas um gap único de +50% dentro
  de um intervalo liquida qualquer frequência (NAV bruto
  US$ 45.000,00, liquidado zero) e um gap de +100% zera todas
  (US$ 0,00). A fronteira por período vira fronteira por
  intervalo: o que importa é o maior salto entre resets, não
  o movimento do dia.
- **Custo: cresce com a raiz da frequência.** O ajuste de
  delta após um movimento r negocia 4|r| do NAV, e o
  movimento típico por intervalo cai com 1/√n — logo o custo
  por dia cresce com √n. Na grade maker (1,5 bps/lado,
  σ = 3%/dia): horário 0,0070% do NAV/dia (2,54%/ano
  composto), diário 0,0014%/dia (0,52%/ano), semanal
  0,0005%/dia (0,20%/ano); razão horário/diário 4,90x
  (= √24). Na grade taker o horário custa 0,0211%/dia.
  E são 8.760 resets/ano contra 365: operação, keeper e
  superfície de falha (T35) escalam junto.

## Leitura

Não há frequência dominante: o reset frequente compra
composição de tendência, aproximação do 1/P e travessia da
alta suave, e paga com decay da variância intradiária, custo
√n e 24x mais operações; o reset raro faz o inverso e ainda
perde composição nos dois sentidos. O diário do desenho base
não é um ótimo demonstrado — é um ponto não examinado numa
curva de troca. Para o projeto: (1) qualquer comparação de
frequência (incluindo o lote semanal do §10) deve declarar os
três efeitos juntos — variância intradiária, composição e
fronteira por intervalo — e não só custo operacional; (2) a
fronteira de liquidação deve ser enunciada por intervalo
entre resets, com o gap como caso que nenhuma frequência
resolve; (3) nada disto decide a Fase 2; prepara a decisão
junto da T17, T26, T35, T61 e do pacote §10.

## Ressalvas

Caminhos à mão sem série real (M9): ida e volta intradiária
perfeita e tendência perfeitamente suave são extremos que
isolam cada efeito — o mercado real mistura os dois, e a
frequência ótima depende da razão variância intradiária /
tendência, que só a série real mede. Amostras de 12h e 1h sem
varredura de frequências intermediárias; o semanal de 30 dias
tem último intervalo parcial de 2 dias (marcação no dia 30
após reset no dia 28). Custo de execução em grade (maker
1,5 bps/lado, taker 4,5 bps/lado, σ = 3%/dia, nenhuma venue
cotada nesta rodada, M4), sem spread, impacto, funding nem
custos internos do vault; E|r| gaussiano. Liquidação modelada
na fronteira C1 de +50% por intervalo, sem margem de
manutenção nem liquidação parcial. NAV bruto salvo a linha de
custo; piso zero do NAV do desenho base.

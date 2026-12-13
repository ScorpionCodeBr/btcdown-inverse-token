# Tese 72 — DOWN como venda de variância: o prêmio implícito

Data: 2026-12-13. Números de `simulation/sim_t72_variancia.py`
(self-checks OK), cenário 85 cruza os mesmos números. Nada
aplicado ao contrato. Sem deploy, sem dinheiro real.

## A pergunta

O decay do reset diário já aparece nos cenários 3/18/23, mas
nenhum documento o precifica como o que ele é: **quem segura
DOWN está vendido em variância realizada do BTC**. O funding
recebido pelo short 2x é o prêmio dessa venda; a volatilidade
realizada é o sinistro. Com retorno log diário do BTC de média
mu e variância sigma², Taylor de `log(1 − r) = log(2 − e^x)` dá:

    E[log fator DOWN] ≈ −mu − sigma²   por dia

Com BTC sem deriva log (mu = 0), o detentor perde a variância
inteira por dia — não metade. Conferência exata: o ciclo de
2 dias que volta ao preço inicial (+a, depois −a/(1+a))
multiplica o DOWN por (1−a)(1+a/(1+a)): arrasto de 3,92 bps/dia
a a=2% (cenário 18), 23,87 bps/dia a 5% (cenário 23) e
91,75 bps/dia a 10% (cenário 3), contra sigma² = 4/25/100 bps —
a aproximação é boa e levemente conservadora.

## Os números

- **O arrasto anual é de dois dígitos em qualquer grade
  plausível.** Com mu=0 por 365 dias sobre US$ 90.000:
  sigma=1,5%/dia → US$ 82.904,11 (−7,88%); 2% → US$ 77.774,19
  (−13,58%); 3% → US$ 64.800,26 (−28,00%); 4% → US$ 50.189,69
  (−44,23%). O mesmo número é a queda anual do BTC necessária
  só para empatar: a sigma=3%/dia, o BTC precisa cair 28% ao
  ano para o detentor ficar no zero a zero bruto.
- **O funding de equilíbrio é sigma²/2.** O short interno é 2x
  o NAV, então funding f sobre o nocional rende 2f sobre o
  NAV; empatar pede f* = sigma²/2: 2,00 bps/dia a sigma=2%,
  4,50 a 3%, 8,00 a 4%, 12,50 a 5%. Invertendo: o baseline de
  +3 bps/dia (sensibilidade de 2025) é prêmio para uma
  volatilidade implícita de 2,45%/dia (46,80% anualizada);
  a ordem de +1,5 bps/dia citada para 2026 implica só
  1,73%/dia (33,09% anualizada); +10 bps/dia implicaria
  4,47%/dia.
- **Realizado acima do implícito é sinistro, abaixo é prêmio
  que sobra.** A f=+3 bps/dia e mu=0 por 365 dias: sigma=2%
  fecha US$ 96.815,75 (+7,57% bruto, antes de qualquer custo
  do vault); sigma=3% fecha US$ 80.665,39 (−10,37%);
  sigma=4%, US$ 62.477,70 (−30,58%). A f=+1,5 bps/dia, mesmo
  sigma=2% já perde: US$ 86.774,23 (−3,58%). Em linguagem de
  variance swap, o excesso de variância realizado sobre o
  implícito a sigma=4% é 0,0010/dia, −36,50% em log ao ano.
- **O que publicar ao lado do NAV:** a sigma de equilíbrio do
  funding corrente, sqrt(2f), diária e anualizada. É um número
  só, calculável on-chain a partir do funding realizado, e
  transforma "decay" (que soa defeito) em preço: "você está
  vendido em variância; o prêmio de hoje empata se o BTC
  realizar até X%/dia".

## Leitura

A T29 (funding gate) tratava funding como interruptor; a T15
comparava puts. A leitura de variância junta os dois: o DOWN
é um variance swap empacotado com delta −1x, e o funding é o
strike de variância. Isso muda a divulgação honesta: não basta
mostrar o decay histórico (cenários 3/18/23) nem o funding
corrente isolado — o par (funding, sigma de equilíbrio) é a
unidade mínima de informação para o detentor saber se está
sendo pago pelo risco que vende. Também dá régua para a T29:
o gate deveria comparar funding com a variância realizada
recente, não com um limiar fixo de bps. E expõe o risco de
cauda da venda de variância: sigma salta justamente nos
crashes em que o DOWN "deveria" pagar — o prêmio some quando
o sinistro chega, embora o delta −1x do dia do crash continue
pagando integralmente dentro do dia.

## Ressalvas

Taylor de segunda ordem: dias grandes (|r| perto da fronteira
+100%) quebram a aproximação e o piso em zero domina — a
fórmula é para o regime difusivo, não para a cauda. mu=0 é
hipótese de grade, não previsão; deriva real do BTC entra com
sinal trocado e pode dominar sigma². Funding constante nas
grades; funding real é correlacionado com o movimento (M8) e
tende a cair/virar no estresse. Custos internos do vault
(liquidação, taxas, impacto), desconto T40/T62 e impostos
fora — o +7,57% a sigma=2%/f=3bps é bruto e some sob a pilha
de custos dos cenários 19/24. Sigma/funding são grades sem
série real (M9): nada aqui é medição de mercado.

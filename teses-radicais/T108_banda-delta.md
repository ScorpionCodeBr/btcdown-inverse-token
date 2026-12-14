# Tese 108 — Banda sobre o desvio de delta, não sobre o trade

> Tese radical (2026-12-14), na largura descongelada.
> Nada aplicado ao contrato; invariantes intactos.
> Números de `simulation/sim_t108_banda_delta.py`
> (semente fixa 108), cenário 121 cruza os mesmos.

## A pergunta

A T106/T107 definiram a banda de chamada sobre
|trade-alvo| = λ × |desvio de delta|. Com λ < 1
isso é uma banda de delta disfarçada de 3%/λ: a
λ = 0,25 o keeper só chama com desvio de 12% do
NAV, e o delta carregado pode ficar longe de −1x
sem nenhuma chamada. A banda deveria ser definida
sobre o desvio de delta pré-chamada
|delta_pre + NAV| / NAV — a grandeza que a promessa
−1x realmente limita?

## O desenho medido

Regra W10L10 (janela 10, largura 0,10) e oráculo
(λ = 0,25/1 conforme o φ verdadeiro), cada um com
banda-trade de 3% (BT3, a da T107) e banda-delta
de 3%/6%/12% (BD3/BD6/BD12; oráculo só BD3), sob
custo combinado F ∈ {0; 10; 50} US$/chamada ×
c ∈ {0; 10} bps sobre |trade|, formas GEOM, MIN25
e FIXO (média 30 dias, φ = −0,4/+0,4, metade dos
dias em cada), 2.000 caminhos AR(1) de 90 dias por
forma (σ = 3,5%/dia, histórico prévio de 90 dias,
fase inicial aleatorizada 0–60 dias, NAV inicial
US$ 90.000). Além de NAV/chamadas/giro/arrasto,
mede o desvio médio carregado (pós-decisão,
|delta + NAV| / NAV) e o desvio máximo pré-chamada.
Com λ = 1 as duas bandas são idênticas por
construção (verificado em self-check); a diferença
só existe porque o λ adaptativo é < 1 em parte dos
dias. Trocas medianas 3 e fração mediana de dias
φ<0 de 50,0% nas três formas.

## Os números

- **BD3 compra fidelidade de delta pagando chamadas
  — e perde NAV.** Chamadas medianas em 90 dias:
  BT3 38, BD3 63, BD6 42, BD12 20, nas três formas.
  O desvio médio carregado cai de 3,95–4,00% (BT3)
  para 2,92–2,99% (BD3), mas o NAV mediano a custo
  zero já é menor ou igual (GEOM US$ 85.659,33
  contra US$ 85.865,16; MIN25 US$ 86.970,76 contra
  US$ 86.961,68; FIXO US$ 87.328,89 contra
  US$ 87.551,48) e com custo a diferença abre: a
  F = 50, c = 10 bps o arrasto mediano é
  US$ 3.315,39–3.363,27 (BD3) contra
  US$ 2.038,16–2.097,66 (BT3), e o NAV fica
  US$ 1.095,39–1.588,00 atrás. No oráculo o mesmo:
  ORABT3 passa o ORABD3 em US$ 268,82–302,24 a
  custo zero e US$ 1.207,77–1.880,31 a F = 50,
  c = 10 bps.
- **BD6 iguala o número de chamadas sem ganhar
  nada.** Com 42 chamadas contra 38 da BT3 e desvio
  médio de 3,64–3,73%, o NAV da BD6 fica atrás da
  BT3 a custo zero em GEOM/FIXO (US$ 85.577,98/
  87.033,17 contra US$ 85.865,16/87.551,48), na
  frente só em MIN25 (+US$ 51,00, dentro do ruído),
  e atrás nas três formas a F = 50, c = 10 bps
  (US$ 83.321,37/84.744,56/85.133,13 contra
  US$ 83.861,43/84.800,82/85.320,17). Recalibrar a
  largura não salva a definição delta: a mesmo
  orçamento de chamadas, a banda-trade escolhe
  melhor os dias — ela chama quando o ajuste que
  vai executar é grande, não quando o desvio que
  vai continuar carregando é grande.
- **BD12 é a alavanca custo × fidelidade.** Com 20
  chamadas, a BD12 tem o maior NAV mediano entre as
  regras W10L10 quando a chamada é cara (a F = 50,
  c = 10 bps: US$ 84.669,47/85.717,36/86.476,72,
  acima até do ORABD3) e empata perto da BT3 a
  custo zero (−US$ 86,84 a −US$ 189,15). O preço é
  o desvio médio carregado de 5,65–5,67% do NAV
  (contra ~4,0% da BT3) — ou seja, o token entrega
  −1x ± ~0,06x em média. Se isso é aceitável é
  decisão de produto, não de simulação.
- **Nenhuma banda limita o desvio máximo.** O
  desvio máximo pré-chamada mediano fica entre
  19,2% e 26,4% em todas as políticas, inclusive
  19,2–19,6% no L1 diário sem banda: um único dia
  de movimento cria o desvio antes de qualquer
  chamada. A banda limita a persistência do desvio
  (a média carregada), nunca o pico — quem promete
  teto de desvio precisa de keeper intradia, não de
  banda diária.
- **Captura só compara dentro da mesma política de
  chamada.** Contra o ORABD3, a BT3 "captura"
  99,8–119,5% a F = 50, c = 10 bps — de novo a
  régua, agora invertida: o oráculo-delta é uma
  política cara. Contra o oráculo da mesma banda
  (ORABT3), a BT3 captura 80,2%/72,2%/77,0% nesse
  extremo, comparável aos 78,1%/69,7%/70,4% da BD3
  contra o ORABD3.

## Leitura

A definição da T106/T107 sobrevive ao teste: banda
sobre |trade-alvo| de ~3% do NAV continua a
política de chamada recomendada para o desenho
janela 7–10 / largura 0,10–0,20. A banda-delta de
mesma largura é uma política diferente e pior em
NAV (63 chamadas, desvio médio só ~1 ponto menor);
recalibrada para o mesmo número de chamadas (BD6)
também não ganha. O que a BD12 mostra é o eixo de
decisão real: largura da banda troca fidelidade de
delta (desvio médio 4,0% → 5,7%) por custo de
chamada, e a largura ótima depende do F real
cotado no M4. Nada disto decide a Fase 2; prepara
a decisão junto da T26, T36, T90–T107 e do pacote
§10.

## Ressalvas

Caminhos sintéticos AR(1) gaussianos com semente
fixa, sem série real (M9): φ/σ/formas/F/c/bandas
são grade, não estimativa nem cotação de
keeper/gas/taxa (M4); funding fora do NAV; desvio
medido no fechamento diário, sem intradia — o pico
real entre chamadas é maior que o pré-chamada
medido; se a chamada diária já acontece por outro
motivo (funding, lote de mint/resgate), o F
marginal do ajuste é ~zero e a vantagem da banda
larga encolhe; gas estocástico correlacionado com
volatilidade/congestão não modelado; fronteira de
liquidação com delta derivado não medida (desvio
positivo = short maior que −1x aproxima a
liquidação); chamada do último dia cobrada sem
benefício posterior; captura é razão de medianas e
só é legível contra oráculo da mesma política;
medianas de 2.000 caminhos têm erro de amostragem
e diferenças abaixo de ~0,5% não são ranking; piso
zero, liquidação C1 não modelada além do zero do
NAV.

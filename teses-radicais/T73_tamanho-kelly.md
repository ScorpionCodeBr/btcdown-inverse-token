# Tese 73 — Tamanho da posição: a fração de Kelly do DOWN

Data: 2026-12-13. Números de `simulation/sim_t73_kelly.py`
(self-checks OK), cenário 86 cruza os mesmos números. Nada
aplicado ao contrato. Sem deploy, sem dinheiro real.

## A pergunta

A T72 precificou o DOWN como venda de variância para quem está
100% dentro: E[log fator] ≈ −mu − sigma² + 2f por dia. Mas
ninguém precisa estar 100% dentro. Com uma fração constante
`w` do capital em DOWN e o resto em caixa, rebalanceada para
`w`, o crescimento log (Taylor de 2ª ordem, grades da T72) é:

    a    = −mu − sigma²/2 + 2f     (deriva aritmética do DOWN)
    g(w) = w·a − w²·sigma²/2
    w*   = a / sigma²              (Kelly, truncado em [0, 1])

Conferência: g(1) = −mu − sigma² + 2f, o número da T72. A
pergunta nova é onde fica o topo da parábola — e quanto a
posição cheia perde por estar longe dele.

## Os números

- **Na grade central, o tamanho certo é fração, não tudo.**
  Com mu=0: sigma=2%/dia e f=+3 bps/dia é o único canto em que
  w\*=1,00 (g=+2,00 bps/dia, +7,57%/ano bruto — o número da
  T72). Sigma=3%/f=+3: w\*=0,167, g(w\*)=+0,125 bp/dia
  (+0,46%/ano, US$ 90.411,56 sobre US$ 90.000) contra
  g(1)=−3,00 bps/dia (−10,37%/ano, US$ 80.665,39): a mesma
  tese de mercado, sinal trocado só pelo tamanho. Sigma=2%/
  f=+1,5: w\*=0,25, +0,46%/ano contra −3,58%/ano em w=1.
- **Sem prêmio, Kelly manda zero — sempre.** Com mu=0 e f=0,
  w\* bruto é exatamente −0,5 em qualquer sigma: a deriva
  aritmética do DOWN já nasce negativa (−sigma²/2) antes de
  qualquer custo. Sigma=3%/f=+1,5 e sigma=4%/f=+3 também dão
  w\*=0. Ou seja: segurar DOWN sem visão bearish e sem funding
  que pague a variância não é "posição pequena", é posição
  que o critério de crescimento manda não ter.
- **Visão bearish libera tamanho, mas devagar.** Mu=−2 bps/dia
  (mediana do BTC −7,05%/ano) a sigma=3%/f=+1,5 dá w\*=0,056;
  mu=−5 bps/dia (−16,67%/ano em mediana) dá w\*=0,389
  (g=+0,68 bp/dia). E mu=+2 bps/dia mesmo no canto favorável
  (sigma=2%/f=+3) corta w\* de 1,00 para 0,50.
- **O problema: w\* é hipersensível ao parâmetro que ninguém
  conhece.** dw\*/dmu = −1/sigma²: errar mu por 1 bp/dia move
  w\* de 0,25 a sigma=2% e de 0,111 a sigma=3%. Na grade
  central (sigma=3%/f=+3), basta mu=+1,5 bp/dia — BTC subindo
  5,63%/ano em mediana — para o w\* correto ser zero. Kelly
  com mu estimado é amplificador de erro de estimativa.
- **Meio-Kelly é o compromisso padrão:** captura 75% de g(w\*)
  com metade da volatilidade da posição (a sigma=3%/f=+3:
  vol de 0,25%/dia sobre o capital contra 3%/dia em w=1).
- **Manter w constante não é grátis.** O giro diário esperado
  é ≈ w(1−w)·sigma·sqrt(2/pi): 0,33% do capital/dia a
  w=0,167/sigma=3%, custando 0,033 bp/dia a 10 bps sobre o
  giro — 27% do g(w\*)=0,125 bp/dia da grade central. Banda
  de rebalanceamento (só ajustar fora de uma faixa) ou ajuste
  semanal cortam esse custo; rebalancear todo dia no mint/
  resgate come um quarto do prêmio teórico.
- **A distribuição por trás:** em w=1, mu=0, f=0, a
  probabilidade de lucro é Phi(−sigma·sqrt(T)): 45,64% em
  30 dias a sigma=2%, 35,12% em 365 dias, 28,33% a sigma=3%
  (mediana do fator 0,72). O detentor cheio perde na maioria
  dos anos mesmo com o BTC sem deriva — é a venda de
  variância da T72 vista como frequência, não como média.

## Leitura

Isso muda a divulgação e o produto. Primeiro, a unidade
honesta de comunicação não é só "−1x": é o par (sigma de
equilíbrio da T72, fração w\* implicada pelo funding
corrente). Publicar w\* ao lado do NAV diria, na grade de
2026 (f≈+1,5 bps/dia, sigma≈2–3%), "a posição de crescimento
máximo sem visão de direção é 0–25% do capital" — muito
diferente de vender DOWN como alocação cheia. Segundo, se o
produto quiser capturar o detentor de longo prazo, o desenho
natural é um invólucro de fração constante (w fixo com banda
de rebalanceamento contra caixa/BTC — primo do dólar
sintético da T70, que é w=0,5 contra BTC), não o token puro.
Terceiro, Kelly aqui é régua, não recomendação: ele assume mu
conhecido e utilidade log; com mu desconhecido, a leitura
correta é w\* como teto otimista e meio/quarto-Kelly como
prática — e w\*=0 nas grades sem prêmio é o sinal de que o
DOWN é instrumento tático (visão ou hedge, T39/T69/T71), não
alocação estrutural.

## Ressalvas

Taylor de 2ª ordem e retorno aproximadamente normal: a cauda
(+100% num dia zera o NAV; liquidação do short a +50% no
desenho base) está fora — Kelly de verdade com átomo em zero
pediria w ainda menor. Mu/sigma/funding são grades sem série
real (M9); funding constante e não correlacionado (real é
M8). Custos internos do vault, desconto T40/T62 e impostos
fora — o +0,46%/ano em w\* é bruto e some sob a pilha dos
cenários 19/24, o que empurra o w\* líquido para baixo dos
valores da tabela. Caixa rende zero na grade (rendimento do
caixa entraria como −r_caixa em `a`). Utilidade log é uma
escolha; quem segura DOWN como seguro (T39) não está
maximizando crescimento e o w\* dele é outro número.

# Tese 22 — Rendimento do colateral: o lastro não precisa ficar parado — mas ele é a margem

**Data:** 2026-12-11. **Estado:** tese radical nova, simulada
(`simulation/sim_t22_yield.py`, stdlib only, self-checks passam),
integrada ao material de decisão e à simulação principal (cenário 35)
na mesma rodada. **Não é decisão tomada** — é material para o responsável pelo projeto
decidir, junto com o pacote §10 e a Tese 7.

## A premissa questionada

Todas as teses tratam o colateral como parado: ele só paga liquidação
(−1,55%/ano no pacote §10) e recebe funding (+5,6%/ano, baseline
2026). Se o USDC do pacote rendesse, o rendimento compensaria parte
do decaimento lateral. A T22 pergunta quanto — e descobre que a
pergunta certa é outra: **o colateral é a margem do short.** Render
fora da venue exige segregar uma fração `f` do NAV; a margem cai
para `(1−f)·NAV`, a alavancagem sobre a margem sobe para `1/(1−f)`
e a fronteira de liquidação semanal cai de +100% para `+(1−f)`
(antes de margem de manutenção e taxas de liquidação, que a puxam
para baixo). Em compensação, a fração segregada sobrevive à
liquidação: piso de `f·NAV`, não zero — mas o short morre e precisa
ser reaberto pelo keeper, com timing que importa (whipsaw abaixo).

Ou seja: segregar não é "yield grátis", é trocar a fronteira
terminal por um **knock-out com piso** — primo duro da desalavancagem
da Tese 7 — e ainda assumir risco de terceiro (crédito/contrato/
liquidez) sobre o lastro. O rendimento é o prêmio desse risco, não
um desconto no decaimento.

## As trilhas (USDC, semanal, 52 semanas, NAV0 = US$ 90.000)

- **BASE** — pacote §10: liquidação cheia maker 0,03% do NAV/semana,
  funding +5,6%/ano sobre o nocional 1x.
- **SEG-f** — fração `f` segregada rendendo `y`/ano (grade
  ilustrativa de 4%/ano, **não é cotação de nenhum protocolo**),
  margem `(1−f)`. Semana com `r ≥ 1−f`: liquidação, NAV =
  `f·NAV` (+ rendimento da semana, − liquidação), short reaberto na
  semana seguinte com o NAV restante. Sem liquidação, payoff igual
  ao BASE + `f·y/52`.
- **MARGEM-y** — rendimento sobre 100% da margem dentro da venue
  (hipótese: se a venue pagasse; não é fato medido). Fronteira
  +100% intacta, mas rendimento e NAV morrem juntos no +100%.

## Os números (y = 4%/ano ilustrativo)

| Caminho | BASE | SEG-0,25 | SEG-0,5 | SEG-0,75 | MARGEM-y |
|---|---:|---:|---:|---:|---:|
| Plano 52s | 93.708,98 | 94.649,94 | 95.600,17 | 96.559,76 | 97.528,79 |
| Lateral +5%/−4,76% | 82.788,53 | 83.622,83 | 84.465,37 | 85.316,24 | 86.175,51 |
| Volátil +10%/−9,09% | 58.200,46 | 58.793,01 | 59.391,48 | 59.995,92 | 60.606,39 |
| Crash −10%/s ×13 | 323.097,62 | 326.267,95 | 329.468,77 | 332.700,39 | 335.963,08 |
| Rally +5%/s ×13 | 48.140,19 | 48.629,97 | 49.124,63 | 49.624,23 | 50.128,81 |
| Emboscada +60% s1 | 37.544,09 | 37.931,99 | 47.767,02 | 72.355,82 | 39.119,38 |
| Emboscada +100% s1 | 0,00 | 23.650,66 | 47.767,02 | 72.355,82 | 0,00 |
| Rally +30%/s ×4 | 22.541,06 | 22.774,89 | 23.011,10 | 30.444,26 | 23.490,74 |

Leitura: nos caminhos sem liquidação, o rendimento é exatamente o
que parece — `f·y` ao ano (SEG-0,5: +2%/ano; plano US$ 95.600,17 vs
93.708,98). Ele **não** conserta o lateral: o rendimento de
equilíbrio para zerar o ano lateral com `f=0,5` é **16,67%/ano**
sobre a metade segregada, e no lateral volátil **86,42%/ano** —
ordens acima de qualquer grade ilustrativa honesta. (No plano, o
equilíbrio é ≤0: o funding já cobre a liquidação.) Quem vende
"yield compensa o decaimento" está vendendo um número que não fecha.

O efeito grande não é o rendimento, é o piso: na emboscada de +60%,
SEG-0,5 termina em US$ 47.767,02 contra 37.544,09 do BASE, e no
+100% sobrevive com o piso enquanto BASE e MARGEM-y zeram. SEG-0,75
(fronteira +25%/semana) até "vence" o rally de +30%/semana ×4
(US$ 30.444,26 vs 22.541,06) porque liquida na primeira semana e
para de perder — é um knock-out, não um −1x: depois da liquidação
o token não é mais inverso até o keeper reabrir, e a promessa do
produto muda.

## O preço que a tabela semanal não mostra

- **Whipsaw intradia:** +60% intradia fechando plano numa semana —
  BASE nem percebe (US$ 90.000); SEG-0,5 liquida a +50% e termina
  com US$ 45.000 se o keeper espera o fechamento, ou US$ 61.875,00
  se reabre no pico e a volta a plano (−37,5% do pico) paga o short
  novo. A fronteira menor transforma ruído intradia em perda
  realizada; o resultado depende de latência do keeper (Tese 4).
- **Evento de perda no empréstimo:** haircut único `h` sobre a
  metade segregada (f=0,5, y=4%): h=10% custa 5% do NAV = 2,6 anos
  de rendimento; h=20% → 10% do NAV = 5,3 anos; h=50% → 25% =
  14,4 anos; h=100% → 50% = 34,7 anos. Um evento apaga décadas do
  prêmio — a assimetria é a do lastro, não a do trade.
- **Liquidez de resgate:** fração segregada pode não sair na hora;
  resgate maior que a margem líquida vira fila ou resgate parcial.
  Não modelado — é desenho de produto (lote semanal da Tese 12
  ajuda, não resolve).
- **Dupla contagem:** funding já tem componente de juros; rendimento
  sobre a mesma margem dentro da venue (MARGEM-y) só existe se a
  venue pagar os dois — hipótese não verificada, não somar por
  padrão. A segregação evita a dupla contagem pagando com margem
  menor.

## Trade-off e recomendação (sem decidir)

Rendimento do colateral não é caminho para viabilizar o lateral —
o equilíbrio de 16,67%/ano (lateral calmo) a 86,42%/ano (volátil)
fecha essa porta com números. O que a segregação realmente oferece
é um piso pós-liquidação comprado com fronteira menor, whipsaw
intradia e risco de terceiro sobre o lastro. Isso compete com a
Tese 7 (desalavancagem parcial assimétrica), que busca proteção
parecida sem entregar o lastro a um protocolo de empréstimo.
Recomendação registrada: **não adotar yield como argumento de
viabilidade**; se algum dia houver segregação, que seja decidida
como knock-out com piso (produto diferente, nomeado), com `f`
pequeno (0,25: fronteira +75%, piso 25%) e só depois de cotar
rendimento e risco reais — nenhum número aqui é cotação.

## O que o responsável pelo projeto precisa decidir (Tese 22)

1. **Yield fora do argumento de viabilidade** (equilíbrio
   16,67–86,42%/ano fecha a porta), ou quer cotação real de
   rendimento/risco antes de arquivar?
2. **Knock-out com piso** (segregação) interessa como produto
   nomeado, ou a proteção fica só com a Tese 7 assimétrica?
3. Se segregar um dia: **teto de `f`** (0,25?) e regra de fila de
   resgate para a fração ilíquida?

## Ressalvas

`y=4%/ano` é grade ilustrativa sem fonte (nenhum protocolo cotado;
rendimento real varia, pode ir a zero); fronteira de liquidação
otimista (sem manutenção/taxas — a real é menor); funding constante
+5,6%/ano (M8: em crash tende negativo, piora todas as trilhas);
reabertura pós-liquidação assumida na semana seguinte sem custo de
keeper além da liquidação; resgate com fração ilíquida não
modelado; caminhos à mão, sem história real (M9). Nenhum número
aqui é promessa de retorno.

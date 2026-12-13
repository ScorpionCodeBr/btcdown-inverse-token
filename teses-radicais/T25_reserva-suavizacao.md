# Tese 25 — Reserva de suavização intertemporal: o seguro se autofinancia?

**Data:** 2026-12-11 (rodada horária das 14:36 -03) · **Estado:** tese
preparada para decisão, nada adotado · **Simulação:**
`simulation/sim_t25_reserva.py` → `simulation/results_t25_reserva.csv`
(self-checks passam) · Cenário 38 da simulação principal cruza os números.

## A premissa questionada

Cada semana e cada coorte do DOWN se sustenta sozinha: quem entra hoje
recebe exatamente o payoff da semana, e o fundo de seguro do desenho
original é uma promessa sem fonte de financiamento desenhada. A T22
pré-financia um piso segregando colateral (e baixando a fronteira de
liquidação); a Tese 9 cobra taxa explícita. A T25 pergunta o contrário:
e se o seguro nascer dos próprios ganhos — reter parte das semanas boas
numa reserva (modelo *with-profits* de seguradora) e gastá-la nas
semanas ruins?

## Mecânica modelada

Pacote §10 (USDC, short 1x, semanal, maker 0,03%/liquidação, funding
5,6%/ano), NAV0 = US$ 90.000, 52 semanas. O NAV do holder `H` fica
investido; a reserva `R` fica em caixa. A cada semana, sobre o resultado
de `H`: ganho → transfere `retain` do ganho para `R`; perda → transfere
`min(R, cover × perda)` de `R` para `H`. Variantes: **SUAVE** (retém
30%, cobre 50%) e **FORTE** (retém 50%, cobre 100%). Semana de +100%
liquida `H`; `R` sobrevive em caixa. Total econômico = `H + R`.

## Números verificados (US$)

| caminho | pacote | SUAVE total (H+R) | FORTE total (H+R) |
|---|---:|---:|---:|
| Plano 52 sem | 93.708,98 | 93.686,88 | 93.672,25 |
| Lateral +5%/−4,76% | 82.788,53 | 84.284,36 | 85.295,95 |
| Volátil +10%/−9,09% | 58.200,46 | 62.373,44 | 65.313,41 |
| Lateral largo +20%/−16,67% | 15.632,87 | 20.397,42 | 24.317,68 |
| Crash −10%/sem ×13 | 323.097,62 | 279.922,07 | 256.193,90 |
| Queda −2%/sem ×52 | 262.128,12 | 233.782,51 | 218.035,74 |
| Rally +5%/sem ×13 | 48.140,19 | 48.133,82 | 48.129,60 |
| Rally +2%/sem ×52 | 32.812,03 | 32.812,03 | 32.812,03 |
| Emboscada +100% sem 1 | 0,00 | 0,00 | 0,00 |
| Crash ×13, depois +100% | 0,00 | 54.971,93 | 80.494,80 |
| Crash depois rally | 165.981,77 | 155.647,72 | 146.534,64 |
| Rally depois crash | 165.981,77 | 144.096,73 | 132.042,69 |

## Leitura honesta

1. **Suavizar não cria dinheiro — é desalavancagem assimétrica
   disfarçada.** O total só difere do pacote pelo arrasto do caixa:
   `R` fora do short não ganha funding nem crash (crash: SUAVE entrega
   US$ 43.175,55 a menos que o pacote) e não perde lateral/rally
   (volátil: US$ 4.172,98 a mais). É prima da Tese 7/T21, com o gatilho
   trocado: reduz exposição *depois de ganhar*, não depois de perder.
2. **O seguro só existe para quem já ganhou.** Emboscada de +100% na
   semana 1 zera tudo (`R` ainda não nasceu) — o oposto do piso da
   T22, que é pré-financiado. Depois de um crash de 13 semanas, a
   mesma emboscada deixa US$ 54.971,93 (SUAVE). Quem entra no topo,
   antes de qualquer ganho, está exatamente tão exposto quanto no
   pacote (rally +2%/sem: números idênticos ao centavo).
3. **A ordem dos caminhos decide, e isso é transferência entre
   coortes.** Crash→rally e rally→crash têm o mesmo pacote
   (US$ 165.981,77) mas SUAVE difere em US$ 11.550,99 entre as ordens.
   Após o crash, `R/H = 25,19%`: um entrante novo do mesmo tamanho que
   não pague pela reserva corta a cobertura dos antigos pela metade
   se `R` for socializada pro-rata; quem sai deixando `R` para trás
   subsidia quem fica. Precificar `R` no mint/resgate resolve o
   arbítrio — e transforma a suavização em contabilidade (o holder
   paga pelo próprio seguro), restando só o efeito desalavancagem.
4. **O `H` exibido mente se `R` ficar fora do preço.** No crash, o
   holder vê H = US$ 222.945,45 (SUAVE) enquanto o total é
   US$ 279.922,07: ou o DOWN precifica `H+R` (e a "suavização" some
   do preço, vira só alocação caixa/short), ou precifica `H` (e
   mint/resgate arbitram a diferença). Não há terceira opção.

## Trade-offs e implicações para a Fase 2

- A favor: financia o fundo de seguro sem taxa nova nem segregação
  inicial; amortece o decaimento lateral (o pior defeito do produto)
  exatamente nos regimes em que ele morde; piso pós-liquidação sem
  baixar a fronteira como a T22.
- Contra: cobra o crash (o momento em que o holder mais quer o
  payoff) em 13–21% do total; não protege entrante novo nem
  emboscada precoce; exige regra de coorte (preço de entrada/saída
  de `R`, destino de `R` na saída, reabertura pós-liquidação) que é
  desenho de produto e jurídico, não só de contrato; `R` em caixa é
  risco de emissor/stablecoin parado.
- Se o responsável pelo projeto gostar do efeito, a forma honesta de o obter talvez
  seja nomeá-lo: desalavancagem pós-ganho (regra explícita sobre
  `L`, junto da Tese 7), sem a ficção de seguro mútuo entre coortes.

## Perguntas de decisão

1. O fundo de seguro deve ser financiado por retenção de ganhos
   (T25), taxa explícita (Tese 9), segregação (T22) ou não existir?
2. Se T25: `R` entra no preço de mint/resgate (sem transferência
   entre coortes) ou é mutualizada (com transferência declarada)?
3. Aceita pagar 13% do crash (SUAVE) pelo amortecimento lateral?
4. Pós-liquidação com `R > 0`: reabre posição com `R`, paga em BTC
   e encerra a série, ou vira piso permanente tipo T22?
5. Incluir trilha SUAVE no backtest de história real (M9)?

## Ressalvas

Caminhos à mão, sem história real (M9); funding constante (M8 — no
crash real o funding negativo comeria parte do ganho retido);
fronteira de liquidação otimista; coorte única sem entrada/saída na
tabela (arbítrio quantificado só em aritmética); reserva sem
rendimento e sem risco de emissor; parâmetros 30/50 e 50/100 a
priori, sem busca em grade; reabertura pós-liquidação não modelada.

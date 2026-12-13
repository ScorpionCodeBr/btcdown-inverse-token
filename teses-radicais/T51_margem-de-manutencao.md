# Tese 51 — A fronteira se move: margem de manutenção

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t51_margem_manutencao.py` (stdlib only,
> self-checks passam) e `results_t51_margem_manutencao.csv`;
> cenário 64 da simulação principal cruza os mesmos números.
> Grades sem fonte estão marcadas como grade (M4/M9).

## A premissa questionada

O pacote §10 (colateral USDC + short 1x + lote semanal) publica a
fronteira como **+100% numa semana**: é onde a equity zera. Isso
assume margem de manutenção (`mm`) zero. Nenhuma venue real espera a
equity zerar: ela liquida quando `equity / nocional_mark < mm`.

Com short nocional = equity `E` na âncora, após retorno semanal `r`
a equity é `E(1−r)` e o nocional mark é `E(1+r)`. A razão é
`(1−r)/(1+r)`, e a liquidação dispara em:

```text
r* = (1 − mm) / (1 + mm)
mm = 1%  -> +98,02%      mm = 10% -> +81,82%
mm = 5%  -> +90,48%      mm = 25% -> +60,00%
```

A T32 citou o `mm = 1%` de passagem (+98,02%); nenhuma tese
precificou a escada inteira, o resíduo que sobra, nem os dois jeitos
de a fronteira andar sem o preço andar:

1. **Hike de estresse:** a venue sobe o `mm` no meio da posição.
2. **Tier por tamanho:** o NAV cresce no crash, o short reancorado
   entra num tier de `mm` maior, e a fronteira da semana seguinte
   encolhe justamente quando o token está grande.

Difere da T44 (ADL: a venue fecha short *vencedor*), da T50
(buffer local/ponte) e da Tese 7 (desalavancar por escolha nossa):
aqui quem desalavanca é a venue, no pior momento, pela regra dela —
e a regra pode mudar no meio do caminho.

## Variantes e números (52 semanas, US$)

Pacote semanal, funding +5,6%/ano, settle 0,03% (convenção
T20–T50). Se o pico semanal atinge `r*`, a venue liquida; o resíduo
volta a ser pacote na semana seguinte. Duas execuções: **no limite**
(resíduo `E·2mm/(1+mm)`, a equity no ponto de disparo — otimista,
assume book contínuo) e **gap** (executa no preço do pico, resíduo
`max(E(1−pico),0)` — salto sem book).

| Cenário | pacote mm0 | mm1 | mm5 | mm10 | mm25 | mm10 gap |
|---|---:|---:|---:|---:|---:|---:|
| Plano 52 sem | 93.708,98 | 93.708,98 | 93.708,98 | 93.708,98 | 93.708,98 | 93.708,98 |
| Volátil +10%/−9,09% ×26 | 58.200,46 | 58.200,46 | 58.200,46 | 58.200,46 | 58.200,46 | 58.200,46 |
| Crash −10% ×13 | 323.097,62 | 323.097,62 | 323.097,62 | 323.097,62 | 323.097,62 | 323.097,62 |
| Emboscada +10%/+90% | 8.516,51 | 8.516,51 | 8.516,51 | 15.324,12 | 33.713,07 | 8.428,27 |
| Salto +85% sem 1 | 14.142,06 | 14.142,06 | 14.142,06 | 17.024,77 | 37.454,49 | 14.045,43 |
| Salto +100% sem 1 | 0,00 | 1.854,18 | 8.917,74 | 17.024,77 | 37.454,49 | 0,00 |
| Alta +50% ×2 | 23.477,69 | 23.477,69 | 23.477,69 | 23.477,69 | 23.477,69 | 23.477,69 |
| Reversão +60%/−50% | 56.295,94 | 56.295,94 | 56.295,94 | 56.295,94 | 56.161,58 | 56.295,94 |
| Intra +60%/−50% (fecha −20%) | 112.430,60 | 112.430,60 | 112.430,60 | 112.430,60 | 37.454,49 | 112.430,60 |
| Intra +90%/−50% (fecha −5%) | 98.389,38 | 98.389,38 | 98.389,38 | 17.024,77 | 37.454,49 | 9.363,62 |

Leitura:

- **`mm` não custa arrasto, custa fronteira** (como o buffer da
  T50): plano, volátil, crash e alta +50%×2 são idênticos ao centavo
  para todo `mm`. O preço aparece só nos caminhos que encostam na
  fronteira.
- **Liquidar no limite não é perder tudo — é truncar.** No salto de
  +100%, o pacote zera e o `mm10` no limite guarda US$ 16.363,64 de
  resíduo (18,18% da equity; US$ 17.024,77 após o resto do ano
  plano), o `mm25` guarda US$ 36.000,00 (40%). Fronteira menor troca
  por piso maior — a mesma troca da T50/T46, imposta pela venue.
- **O piso é execução, não regra.** O `mm10_gap` (salto sem book,
  executa no preço do pico) zera no +100% como o pacote e termina a
  emboscada *abaixo* dele (US$ 8.428,27 vs US$ 8.516,51, funding e
  settle da semana perdidos). Quem promete o piso está prometendo
  liquidez no salto.
- **O fechamento semanal mente; a liquidação olha o pico.** Intra
  +60%/−50% fecha a semana em −20% (pacote: US$ 112.430,60), mas o
  `mm25` liquida no pico de +60% e o resíduo em caixa não participa
  da queda: US$ 37.454,49. Intra +90%/−50% fecha −5% (pacote
  US$ 98.389,38); `mm5` sobrevive por 0,48 ponto (fronteira
  +90,48%), `mm10` liquida no pico e termina em US$ 17.024,77,
  `mm10_gap` em US$ 9.363,62. Toda a contabilidade semanal do repo
  (fechamento a fechamento) é cega para isso.
- **Reversão entre semanas quase não pune:** +60%/−50% em duas
  semanas, o `mm25` liquida na fronteira exata, rehedgeia o resíduo
  no lote seguinte e termina em US$ 56.161,58 vs US$ 56.295,94 —
  só o funding/settle da semana da liquidação. O dano do `mm` é
  intra-semana (pico sem rehedge) e de execução (gap/taxa), não o
  ato de liquidar em si.

## Episódios: a fronteira anda sem o preço andar

- **Hike:** semana a +60% — equity US$ 36.000,00, nocional mark
  US$ 144.000,00, razão equity/nocional de 25,00%. Se a venue sobe
  o `mm` de 5% para 30% (grade), a posição liquida na hora, sem o
  BTC se mover mais um centavo. Taxa de liquidação grade de 1% do
  nocional: US$ 1.440,00 (4,00% da equity restante) — fora da
  tabela principal.
- **Tier pós-crash:** após o crash o NAV é US$ 323.097,62 e o short
  reancorado tem esse nocional. Se o tier por tamanho sobe o `mm` de
  1% para 10% (grade), a fronteira da semana seguinte cai de
  +98,02% para +81,82%: crescer compra fronteira menor, e o teto de
  mint da T43 ganha um segundo motivo (não só impacto de preço —
  também `mm`).

## Trade-off

A favor de tratar: a fronteira publicada (+100%) é o número mais
citado do pacote e hoje é um teto com `mm = 0`; a fórmula
`r* = (1−mm)/(1+mm)` custa uma linha e transforma a promessa em
função do parâmetro que a venue realmente controla. Contra: se o
`mm` real da venue escolhida for ~1%, o efeito é +98,02% vs +100% —
ruído perto dos outros riscos; a tese só morde se `mm` for grande,
subir em estresse, ou tiver tiers — e nada disso está medido (M4).
Liquidar cedo também *protege* nos saltos (resíduo), então "mm alto
é ruim" é falso sem qualificar pico vs fechamento e gap vs limite.

## Recomendação registrada (sem decidir)

Não publicar fronteira sem o `mm` ao lado: "+100% com mm=0;
+(1−mm)/(1+mm) com o mm da venue". Medir no M4, como critério de
venue junto da T44/T48: tabela de `mm` (definição: fração do
nocional mark? da margem inicial?), tiers por tamanho, política
histórica de hike em estresse, taxa de liquidação e liquidação
parcial. Se o `mm` efetivo passar de ~5%, a fronteira honesta cai
para baixo de +90% e o desenho precisa escolher: aceitar e rotular,
postar margem extra (buffer, T50 — que compra razão equity/nocional
ao custo de fronteira de margem), ou reduzir o short (Tese 7).
Decidir junto com o pacote §10, a Tese 7, a T32, a T43, a T44 e a
T50.

## O que o responsável pelo projeto precisa decidir (Tese 51)

1. A fronteira publicada vira função do `mm` da venue, ou +100%
   continua como teto rotulado "mm=0"?
2. Tabela de `mm`/tiers/hike/taxa de liquidação entra como critério
   de venue no M4 (junto de ADL T44 e legibilidade T48)?
3. Se o `mm` efetivo for >5%: rotular a fronteira menor, postar
   margem extra, ou reduzir o short (Tese 7)?
4. Resíduo de liquidação rehedgeia fora do lote (keeper, T35/T44)
   para não perder a reversão intra-semana, ou só no lote?

## Ressalvas honestas

- `mm` (0/1/5/10/25%), hike para 30%, tier 1%→10% e taxa de
  liquidação de 1% são grades sem fonte: nenhuma tabela de `mm` da
  venue está no repo (M4). A definição real pode ser fração do
  nocional mark, da margem inicial ou tier por tamanho — cada uma
  muda a fórmula da fronteira.
- Execução no limite assume book contínuo até `r*`; gap assume
  execução no pico. A verdade é intradia e depende de liquidez no
  salto — não medida.
- Liquidação parcial, cross-margin com outro colateral (T45),
  margem extra postada (T50) e rehedge intra-semana pelo keeper
  (T35) fora do modelo; funding/settle da semana da liquidação
  perdidos por hipótese.
- Picos intra-semana são construídos à mão (dois casos); frequência
  de pico-que-liquida com fechamento benigno pede história intradia
  real (M9) — nada anualizado.
- Funding constante grade (M8); caminhos à mão sem história real
  (M9).

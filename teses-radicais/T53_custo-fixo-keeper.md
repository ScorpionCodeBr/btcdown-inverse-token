# Tese 53 — Custo fixo por lote (gás + keeper): o NAV mínimo viável

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t53_custo_fixo_keeper.py` (stdlib only, self-checks
> passam) e `results_t53_custo_fixo_keeper.csv`; cenário 66 da
> simulação principal cruza os mesmos números. As grades de `F` são
> ilustrativas, sem fonte no repo — medir é M4.

## A premissa questionada

Todo custo precificado até aqui é proporcional ao NAV ou ao nocional
(position fee, funding, slippage, taxa mint/resgate). O custo **fixo**
de executar um lote de liquidação — gás das transações de
rebalanceamento mais o mínimo que o keeper aceita receber — está
registrado como "não modelado" (`simulation/README.md`, Limitations;
ressalvas da T23, T26 e T35) e nunca ganhou número. Custo fixo não
encolhe com vault pequeno: `drag = lotes/ano · F / NAV`. É o único
custo do desenho que pune escala pequena — e o vault do modelo tem
NAV de US$ 90 mil (1 BTC).

Grades de `F` (US$/lote, sem fonte): 0,50 (L2 barato, keeper
próprio), 5 (L2 normal), 50 (congestão ou keeper pago), 500 (L1
congestionada / keeper com margem real). Frequências: mensal (12,
T17), semanal do pacote §10 (52), diária do desenho atual (365),
7 tranches semanais escalonadas (364, T23). BTC parado isola o custo
fixo: NAV após 1 ano = NAV − lotes·F.

## Números (NAV US$ 90 mil salvo indicação)

| Caso | Custo/ano | Drag/ano | NAV mín. p/ drag ≤0,10%/ano |
|---|---:|---:|---:|
| Semanal, F=0,50 | US$ 26 | 0,0289% | US$ 26 mil |
| Semanal, F=5 | US$ 260 | 0,2889% | US$ 260 mil |
| Semanal, F=50 | US$ 2.600 | 2,8889% | US$ 2,6 mi |
| Semanal, F=500 | US$ 26.000 | 28,8889% | US$ 26 mi |
| Diário, F=5 | US$ 1.825 | 2,0278% | US$ 1,825 mi |
| Diário, F=50 | US$ 18.250 | 20,2778% | US$ 18,25 mi |
| Tranches ×7 (T23), F=5 | US$ 1.820 | 2,0222% | US$ 1,82 mi |
| Mensal, F=50 | US$ 600 | 0,6667% | US$ 600 mil |
| Semanal, F=50, NAV US$ 900 mil | US$ 2.600 | 0,2889% | US$ 2,6 mi |
| Semanal, F=50, NAV US$ 9 mi | US$ 2.600 | 0,0289% | US$ 2,6 mi |

Usuário (mint+resgate, 2 transações): ida e volta a F=5 custa
US$ 10 — 10% de um ticket de US$ 100, 1% de US$ 1.000; a F=50,
US$ 100 — 10% de US$ 1.000, 1% de US$ 10.000. O gás iguala as taxas
mint/resgate (0,2% ida e volta) num ticket de `1000·F`: US$ 5.000 a
F=5, US$ 50.000 a F=50. Abaixo disso, o custo de entrada/saída é
gás, não taxa.

## Leitura

1. **Na escala do modelo, F decide se o pacote é barato.** O custo
   proporcional do pacote §10 é −1,55%/ano; a F=50 e NAV US$ 90 mil
   o custo fixo adiciona 2,89%/ano — quase o triplo do custo que o
   pacote foi desenhado para ter. A F=5 adiciona 0,29%/ano (aceitável,
   mas não zero); só a F=0,50 ele some (0,03%/ano). Todas as
   comparações proporcionais do repo pressupõem implicitamente
   F≈0 ou NAV grande.
2. **Frequência multiplica o fixo, não só o proporcional.** Diário a
   F=5 já custa 2,03%/ano de fixo, por cima dos −48% a −67%/ano
   proporcionais; a F=50, 20,28%/ano. As tranches da T23 têm contagem
   de lotes de desenho diário (364/ano): o escalonamento custa
   1,73 pp/ano a mais que o lote semanal único a F=5 (2,02% vs
   0,29%) — preço que a T23 não tinha como mostrar. Mensal (T17) é
   o único desenho que tolera F alto em NAV pequeno.
3. **Keeper é problema de liveness, não só de drag (liga com a T35).**
   Recompensa de 0,1% do NAV por lote (grade da T35) vale US$ 90 a
   NAV US$ 90 mil: cobre F=50, não cobre F=500 — e se a recompensa é
   menor que o custo, ninguém aparece e o lote atrasa. NAV mínimo
   para a recompensa cobrir F: `1000·F` (US$ 50 mil a F=50, US$ 500
   mil a F=500). Recompensa percentual tem piso de escala embutido;
   recompensa fixa em dólar tem o problema inverso (drag).
4. **Espiral em NAV pequeno.** Com BTC parado e F=500 semanal, o NAV
   de US$ 90 mil zera em 3,46 anos só de custo fixo — e o drag
   percentual acelera conforme o NAV cai, porque o numerador não cai.
   Vault pequeno não é só ineficiente: é terminal em horizonte
   finito mesmo sem o BTC andar. Isso define um NAV mínimo de
   lançamento (e um gatilho de desligamento ordenado abaixo dele)
   que nenhum documento do repo declara hoje.
5. **Ticket pequeno é inviável por gás antes de ser por taxa.** A
   F=5, ticket abaixo de US$ 5.000 paga mais gás ida e volta que
   taxa; a F=50, abaixo de US$ 50.000. Mint/resgate em lote
   (batching de usuários, T23/T30) ou chain barata não é otimização:
   é o que decide quem pode usar o token.

## Trade-off e recomendação (sem decidir)

A favor de declarar: NAV mínimo de lançamento + chain escolhida pelo
F medido transformam um custo invisível em parâmetro de desenho, e a
conta é trivial. Contra: F é grade sem fonte — gás de L2 e mercado de
keeper mudam, e um NAV mínimo publicado com F errado vira promessa
errada nos dois sentidos. Recomendação: medir F real (gás do lote na
chain candidata + cotação de keeper) no M4 antes de publicar qualquer
custo do pacote; declarar NAV mínimo como função de F
(`lotes·F/0,1%`), não como número solto; decidir recompensa do keeper
(fixa vs percentual com piso) junto com a T35, e batching de
mint/resgate junto com a T23/T30. Decidir junto com o pacote §10, a
T17, a T23, a T35 e a T43 (capacidade/teto — o teto tem um piso
espelhado). Nenhuma mudança de contrato nesta rodada.

# The plan behind the war and food study

This plan was frozen on 31 December 2026 at 15:55:28 UTC, before the test ran, and is quoted here unchanged.
It was not published in advance.
The result is in [Did the war at Hormuz reach food prices in Brazil?](war-to-plate.md)

This command removes the note and the quote marks and gives the hash of the frozen plan:

```sh
sed -nE 's/^> ?//p' docs/war-to-plate-plan.md | shasum -a 256
```

> # From Hormuz to the plate: final plan
>
> Written on 31 December 2026.
> None of its three authors has seen a Brazilian food price from March 2026 or later. For the first two, this is their own account.
> This file is frozen: its SHA-256 and the time are in `plano-final.sha256`.
>
> ## In short
>
> 1. **The war reached the diesel pump in the week of 8 March 2026.** This part is settled.
> 2. **The plate is still unknown.** One test will answer, with the rules below and no choice left open.
> 3. **The most likely answer is "we cannot tell".**
>    The fuel to carry one kilo 1,000 km costs 1.9 to 5.5 cents (centavos of a real).
>    The test only sees about 8.6 cents or more reliably (8 times in 10).
> 4. **"It did not arrive" is no longer a possible answer.** The test is not sharp enough to say it.
> 5. **What we can always publish:** when the war reached each step, how many cents of diesel are in a kilo, and the most that could have arrived.
>
> ## 1. What had already been seen, and by whom
>
> | Who | What they saw |
> | --- | --- |
> | Earlier agents | Ships, world prices, imports and pump diesel, all of 2026 |
> | Agents on another question (the São Paulo price of the current month) | Conab daily wholesale, DIEESE and IBGE files that include 2026. They did not look at diesel or fertilizer |
> | Author of plan v1 | Food prices up to February 2026. By accident, titles of three Conab bulletins and one central bank box from 2026, without prices |
> | Author of the critique | Food prices up to February 2026. For later months, only which rows exist. By accident, two 2026 headlines on rice in Rio Grande do Sul; one, from March, said the farm price was reacting. Neither was opened |
> | Author of this plan | Plan v1, the critique, and food prices up to February 2026. For later months, only row counts |
>
> IBGE prices for March to November 2026 are already on disk, so that their hash can be frozen.
> A script turned them into a table and printed only the number of rows (1,692).
>
> **Results already known, all from before the war:**
>
> - **The diesel rise of 2022** (R$ 1.45): this test gives +0.5 cents, range -5.6 to +6.2. It would say "we cannot tell".
> - **The rise of 2023** (R$ 1.04): -2.4 cents, range -8.6 to +2.4. Same answer.
> - **All diesel moves from 2013 to February 2026 together:** no sign of them in the shop by distance. Nine months later, 0.003 litre per kilo per 1,000 km, range -0.010 to 0.016. One way in a 14-tonne truck uses 0.024. We tried four delays (4, 6, 9 and 12 months), and the upper limit stays below 0.018 in all of them. Plan v1 had 0.018, range -0.005 to 0.042, with hauls from the nearest supplier.
>
> ## 2. The chain up to the truck
>
> "Arrived" means the first month outside the range of the 12 months before, if the next two stay outside on the same side. Diesel uses weeks.
>
> | Step | Arrived | Number | Source |
> | --- | --- | --- | --- |
> | Ships through Hormuz | March 2026 | 3.2 a day. The lowest month of the year before was 55.5 | IMF PortWatch |
> | Brent oil | March 2026 | US$ 104, after a year between 63 and 73 | World Bank |
> | Urea, world price | March 2026 | US$ 726 a tonne, after 387 to 508. Back to 400 in July | World Bank |
> | Urea bought by Brazil | March 2026 | US$ 492 a tonne, after 369 to 434. Then 575 in April, 586 in June, 418 in July | Comex Stat |
> | Diesel S10 at the pump | Week of 8 March | R$ 6.89 a litre, after 6.02 to 6.43. Peak 7.58 on 29 March and 5 April | ANP |
> | Truck freight | Not tested | The legal minimum freight rose on 13 March. That is a rule, not a price paid | ANTT notice, as reported by a builders' association (CBIC) |
>
> - Ships that turn off their signal are not counted.
> - The Comex Stat price is at the port of origin, without freight.
> - From April to November, countries that ship through Hormuz supplied 9.9% of Brazil's urea, against 23.6% a year earlier. Oman is not counted among them.
> - The government softened the rise at the pump. It paid producers and importers R$ 0.32 a litre from 12 March (Decree 12,878), and importers up to R$ 1.20 more from April (Decree 12,930).
> - **No study we opened measures the delay from diesel to food in Brazil.** In 13 inland markets of East Africa, 80% of an oil shock took 7 to 28 months to reach local maize. In 4 other markets it took 2 to 11 ([Dillon and Barrett, 2013 draft](https://www.imf.org/external/np/seminars/eng/2014/food/pdf/DillonBarrett.pdf), table 14).
>
> **Fertilizer: no test.**
> Urea was dear from March to June and back to normal in July, before the main planting.
> Even all of it bought at June's price adds under 3 cents to a kilo of maize.
> A smaller harvest would only show in 2027.
>
> **Wholesale: no test and no claim.**
> The best wholesale design in plan v1 could only see 12 cents or more.
> The answer for wholesale is "we cannot tell with these data", and it is written now.
>
> ## 3. How many cents of diesel are in a kilo
>
> At the real rise from December-February to April-June: R$ 1.15 a litre.
>
> | Food | Price, R$/kg | Mean haul | Diesel, cents | High end, share of price | Longest haul | Diesel, cents |
> | --- | --- | --- | --- | --- | --- | --- |
> | Salt | 2.58 | 2,300 km | 4 to 13 | 4.9% | Rio Branco, 4,419 km | 8 to 24 |
> | Rice | 4.45 | 1,730 km | 3 to 9 | 2.1% | Recife, 3,529 km | 7 to 19 |
> | Refined sugar | 4.47 | 1,064 km | 2 to 6 | 1.3% | Fortaleza, 2,386 km | 5 to 13 |
> | Crystal sugar | 3.59 | 1,064 km | 2 to 6 | 1.6% | Fortaleza, 2,386 km | 5 to 13 |
> | Soybean oil | 9.36 | 1,196 km | 2 to 7 | 0.7% | Recife, 2,214 km | 4 to 12 |
> | Long-life milk | 5.79 | 712 km | 1 to 4 | 0.7% | Rio Branco, 1,516 km | 3 to 8 |
> | Chicken, whole and parts | 13.47 and 13.79 | 894 km | 3 to 7 | 0.5% | São Luís, 1,794 km | 5 to 14 |
> | Pork | 22.33 | 934 km | 3 to 7 | 0.3% | Aracaju, 1,655 km | 5 to 13 |
>
> - **Low end:** a 30-tonne truck, one way (0.0167 litre per kilo per 1,000 km). **High end:** a 14-tonne truck that comes back empty (0.0476). Chicken and pork travel cold: 0.0250 and 0.0694.
> - Litres per km come from two official freight tables of 2026 where only the diesel price changed. The loads of 14 and 30 tonnes are our assumption.
> - The test compares its result with the dry trucks. Meats, which travel cold, had 8% of the weight in a run before the war.
> - These are estimates, not maximums. Diesel in tractors and city deliveries is not in them.
>
> ## 4. The main test (only one)
>
> **Idea.** The war made every kilometre dearer.
> If that reached the shop, food that travels farther should have risen more, compared with other foods in the same place.
> Harvests, the dollar and the season mostly cancel out, because they move a food everywhere. Section 5 checks what is left.
>
> | Rule | Choice |
> | --- | --- |
> | Prices | IBGE consumer price index, 16 regions. Conab does not enter |
> | Foods | Salt, rice, refined sugar, crystal sugar, soybean oil, long-life milk, whole chicken, chicken parts, pork |
> | Before and after | December 2025 to February 2026, and April to June 2026. March is left out |
> | Change | Logarithm of the price index, mean after minus mean before. **No earlier year is subtracted** |
> | Haul | By road. No state sells more than it makes. Near suppliers are preferred: before balancing, one 150 km farther sells about a third as much (`fluxos.csv`). Salt comes from Mossoró |
> | Diesel | Each stretch counts the mean rise of the state it leaves and the state it reaches, from R$ 0.66 (Amapá) to R$ 1.61 (Bahia) |
> | Price of a kilo | January-February 2026, Conab. A straight line of price on haul when 15 capitals or more were surveyed, otherwise the median (`preco_base.csv`) |
> | Missing data | At least two of three months on each side, five places per food, three foods per place. Nothing is filled in |
> | Outliers | Pulled back to five robust deviations of the food. None is deleted |
> | Model | Weighted least squares, one effect per food and one per place. Noisier foods weigh less |
> | Expected size | 126 rows. Salt exists in only 5 regions |
>
> **The limits.** We ran the same test on 152 dates before the war (March 2013 to October 2025), with the hauls and diesel rise of 2026.
>
> - **Lower limit L** = estimate minus 6.2 cents. An estimate must beat 95% of those past dates before L goes above zero.
> - **Upper limit U** = estimate plus 4.9 cents (1.645 times a spread of 2.95, the largest of four ways to measure it).
> - **X, the limit we publish,** is U, but never less than 4.9. A lucky low estimate cannot make X small.
> - If the test's own error, clustered by place and by food, is larger, it replaces these numbers.
>
> **How the haul rule was chosen.** We compared six rules without looking at any price, and kept the one closest to the other balanced ones.
>
> ## 5. The checks
>
> All of them must pass for "it arrived".
>
> | Check | Passes if |
> | --- | --- |
> | Without salt; without both sugars; without rice; without soybean oil | The estimate stays above zero each time |
> | Salt by sea south of Bahia. Only two places change: Rio (300 km by truck from the port) and Campo Grande (1,400 km) | The estimate stays above zero |
> | Without each region, 16 times | The estimate stays above zero each time |
> | Dear foods (coffee, two beef cuts, milk powder, at a pretend price of R$ 5) | Their lower limit is not above zero. It is made the same way, from their own past dates: minus 3.2 cents |
> | National price moves removed | L stays above zero |
>
> - **National moves.** Freight is a bigger part of the price in far places, so a national fall in a food looks like "far places got dearer". The size is frozen at -0.134 R$/kg per 1,000 km, measured before the war.
> - **Soybean oil** has its own check because a tax changed on the first day of the "after" window. Complementary Law 224 of 2025 cut federal tax benefits by 10% from 1 April 2026. It spares the national food basket, and soybean oil is not in it.
> - **Always printed, never decisive:** the weight of each food and region, how many past dates gave as much, and the runs of 2022 and 2023.
>
> ## 6. Decision table
>
> | Result | Exact words |
> | --- | --- |
> | L above zero and every check passes | **"It arrived.** Food that travels farther got dearer by between L and U cents per kilo for each 1,000 km. The fuel for that road costs between 1.9 and 5.5." If L is above 5.5, add: "That is more than the fuel explains." |
> | L above zero, but a check fails | **"We cannot tell.** Far places got dearer, but the result fails this check: [name]. If the war arrived, it was less than X cents per kilo per 1,000 km." |
> | U below zero | **"We cannot tell.** Far places got cheaper. Diesel cannot do that, so something else moved these prices." No X |
> | Anything else | **"We cannot tell.** If it arrived, it was less than X cents per kilo per 1,000 km." If X is below 5.5, add: "Less than the full round-trip fuel cost arrived." |
>
> - "We cannot tell" always comes with this line: "A slow arrival would look like no arrival."
> - The central estimate is never published alone, and never turned into cents for one food in one city.
> - Second tests, new ideas and other windows cannot change the answer.
>
> **How often each answer comes out.** Whole rule with its checks, on the 152 dates before the war. In brackets, the 68 quiet dates since March 2017, when prices were noisier.
>
> | True effect, cents | It arrived | A check failed | Far places cheaper | Cannot tell | Cannot tell, less than the round trip |
> | --- | --- | --- | --- | --- | --- |
> | 0 | 3% (7%) | 2% (3%) | 1% (1%) | 44% (51%) | 49% (37%) |
> | 1.4, slow arrival | 5% (10%) | 1% (1%) | 0% | 64% (69%) | 29% (19%) |
> | 1.9, 30 t one way | 6% (12%) | 1% (1%) | 0% | 73% (72%) | 20% (15%) |
> | 2.7, 14 t one way | 6% (12%) | 1% (1%) | 0% | 78% (76%) | 15% (10%) |
> | 5.5, 14 t round trip | 29% (44%) | 4% (3%) | 0% | 65% (51%) | 2% (1%) |
>
> - The false alarms come in runs. With "before" ending in February, March, April or May 2024, the rule says "it arrived" although diesel moved R$ 0.08 a litre or less. Dropping any single food does not remove this, and we do not know the cause.
> - Neighbouring dates share months, so 152 dates are worth about 36 separate ones. These percentages are rough.
>
> ## 7. Three second tests
>
> They are corrected together (Holm) and cannot change the answer.
>
> | Test | Rule | Words if it passes | Words if not |
> | --- | --- | --- | --- |
> | **Later months** | Same test, September to November 2026 | "It shows later, by September to November: between L and U cents" | "Later months do not settle it: less than X cents" |
> | **Second survey** | Same months and foods, Conab shop prices, 27 capitals. No salt: only one capital had it before April | "A second survey points the same way: between L and U cents" | "A second survey does not settle it: less than X cents" |
> | **All diesel moves, 2013 to November 2026** | Same test, all dates pooled, with the two windows nine months apart (four in the main test) | "Across all diesel moves since 2013, between L and U litres per kilo per 1,000 km reached the shop" | "Across all diesel moves since 2013, less than U litres reached the shop. One way in a 14-tonne truck uses 0.024" |
>
> - **To pass:** lower limit above zero and a corrected p-value below 0.05.
> - The first two use limits made the same way as in the main test: minus 7.4 and plus 7.0 cents for later months, minus 7.4 and plus 6.3 for the second survey.
> - The second survey has no past dates of its own. Its limits come from IBGE prices without salt.
> - The third is mostly known: 13 of its 14 years are in section 1. It must always say so.
>
> **One description, not a test.** For each food, how much the shop price moved beside the cents in section 3.
> Words: "[Food] moved by A cents a kilo. The diesel to carry it is about B to C cents." It must not say that one caused the other.
>
> ## 8. What can still go wrong
>
> - **Hauls are a model.** We know what each state makes and how many people it has, not who sold to whom. Exports, imports, soybean mills and rice shipped by sea are ignored. If the hauls are wrong, the test reads too low.
> - **Salt by sea.** The Areia Branca terminal sent 725,927 tonnes by coastal ship in 2025. We do not know how much was table salt.
> - **Few foods carry the result.** In the 2022 run, salt had 31% of the weight, rice 29% and the two sugars 29%.
> - **State taxes on food in 2026 were not checked.**
> - **A local harvest that hits one food in one region** is not removed.
>
> ## 9. To run it
>
> One command, once, from any folder:
>
> ```
> ~/Downloads/tokens4humanity/guerra-ao-prato/scripts/plano/.venv/bin/python -I ~/Downloads/tokens4humanity/guerra-ao-prato/scripts/teste-final/teste.py GUERRA
> ```
>
> - It stops if this plan, the code or any input differs from its hash, or if a result already exists.
> - It saves the output in `dados/resultado-guerra.txt` and prints its SHA-256.
> - We rehearsed it on a copy with 2024 prices relabelled as 2026. The rehearsal found one bug, now fixed. **The real run has not been made.**
> - Python 3.12.13, numpy 2.6.0, openpyxl 3.1.5.
> - Any later change goes in a list called "changed after the plan", with the reason.
>
> | File | SHA-256 |
> | --- | --- |
> | `scripts/teste-final/teste.py` | `75d0b6d0afc1090e28c0c85682c33042c74af9e9522c347aa3716944a9be4e09` |
> | `scripts/teste-final/projeto.json` | `2e6af5c8579261bc740f085762a7dc46ff68e58949b4a200b65b0470db4f3dd9` |
> | `scripts/teste-final/requirements.txt` | `01f549b462d6dbbfe991acaec4a3231557e2f1ed82f78f56395bf69ef8e0c5e9` |
> | `scripts/preparo/00_baixar.sh` | `3a6a50b585991ef248e4714de2bdba1662e2515ecffe1e8519ff2cd6d22be003` |
> | `scripts/preparo/01_rotas.py` | `42f82ae6d079a2aad5c0834eb71a0b1bdf220f8a4d5e88c3c093b1cb62f99caa` |
> | `scripts/preparo/02_tabelas.py` | `3d9adbc74e5e579c85c3a80929df967e818870f83fe19637c83f13ead53bc4f4` |
> | `scripts/preparo/03_desenho.py` | `4aa6f075c0aa36a25838e0e8b7fd5b01833feeded56dd0a4b1711f63db818439` |
> | `scripts/preparo/05_elos.py` | `70a3d96b391ba32798c7f1e0d2bb20bbc0dbd2318bb79a3ecfa0fcbf50c40bfc` |
> | `dados/SHA256SUMS` | `280bab626ecd2d18ed228f1e3df09d7a711a2ac3e480b0f902f3525fdb4d4bfb` |
>
> ## 10. Input files
>
> All downloaded with certificate checks on. Times are UTC. `dados/SHA256SUMS` has the hash of all 56 files: these, the tables made from them, and the laws and studies cited.
>
> ```
> dados/final-ibge-precos/2012-2019.json
>   2026-12-31T15:35:07Z  sha256 0502bbfc76509c3c0ca201122a52cfeb7b93b96c268998052a26f4598500ab66
>   https://servicodados.ibge.gov.br/api/v3/agregados/1419/periodos/201201-201912/variaveis/63?localidades=N6[all]|N7[all]&classificacao=315[7173,7220,7221,7385,12393,12397,107617,107618,7287,7392,7293,7300,7359]
> dados/final-ibge-precos/2020-2026-02.json
>   2026-12-31T15:35:09Z  sha256 6e3056efa472ae2beda3c1dbc0f3f5b1978bb50974e595e6f12502fe8a166a13
>   https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/202001-202602/variaveis/63?localidades=N6[all]|N7[all]&classificacao=315[7173,7220,7221,7385,12393,12397,107617,107618,7287,7392,7293,7300,7359]
> dados/final-ibge-precos/depois-de-2026-02.json
>   2026-12-31T15:35:12Z  sha256 326a450794bed946a93339afac6a2500c0d026ce7b8e6f7c84bf1c13d4a135c6
>   https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/202603-202611/variaveis/63?localidades=N6[all]|N7[all]&classificacao=315[7173,7220,7221,7385,12393,12397,107617,107618,7287,7392,7293,7300,7359]
> dados/final-ibge-producao/arroz.json
>   2026-12-31T15:35:07Z  sha256 bbf820c3af3617dbc9966f91b58d779d99881c6e4e0441c64f0c9670108cba9a
>   https://servicodados.ibge.gov.br/api/v3/agregados/1612/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=81[2692]
> dados/final-ibge-producao/boi.json
>   2026-12-31T15:35:14Z  sha256 9813075353fbacb847ee7ececc5393944afbe2de6b406e3deb00944997fb78fc
>   https://servicodados.ibge.gov.br/api/v3/agregados/3939/periodos/2024/variaveis/105?localidades=N6[all]&classificacao=79[2670]
> dados/final-ibge-producao/cafe.json
>   2026-12-31T15:35:14Z  sha256 217e5ba1c05b13fad5a749579c85d7d249c9f9e70eeec6c5644d9f75df7f5902
>   https://servicodados.ibge.gov.br/api/v3/agregados/1613/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=82[2723]
> dados/final-ibge-producao/cana.json
>   2026-12-31T15:35:10Z  sha256 3b3e79d7fee8c6fa3924116350cddac50bcec0bb22147158ccfb0c4e783a1885
>   https://servicodados.ibge.gov.br/api/v3/agregados/1612/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=81[2696]
> dados/final-ibge-producao/frango.json
>   2026-12-31T15:35:10Z  sha256 c2a61ba4f2e0b9e10e10de3be15f36fe24edc478f61013ad245b638d405b7cd2
>   https://servicodados.ibge.gov.br/api/v3/agregados/3939/periodos/2024/variaveis/105?localidades=N6[all]&classificacao=79[32796]
> dados/final-ibge-producao/leite.json
>   2026-12-31T15:35:07Z  sha256 2216b151dfdf76479b06eeb0ca28bf561dfd6cd59d2542b9de2bd2bfe16a75b7
>   https://servicodados.ibge.gov.br/api/v3/agregados/74/periodos/2024/variaveis/106?localidades=N6[all]&classificacao=80[2682]
> dados/final-ibge-producao/populacao.json
>   2026-12-31T15:35:14Z  sha256 c1fbe5cad5c7ae18f61c2bd41130ff501e225b858ca6d84605aeb8063557a021
>   https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/2025/variaveis/9324?localidades=N3[all]
> dados/final-ibge-producao/porco.json
>   2026-12-31T15:35:12Z  sha256 45b9ec19ad1133dcdff93c2f2bfcaa8832cc9ba8146d805f711e91ab3317facf
>   https://servicodados.ibge.gov.br/api/v3/agregados/3939/periodos/2024/variaveis/105?localidades=N6[all]&classificacao=79[32794]
> dados/final-ibge-producao/soja.json
>   2026-12-31T15:35:12Z  sha256 df24fbd4fbfe71e0d2b8a0e983199e3f2d2f721e4797bc83de7fe5459bbd4bd4
>   https://servicodados.ibge.gov.br/api/v3/agregados/1612/periodos/2024/variaveis/214?localidades=N6[all]&classificacao=81[2713]
> dados/final-anp-brasil/semanal-brasil-desde-2013.xlsx
>   2026-12-31T15:35:08Z  sha256 0648adfc0a4ce63f76ea66093c00cf30883be61d3d59bd424ed5034c917a80ab
>   https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/shlp/semanal/semanal-brasil-desde-2013.xlsx
> dados/final-anp-estados/semanal-estados-desde-2013.xlsx
>   2026-12-31T15:35:39Z  sha256 e90b501f4066e1f9eaa4799920dec53d36d389961803f41d14dafb02ea2cbd73
>   https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/shlp/semanal/semanal-estados-desde-2013.xlsx
> dados/final-conab-varejo/2025-12-30-PrecosMensalMunicipio.txt.gz
>   2025-12-30T20:19:50Z  sha256 795b65c646d11a1db8d39b00c086bb38d3539ceb83a509bf3b88d3614cbf43b3
>   https://web.archive.org/web/20251230201950id_/https://portaldeinformacoes.conab.gov.br/downloads/arquivos/PrecosMensalMunicipio.txt (SHA-1 matches the archive's own index)
> dados/final-conab-varejo/2026-12-31-PrecosMensalMunicipio.txt
>   2026-12-31T13:03:01Z  sha256 6b3ecf2a3944aba067f06316e0bcdce97b06e76c4d31910af7ea2aa150491885
>   https://portaldeinformacoes.conab.gov.br/downloads/arquivos/PrecosMensalMunicipio.txt (copied from fontes/economy/conab; the server says it was last changed on 30 December 2026, 12:00 UTC)
> dados/final-municipios/municipios.csv
>   2026-12-31T14:50:01Z  sha256 22bd03d004361329f69ddfa3f6c99cd53012aa53972a172e10b141288ad0b1fe
>   https://raw.githubusercontent.com/kelvins/municipios-brasileiros/main/csv/municipios.csv (downloaded again today: same file)
> dados/final-portwatch/ormuz-mensal.json
>   2026-12-31T15:36:06Z  sha256 5435dd15e93dfd0507cab0b992b5fbe810c34983a526d6d592143349ddb53039
>   https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query?where=portname%3d%27Strait+of+Hormuz%27&outStatistics=%5b%7b%22statisticType%22%3a%22avg%22%2c%22onStatisticField%22%3a%22n_total%22%2c%22outStatisticFieldName%22%3a%22m%22%7d%2c%7b%22statisticType%22%3a%22avg%22%2c%22onStatisticField%22%3a%22n_tanker%22%2c%22outStatisticFieldName%22%3a%22tk%22%7d%2c%7b%22statisticType%22%3a%22count%22%2c%22onStatisticField%22%3a%22n_total%22%2c%22outStatisticFieldName%22%3a%22n%22%7d%5d&groupByFieldsForStatistics=year%2cmonth&orderByFields=year%2cmonth&f=json
> dados/final-banco-mundial/CMO-Historical-Data-Monthly.xlsx
>   2026-12-31T15:36:07Z  sha256 d7a0549513bec7dc4e3d86973f9ff723082cfd045b2c4a3283b6a4088ecc4e14
>   https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx
> dados/final-comexstat/ureia.json
>   2026-12-31T15:36:10Z  sha256 bd6e92675070155a1cbb6a1b693a9ea6ba87d09b03c64ac37b9477d1fa72ebf1
>   POST https://api-comexstat.mdic.gov.br/general?language=pt with the body in dados/final-comexstat/pedido.json
> dados/final-estradas/osrm_000.json
>   2026-12-31T15:37:21Z  sha256 32f10db55e43f3f6580ed8728d14790af9ab086d907d41ebf28ec9dadcfbde0d
>   https://router.project-osrm.org/table/v1/driving/... (whole address in dados/final-estradas/osrm_000.url)
> dados/final-estradas/osrm_060.json
>   2026-12-31T15:37:24Z  sha256 db251f896d1b13e6325cf5a333b83321d6e06b2572acfee56e3bc0003d461a9b
>   https://router.project-osrm.org/table/v1/driving/... (whole address in dados/final-estradas/osrm_060.url)
> dados/final-estradas/osrm_120.json
>   2026-12-31T15:37:27Z  sha256 70d50bb952c8ecb5170a32386d5155be9ce1ff58226c8c28b02133900d680b6a
>   https://router.project-osrm.org/table/v1/driving/... (whole address in dados/final-estradas/osrm_120.url)
> dados/final-estradas/osrm_180.json
>   2026-12-31T15:37:30Z  sha256 b1359dc675eecb687aa7e4a555246abaf78dd5087feb106b143b002ac87b7dcf
>   https://router.project-osrm.org/table/v1/driving/... (whole address in dados/final-estradas/osrm_180.url)
> ```
>
> - **Comex Stat:** the bulk file on `balanca.economia.gov.br` was not used, because that server's certificate expired on 3 October 2026. The official API has a valid one and gives the same numbers.
> - **Licences:** IBGE and ANP are public data. Conab allows nonprofit use with credit, so its prices stay out of the repository. OpenStreetMap roads need credit (ODbL). The municipality table is MIT. Read the PortWatch and World Bank terms before publishing their numbers.
>
> ## 11. Answers to the critique
>
> | Point | Answer |
> | --- | --- |
> | "It did not arrive" measures luck | **Accepted.** Deleted. X also has a minimum now, so luck cannot shrink it |
> | Nearest supplier cannot feed everyone | **Accepted, done differently.** Balanced flows on real roads, not straight lines times 1.3 |
> | Conab does not belong in the main test | **Accepted.** IBGE alone. Conab is a second test |
> | Do not subtract earlier years | **Accepted** |
> | Error of 2.1 or 2.5 cents; sees 5.3 | **Rejected.** Both used a salt price of R$ 3.50 that came from São Paulo alone. The median of 16 capitals was R$ 2.08 in August 2025, and salt is dearer far from Mossoró. With prices that follow distance the spread is 2.95 |
> | One-sided 5% | **Accepted, made stricter.** The usual formula gave 7% false alarms on past dates, and 12% on the quiet ones since 2017. The lower limit now comes from the past dates themselves |
> | Show the odds for four sizes and both trucks | **Accepted** |
> | National moves leak into the result | **Accepted, one change.** Measured again with the new hauls. Applied in one direction only, because the sign is known |
> | Never publish the centre alone | **Accepted** |
> | Add "without sugar"; show the weights | **Accepted.** "Without rice" added too, because rice weighs as much |
> | Use the diesel rise of each state | **Accepted** |
> | Food tax law of April 2026 | **Accepted,** with a run without soybean oil. The run without Manaus, Boa Vista and Macapá was dropped: IBGE has no prices there |
> | Two studies misquoted | **Accepted.** The 5% to 7% and the "up to five weeks" are gone |
> | Choices left open, files without hash | **Accepted.** The wholesale and freight results were dropped |
> | Two headlines seen by accident | **Accepted.** In section 1 |
>
> ## 12. Tested, read, assumed
>
> - **Tested here:** sections 1 to 3 except the laws and studies, the limits, the odds and the rehearsal. On six past dates our code and the critique's code gave the same estimate to three decimals five times, and differed by 0.03 cents once.
> - **Read, not tested:** the laws, the studies, the freight notice, the salt terminal tables, and the wholesale result of plan v1.
> - **Assumed:** truck loads, hauls, and that a shop pays the diesel of the state it is in and the state the food left.

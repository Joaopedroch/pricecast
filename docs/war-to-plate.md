# Did the war at Hormuz reach food prices in Brazil?

**It reached the diesel pump in about a week. Whether it reached the plate, we cannot tell.**
The war began on 28 February 2026, when the United States and Israel attacked Iran.
Until then, about a fifth of the world's oil left the Persian Gulf through the Strait of Hormuz ([Brookings](https://www.brookings.edu/articles/from-chokepoint-to-crisis-the-strait-of-hormuz-and-global-oil-markets/)).
On 1 March only 20 ships crossed it, fewer than on any of the 365 days before.
In the pump survey of the next week, diesel in Brazil left its normal range.
If the shock reached food in the shop, it was less than 7.9 cents per kilo for each 1,000 km of road by April to June 2026.
A slow arrival would look like no arrival.

"Cents" are centavos, hundredths of a Brazilian real.
**No person has checked these results yet.**

<a href="war-to-plate.html"><picture><source media="(max-width: 600px)" srcset="../assets/war-to-plate-phone.png"><img src="../assets/war-to-plate.png" width="100%" alt="Five lanes on one time line, December 2025 to December 2026. Ships leave their normal range on 1 March, oil and fertilizer in March, and diesel one week after the ships. Food has no line, only two hatched boxes with a question mark. &quot;Nothing arrived&quot; and &quot;all the fuel cost arrived&quot; are inside both."></picture></a>

[war-to-plate.html](war-to-plate.html) is the same picture with a needle to drag through the year.
GitHub shows only the source of an HTML page.
Download the file and open it in a browser.
It works offline and on a phone.

## The chain

| Step | Left its normal range | After the ships | Size |
| --- | --- | --- | --- |
| Ships through Hormuz | 1 March 2026 | Start | 78.2 a day in February, 3.2 in March, still 3.0 in December, to the 27th |
| Oil, Brent | March 2026 | Same month | US$ 71 a barrel in February, 104 in March, 120 in April, 125 in October |
| Diesel S10 at the pump, Brazil | Week of 8 March | About one week | R$ 6.15 a litre, then 6.89, and 7.58 at the peak (weeks of 29 March and 5 April) |
| Fertilizer (urea) bought by Brazil | March 2026 | Same month | US$ 407 a tonne in February, 492 in March, 586 in June. Normal again in July (418) |
| Truck freight | Not tested | Unknown | We used no freight price actually paid |
| Food in the shop | **We cannot tell** | Unknown | April to June: between -3.1 and +7.9 cents per kilo for each 1,000 km |

- A step left its range in the first week or month outside the lowest and highest values of the 52 weeks or 12 months before, if the next two stayed outside on the same side.
- That the war moved oil, diesel and fertilizer is our reading of the dates and sizes. No test here proves it.
- Oil and fertilizer are monthly averages, so we cannot say which day they moved.
- Ships that turn off their signal are not counted.
- The rise at the pump in that one week, 12.0%, is the second largest since 2013. The largest, 14.2%, was in the week of 13 March 2022.
- The government tried to soften the rise. It offered producers and importers R$ 0.32 a litre from 12 March, if they sold at or below a set price ([Decree 12,878](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/decreto/d12878.htm)). From April it offered importers up to R$ 1.20 more, with the same kind of condition ([Decree 12,930](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/decreto/d12930.htm)). We did not check how much was paid.
- The first four steps were known before the plan was written.

## How we looked for it on the plate

If dearer diesel reaches the shop, food that travels farther should rise more than food that travels less.
We compared 9 foods in 16 regions, 126 pairs of a food and a region, from December-February to April-June.
Diesel rose R$ 1.15 a litre between the two.

To carry one kilo 1,000 km, the extra fuel costs from 1.9 cents (a 30-tonne truck, one way) to 5.5 cents (a 14-tonne truck that comes back empty).
A kilo of rice costs R$ 4.45, and the extra diesel to carry it is 3 to 9 cents.
Ordinary price moves are far bigger than that.

### The plan

[The plan](war-to-plate-plan.md) fixed the foods, the months, the limits, the checks and the words of each possible answer.
It was frozen on 31 December 2026 at 15:55:28 UTC.
By their own account, its authors had seen no Brazilian food price after February 2026.
But the prices for March to November 2026 were already on disk 20 minutes before the freeze.
A script had put them in a table and printed only the number of rows.
Other agents, on another question, had opened files with 2026 food prices.
Section 1 of the plan says who had seen what, including two headlines about rice seen by accident.

This command gives its hash, `4faa1f1704175d05283ec82c370c726fc5948eeb7105862604d2b93ace2a91fd`:

```sh
sed -nE 's/^> ?//p' docs/war-to-plate-plan.md | shasum -a 256
```

The plan was not published in advance, so you have only our word for the time.

The official run was at 16:11 UTC.
It came after two separate analyses had already run the same frozen code, so it confirms the arithmetic and is not a blind test.
All three runs give the same numbers.
The two analyses read the frozen code first, so their agreement is weaker than it looks.

## Result

The words fixed by the plan for this result: "We cannot tell. If it arrived, it was less than 7.9 cents per kilo per 1,000 km."

| Test | Range, cents per kilo per 1,000 km | Result |
| --- | --- | --- |
| **Main test, April to June 2026** | -3.1 to +7.9 | We cannot tell |

Each end of the range is a one-sided 95% limit, made from 152 dates before the war ([section 4 of the plan](war-to-plate-plan.md)).
For the lower end to pass zero, the estimate must beat 95% of those dates.
The upper end adds 1.645 times the widest spread we measured on them, 2.95 cents.
Both ends hold only if our model of who supplies whom is right.

Zero, for nothing arrived, is inside the range.
So is the cost of all the extra fuel, 1.9 to 5.5.
We do not publish the centre of the range, because 15 of 152 dates before the war gave as much or more with no war.

[The whole output](experiments/war-to-plate/dados/resultado-guerra.txt) has the SHA-256 `d54bb39ac1b94cd4e1cc9e5a2d0267a900d68cb0d55879aa7af5771db8955a74`.

### Two checks failed

All checks had to pass before we could say "it arrived".
Two did not:

- **Salt by sea.** Some salt goes to the south of Brazil by ship, not by truck. With salt moved to the sea, the estimate falls below zero.
- **National price moves.** Freight is a bigger part of the price in far places, so a national fall in a food can look like far places getting dearer. With the national price moves taken out, the lower limit is -3.2.

The estimate stayed above zero without salt, without both sugars, without rice, without soybean oil and without each of the 16 regions.

## What the test could and could not see

We ran the whole rule on 152 dates before the war and added an effect of a known size.
This is how often it said "it arrived":

| True effect, cents per kilo per 1,000 km | All 152 dates | The 68 quiet dates since March 2017 |
| --- | ---: | ---: |
| 0 | 3% | 7% |
| 1.4, a slow arrival | 5% | 10% |
| 1.9, 30-tonne truck one way | 6% | 12% |
| 2.7, 14-tonne truck one way | 6% | 12% |
| 5.5, 14-tonne truck, empty return | 29% | 44% |

- **Even if all the fuel had arrived, the round trip included, the test would have said so only 29 times in 100, over all 152 dates.**
- Quiet dates are those when diesel moved little. Prices were noisier after 2017, and the test says "it arrived" more often there, also with no effect at all.
- It sees an effect 8 times in 10 only from about 8.6 cents up. No fuel cost in the table is that large.
- So "we cannot tell" was the most likely answer from the start, and the plan said it.
- "It did not arrive" was not a possible answer. The test is not sharp enough to say it.
- Neighbouring dates share months, so the 152 dates are worth about 36 separate ones. These percentages are rough.

## Second tests

They cannot change the answer.
The p-values are corrected together (Holm), and the results use the words fixed by the plan.

| Test | Range | Corrected p | Result |
| --- | --- | ---: | --- |
| Later months, September to November | -4.4 to +10.7 cents | 0.392 | Later months do not settle it: less than 10.7 cents |
| Second survey, Conab, 27 capitals, no salt | +1.6 to +16.4 cents | 0.098 | A second survey does not settle it: less than 16.4 cents |
| All diesel moves, 2013 to November 2026 | -0.0073 to +0.0189 litres | 0.392 | Across all diesel moves since 2013, less than 0.0189 litres reached the shop. One way in a 14-tonne truck uses 0.024 |

- The range of the second survey starts above zero, but its corrected p-value is above the 0.05 of the plan. It is not a near-arrival. See the next section.
- For the third test, 13 of its 14 years were already known when the plan was written. Its unit is litres of diesel per kilo for each 1,000 km.

### What the nine foods did

This is a description.
It does not say what moved a price.

| Food | Price moved, December-February to April-June | Extra diesel to carry it |
| --- | --- | --- |
| Long-life milk | +100 cents (+17.3%) | 1 to 4 cents |
| Salt | +7 (+2.6%) | 4 to 13 |
| Rice | +5 (+1.2%) | 3 to 9 |
| Crystal sugar | -19 (-5.3%) | 2 to 6 |
| Refined sugar | -20 (-4.6%) | 2 to 6 |
| Whole chicken | -24 (-1.8%) | 3 to 7 |
| Chicken parts | -40 (-2.9%) | 3 to 7 |
| Soybean oil | -43 (-4.6%) | 2 to 7 |
| Pork | -61 (-2.7%) | 3 to 7 |

Six of the nine fell.
Groceries as a whole did not, as the last row of the next table shows.

## Exploration, after seeing the result

**Everything in this section was done after the answer was known.
Read it as leads, not as tests.**
Its code and its extra downloads are not in this repository, so you cannot repeat it from here.

| Question | What we saw |
| --- | --- |
| Take out one food and one region together, 144 runs | None would have said "it arrived" |
| Without rice, the heaviest food | -1.5 to +9.1 |
| Without Aracaju, the heaviest region | -5.7 to +8.1 |
| 11 other date windows | 10 say "we cannot tell". One, a whole year before against eight months after, gives +0.6 to +12.4. In that window far food was already gaining on near food during 2025, with diesel falling, so it picks up something older than the war |
| The same months in 2014 to 2025 | One year of 12, 2024, was higher, with diesel almost flat. The harvest season alone does not explain the result and is not ruled out |
| Five other rules for who supplies whom | Upper limit from 7.0 to 8.4. With the crudest one, nearest state only, 14.1 |
| Two other prices per kilo | Upper limit of 5.7 and 7.0 |
| From mid-2025 to the war | Far food was gaining on near food. We do not know why |
| Do the two price surveys agree on which places rose more? | Barely: a correlation of 0.21 |
| Second survey without one state | Without Roraima the range starts at -1.9. Without Paraíba, at -1.5 |
| The larger diesel rise of 2021-2022, R$ 3.46 | -7.8 to +11.7, against 5.8 to 16.5 of fuel. The test cannot tell there either |
| Did groceries get dearer? | Yes, as a whole. Food at home rose 4.8% from December-February to April-June. The usual rise is 3.4% (middle of 2013 to 2025), and 2 of those 13 years rose more. Milk, tomatoes, potatoes, onions and carrots made about 3.1 of the 4.8 points. Our nine foods are 19% of that basket, with no fresh vegetable. Milk did not follow the road: it rose 18.9% in the nearer half of the places and 16.3% in the farther half |

## Limits

- **This is neither proof of an arrival nor proof of none.** The limit is per kilo and per 1,000 km, for nine foods in one survey. It is not what a family paid.
- **Who supplies whom is a model.** We know what each state makes and how many people it has, not who sold to whom. If the model is wrong, the true limit is probably higher.
- **Few foods carry the result.** Rice has 31% of the weight, crystal sugar 27%, salt 26% and refined sugar 7%.
- **How table salt travels decides the sign of the estimate.** We do not know how much goes by sea.
- **No freight price actually paid was tested.** Conab publishes one by route, mostly for grain.
- **State taxes on food in 2026 were not checked.**
- **Fertilizer has no test.** A smaller harvest would only show in 2027.

## Repeat it

It needs macOS or Linux, Python 3.12, curl and two packages.

```sh
pip install numpy==2.6.0 openpyxl==3.1.5
python tools/war_to_plate.py fetch
python tools/war_to_plate.py test
python tools/war_to_plate.py limits
python tools/war_to_plate.py series
```

- `fetch` downloads about 25 MB from the addresses in the plan into `prices/`, which Git ignores.
- `test` rebuilds the tables with the frozen scripts, names every file that differs from its frozen hash, and runs the frozen test. Only the check of the 56 hashes is replaced, because it also asks for the laws and studies the plan cites.
- `limits` computes the frozen limits and the table of odds again, from prices before the war. It takes a minute or two.
- `series` computes the numbers of the picture again and compares them with [war-to-plate.json](war-to-plate.json).
- A second download on 31 December 2026 gave the same 34 files and the same numbers.
- **Conab keeps only the last 12 months.** From January 2027 its file starts to lose the months before the war, and we may not publish our copy. The second survey and the base prices then need a copy saved earlier. The IBGE prices do not expire.

`python tools/war_page.py` writes the page from [war-to-plate.json](war-to-plate.json), and `--images` takes the pictures.
It needs no packages without `--images`.

[The frozen scripts](experiments/war-to-plate/README.md) are kept byte for byte.
Nothing in the test changed after the plan.
The picture uses weekly means of ships where the plan used months, and a urea price for December 2025 that was missing from the first download.
Neither changes a date in the chain.

## Sources

All files were read on 31 December 2026.
The numbers in [war-to-plate.json](war-to-plate.json) keep the terms of their sources, not this project's Apache 2.0 license.
ANP lists weekly fuel prices in its June 2024 to June 2026 open data plan (page 22). We credit ANP and link to the survey below. Check the terms before reusing the series commercially.

| Data | Terms | In this repository |
| --- | --- | --- |
| Ships: International Monetary Fund, [PortWatch](https://portwatch.imf.org/), Daily Chokepoints Data | PortWatch points to the [IMF terms](https://www.imf.org/en/About/copyright-and-terms). Statistical data may be copied, adapted and shared with credit, and changes must be stated. Commercial reuse needs permission. The page does not name PortWatch | 56 weekly means and 3 monthly means that we computed, and one daily count (1 March) |
| Oil: World Bank, [Commodity Price Data](https://www.worldbank.org/en/research/commodity-markets) | [CC BY 4.0 by default](https://datacatalog.worldbank.org/public-licenses). We found no other label on this dataset | 12 monthly prices |
| Diesel: [ANP](https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/serie-historica-do-levantamento-de-precos), weekly fuel price survey | [Its portal](https://www.gov.br/anp/pt-br/acesso-a-informacao/termos-de-uso-privacidade-e-seguranca-1) allows nonprofit reproduction with a clear credit. The site's footer says CC BY-ND 3.0. [Decree 8,777 of 2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), article 4: data published by the federal government is free to use | 56 weekly national prices, copied. No state price. [An earlier study here](fuel-tax-pass-through.md#sources) left the ANP prices out |
| Fertilizer: [Comex Stat](https://comexstat.mdic.gov.br/), product code 31021010 | The [MDIC FAQ, questions 25 and 26](https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/perguntas-frequentes-faq/) permits calculations and redistribution of trade data, including commercial use, with source credit. The footer applies to portal content. | 12 monthly prices that we computed. No file |
| Food prices, harvests, herds and population: [IBGE](https://sidra.ibge.gov.br/tabela/7060) | Decree 8,777 of 2016, article 4. IBGE's own terms page did not load | No price. Only the results of the test |
| Shop price levels: [Conab](https://portaldeinformacoes.conab.gov.br/) | Nonprofit use with credit, [as in our earlier study](conab-prices.md#terms) | No price file. Only an average per food |
| Road distances: © OpenStreetMap contributors, through the public [OSRM](https://project-osrm.org/) server | [ODbL](https://www.openstreetmap.org/copyright) | None. Only averages |
| Town coordinates: [municipios-brasileiros](https://github.com/kelvins/municipios-brasileiros) | MIT | None |

The exchange rate (Banco Central do Brasil), the laws and the studies used are listed in [the plan](war-to-plate-plan.md) or were only part of the exploration.

# When a state raises its sales tax, how much reaches the shelf?

From 2023 to 2025, 11 of the 16 areas in Brazil's consumer price index saw their state raise the standard rate of ICMS, the state sales tax. Five did not. That is close to an experiment: the same biscuit, in the same month, with and without a tax rise.

**The study failed a check we set in advance, so we cannot tell how much of the tax increase reached shoppers.** Our model estimated that packaged grocery prices rose by a third of the full increase over four months (0.33, with a 95% range of 0.05 to 0.61). But it also found a change in prices for services we expected to be unaffected (−0.13, with a range of −0.22 to −0.03). Other factors may have moved prices in both groups.

So there is a second test, with the answer still unknown. [Article 41 of the state tax code](https://aacpdappls.net.ms.gov.br/appls/legislacao/secoge/govato.nsf/1b758e65922af3e904256b220050342a/037448c46af3acaf04256d410048094b) raises the standard rate in Mato Grosso do Sul from 17% to 19% on 11 March 2027. [The forecast is on record below](#the-forecast-on-record).

## Run it

```sh
pip install "numpy>=2.0"
python tools/icms_pass_through.py fetch
python tools/icms_pass_through.py report
python tools/icms_pass_through.py check
```

The first command saves about 764 KB from IBGE. Each of the others takes less than a minute.

## Results

| Share of the tax rise | Items | Prices | Four months | 95% range | By chance | Three months before | 95% range |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Packaged groceries | 56 | 28,379 | 0.33 | 0.05 to 0.61 | 0.001 | -0.14 | -0.33 to 0.05 |
| Basic foods | 103 | 45,725 | 0.11 | -0.26 to 0.47 | 0.686 | -0.20 | -0.66 to 0.26 |
| Services without ICMS | 41 | 27,435 | -0.13 | -0.22 to -0.03 | 0.030 | -0.06 | -0.19 to 0.08 |

Read the first row like this: a rise from 18% to 20% would lift a price by 2.5% if all of it were passed on. Packaged groceries rose 0.33 of that, about 0.8%, more than in the other areas. "By chance" is how often shuffled tax histories gave a result at least as large.

| Month (0 is when the tax starts) | -3 | -2 | -1 | +0 | +1 | +2 | +3 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Packaged groceries | -0.06 | -0.09 | +0.01 | +0.07 | +0.07 | +0.18 | +0.01 |
| Basic foods | -0.07 | -0.16 | +0.03 | -0.02 | -0.08 | +0.13 | +0.07 |
| Services without ICMS | -0.02 | +0.00 | -0.04 | -0.02 | -0.04 | -0.04 | -0.03 |

For basic foods the range is too wide to say anything.

### Trying to break it

| Packaged groceries | Four months | 95% range |
| --- | --- | --- |
| As planned | 0.33 | 0.05 to 0.61 |
| Items weighted by their share in the index | 0.27 | -0.04 to 0.58 |
| Without monthly moves above 20% | 0.33 | 0.05 to 0.61 |
| Without Sergipe | 0.33 | |
| Only states whose rises were all in 2023 | 0.40 | |
| Only states whose rises were all in 2024 | 0.16 | |

- **Weighted by what people buy, the range includes zero.**
- **The 2024 rises show half of the effect.** The rows by year keep the states that never changed as the comparison. They have no range, because few states are left.
- **No single state carries it.** Leaving one out gives 0.26 (Maranhão) to 0.42 (Pernambuco).
- **The services move is not one state or one sector.** It stays between -0.10 and -0.14 whichever state is left out, and it is about the same with and without schools. We looked at this after seeing the result, and we do not know the reason.

## The forecast on record

[forecasts/icms-campo-grande.csv](../forecasts/icms-campo-grande.csv) was made on 30 December 2026, with prices up to November. It says how much more packaged groceries rise in Campo Grande than in the other areas from March to June 2027, on top of the usual difference.

| | Extra rise, March to June 2027 |
| --- | --- |
| **Forecast** | **0.80%** (95% range: -0.71% to 2.31%) |
| If nothing is passed on | 0% |
| If all of it is passed on | 2.44% |

The new law [keeps the existing discounts](https://acritica.net/economia/icms-19-lei-6666-ms-11-marco-2027-impacto-preco/) for basic foods and meat, so this forecast covers packaged groceries only.

One city is a noisy test. The range includes zero, so a small rise will not prove the effect. A rise above 2.31% or a fall below -0.71% would say the estimate is wrong for Campo Grande.

CBS, a new federal tax, is [due to replace PIS and Cofins on 1 March 2027](https://o-tributo.com/cbs-adiada-1-marco-2027-acordo-stf-adi-8053), under a Supreme Court decision that the full court could still change. It is the same in every state, so most of its effect should cancel out. If its effect differs by state, it will be mixed into this result.

Do not edit that file. IBGE should publish June 2027 in July:

```sh
python tools/icms_pass_through.py fetch --folder prices/ipca-2027 --last 202706
python tools/icms_pass_through.py score --folder prices/ipca-2027
```

If another of the 16 areas changes its rate in those months, leave it out with `--leave-out` and say so.

## Limits

- **We used the standard rate, not the rate of each product.** States give discounts and special rules to many foods, and we found no single table of them. A product that did not get the full rise pulls the number down. Read 0.33 as what a rise in the standard rate does to these prices. It does not mean that shops absorbed the other two thirds.
- **The states chose to raise the tax.** If they were places where prices were about to move differently, the comparison is off. The three months before show no clear sign of it, with a wide range.
- **There are 16 areas, not 28,379 independent prices.** The ranges come from leaving out whole areas.
- **Four months may be short.** A slower effect is not counted.
- **Services may react to the tax too.** They use taxed goods, and shoppers may spend less on them. That would make them a poor placebo. We did not test it.

## Earlier work

[Canêdo-Pinheiro and co-authors](https://direitosp.fgv.br/sites/default/files/2025-11/paginasdeconjunturaeconomicabaixa202503repassedos22-24.pdf) followed the rates of 79 foods in four states from 1994 to 2021. They found that one point of ICMS moves prices by about 0.13% over four months, also far from full. Our estimate is about 0.4% per point, for other products, years and states, with a range that starts near 0.06%.

## Tax rises used

| State | Area in the index | Start | From | To |
| --- | --- | --- | --- | --- |
| Paraná | Curitiba | 13 March 2023 | 18% | 19% |
| Pará | Belém | 16 March 2023 | 17% | 19% |
| Bahia | Salvador | 22 March 2023 | 18% | 19% |
| Acre | Rio Branco | 1 April 2023 | 17% | 19% |
| Maranhão | São Luís | 1 April 2023 | 18% | 20% |
| Sergipe | Aracaju | 1 April 2023 | 18% | 19% |
| Ceará | Fortaleza | 1 January 2024 | 18% | 20% |
| Pernambuco | Recife | 1 January 2024 | 18% | 20.5% |
| Federal District | Brasília | 21 January 2024 | 18% | 20% |
| Bahia | Salvador | 7 February 2024 | 19% | 20.5% |
| Maranhão | São Luís | 19 February 2024 | 20% | 22% |
| Paraná | Curitiba | 18 March 2024 | 19% | 19.5% |
| Rio de Janeiro | Rio de Janeiro | 20 March 2024 | 20% | 22% |
| Goiás | Goiânia | 1 April 2024 | 17% | 19% |
| Maranhão | São Luís | 23 February 2025 | 22% | 23% |

Rio de Janeiro’s rates include two percentage points for the state poverty fund. Five states kept the same standard rate throughout the study period. The comparison group consists of São Paulo, Minas Gerais, Espírito Santo, Rio Grande do Sul and Mato Grosso do Sul.

Sources: [Sovos](https://sovos.com/pt-br/blog/tributos/12-estados-aumentam-a-aliquota-do-icms-em-2023/) for 2023, the Minas Gerais industry federation ([FIEMG](https://www.fiemg.com.br/wp-content/uploads/2024/01/IE-08-Aumento-do-ICMS.pdf)) for 2024 and [Barbieri Advogados](https://barbieriadvogados.com/tabela-icms-2026) for 2025, for the states without a change, for Sergipe's 19% and for Mato Grosso do Sul in 2027. They cite the laws. We compared these lists with each other and did not read each law in its official gazette.

Prices: [IPCA, table 7060](https://sidra.ibge.gov.br/tabela/7060), by IBGE. They are not included here.

## The plan, written before looking at any result

The text below was [committed](https://github.com/Tokens4Humanity/pricecast/blob/02f3082aebf4b55cc4fe3a3e5dcf0764c2b5dc05/docs/icms-pass-through.md) before the first estimate and has not been changed.

Written on 30 December 2026. The rate table was built first. The price file had been downloaded, and only its list of items, areas and months had been read.

**Question.** From 2023 to 2025, 11 of the 16 areas in Brazil's consumer price index (IPCA) saw their state raise the standard ICMS rate. Five did not. When the tax goes up, how much of it reaches packaged groceries within four months?

**Dose.** ICMS is charged inside the price. A move from rate `a` to rate `b`, passed on in full, raises the price by `ln((1 - a) / (1 - b))`. From 18% to 20% that is 2.5%. The effect is reported as a share of that number: 1 is full pass-through and 0 is none.

**Comparison.** The monthly change of one item in one area against the same item in the same month in the other areas, with one average per area. National shocks cancel out.

**Main number.** The sum of the effects in the month the tax starts and the next three, for packaged groceries, each item with the same weight. Months: January 2022 to November 2026.

**Groups, fixed now.**

- *Packaged groceries* (main): processed foods, soft drinks and cleaning products that usually pay the standard rate.
- *Basic foods*: rice, beans, flour, sugar, meat, eggs, milk, bread, coffee, oil, fruit and vegetables. Many states tax them less, so the effect should be smaller.
- *Services without ICMS* (placebo): rent, repairs, doctors, hairdressers, schools. The effect should be zero.
- Left out: fuel, electricity, telecoms, alcohol, tobacco and medicines, which have their own rates or price caps.

**Checks.** The three months before the tax starts should show nothing. Leave out one area at a time. Weight items by their share in the index. Drop monthly moves above 20%. Remove Sergipe, where the rate was 22% for 12 days before settling at 19%.

**Uncertainty.** 95% range from leaving out one area at a time (jackknife, 15 degrees of freedom). A second test hands each area's tax history to another area at random, 5,000 times, and asks how often chance does as well.

**What would change our mind.** If the range includes 0, we cannot say the tax reaches the shelf. If it includes 1, we cannot say it is less than full. If the placebo or the months before move too, the design has failed and no number should be used.

**Prediction.** Mato Grosso do Sul goes from 17% to 19% on 11 March 2027. The estimate above, whatever it is, becomes a frozen forecast for Campo Grande from March to June 2027.

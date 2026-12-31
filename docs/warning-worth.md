# What a price warning is worth to a family

**About R$44 a year at most.** That is what a family of four would save by buying rice, beans, oil, sugar, coffee and flour ahead if it knew every price for the next three months (90% range: R$35 to R$55). It is 0.23% of a year of minimum wages and 0.16% of the DIEESE basket for that family. We had set 1% of the wage as the line for "small" before computing anything. **A better model cannot fix this.** It can only move the family closer to R$44.

PriceCast's v2 warnings do work. On the four foods they cover, following them would have saved R$15 a year out of a possible R$32. Knowing the future is just not where the money is. Moving up to a quarter of a few foods toward cheaper ones, with the same calories and protein, takes about R$362 off the yearly bill. It needs no forecast, but it asks for a different plate: less beef, bread and potato, more beans and rice.

![What buying ahead saves a family of four, in reais a year](../assets/warning-worth.svg)

## The question

This project scores forecasts by percentage error. Its [first page](../README.md) asks what your groceries will cost in 90 days. We asked what a family can do with the answer, in reais. The [plan](warning-worth-plan.md) was committed before any saving was computed.

- **Family:** four people, buying what IBGE found in homes with up to R$ 1,908 a month in 2018, by region. These six foods cost them about R$133 a month today.
- **Buying ahead:** rice, beans, oil, sugar and flour for up to three months, coffee for up to two. The stock may hold 5% of a minimum wage (R$81 today) and 40 kg.
- **Prices:** DIEESE monthly averages in 16 capitals, for food eaten from February 2017 to November 2026. Every saving is in reais of the latest 12 months.
- **No look-ahead:** DIEESE publishes a month early in the next one. A rule acting in a given month knows the published prices up to the month before, and the price on the shelf.

## The ceiling

Every price of the next three months is known, and a linear program finds the cheapest plan.

| | Reais a year | 90% range | Share of the minimum wage |
| --- | ---: | ---: | ---: |
| **Main case** | **44** | **35 to 55** | **0.23%** |
| Cash up to 2.5% of the wage | 28 | 22 to 35 | 0.15% |
| Cash up to 10% of the wage | 61 | 48 to 77 | 0.32% |
| No limit on cash or space | 70 | 54 to 91 | 0.37% |
| Money costs 2% a month | 30 | 22 to 39 | 0.16% |
| Money costs 6% a month | 13 | 8 to 20 | 0.07% |
| Main case, 2006 to 2026 | 53 | 44 to 62 | 0.27% |
| With long-life milk and frozen beef, no limit | 157 | 124 to 207 | 0.82% |
| DIEESE's official ration, main case | 60 | 47 to 76 | 0.31% |
| DIEESE's official ration, no limit | 207 | 164 to 261 | 1.08% |

Even the best of the nine full years, the one to November 2020, was worth R$85 in the main case. Only the official ration, which is far more than these families buy, passes 1%, and only for a family with no limit on cash or space.

The reason is simple. In three months the price of one of these foods usually moves by about 4%, and these foods are a small part of the bill. A saving of 2.7% on R$133 a month is about R$3.60.

## The rules

Rice, oil, sugar and coffee, in the 11 capitals where we repeated the v2 forecasts. v2 has no forecast for beans or flour. Each rule had the same limits as the ceiling.

| When the family fills the cupboard | Reais a year | 90% range | Months it loses | Years it loses |
| --- | ---: | ---: | ---: | ---: |
| Every price known: the ceiling | 32 | 23 to 43 | 0% | 0% |
| Every rise of 10% known in advance | 23 | 13 to 35 | 1% | 1% |
| **v2 warning** (25% chance or more) | **15** | **8 to 26** | **6%** | **4%** |
| **v2 forecast** above today's price | **11** | **5 to 19** | **33%** | **12%** |
| Usual change of the season | 6 | 0 to 15 | 43% | 30% |
| Always | 5 | −1 to 13 | 44% | 29% |
| [Change seen in all capitals](capital-forecasts.md) | 1 | −5 to 9 | 50% | 51% |
| Last year's price above today's | −5 | −10 to 0 | 52% | 62% |
| Price below its average of 12 months | −5 | −11 to −1 | 54% | 62% |

"Months it loses" counts the months, in each capital, when the food eaten had cost more than buying it that month.

- **v2 is the best rule for timing.** It passes the line for "useful" that we set in the plan. The forecast beats the season rule by R$4.9 a year (0.8 to 9.1) and "always" by R$6.2 (1.9 to 11.1).
- **It knows something.** The same forecasts moved in time by a year or more save nothing: R$−2 for the forecast and R$1 for the warning.
- **"Stock up when it is cheap" loses money.** Prices that are falling tend to keep falling for a while.
- **Late data may cost about as much as a weak model.** With DIEESE's price known at once, the v2 forecast would save R$21 instead of R$11, and the change seen in all capitals R$22 instead of R$1. Part of that is an illusion, because nobody knows a month's average before the month ends, and averages also make price moves look smoother than they are. If the stock is bought on day 8 at a price between the two months, the v2 forecast saves R$14.

## Swapping, with no forecast

The planned rule moves up to 25% of each food toward what is cheap today against its own average of the last 12 months. It works inside two groups: rice, flour, bread and potato; and beef, milk and beans. Calories and protein cannot fall, and the bill cannot rise.

| | Reais a year | 90% range | Share of the minimum wage |
| --- | ---: | ---: | ---: |
| Planned rule | 149 | 113 to 188 | 0.76% |
| The same rule with the wrong month's signal | 139 | 122 to 156 | 0.72% |
| **Part of the planned rule due to timing** | **22** | **−8 to 58** | **0.10%** |
| Cheapest swap at today's prices | 362 | 339 to 384 | 1.86% |
| Cheapest swap at last year's average prices | 358 | 336 to 380 | 1.84% |

**The planned rule saves money, but not for the reason we gave.** With signals from the wrong month it saves almost as much. The gain comes from the direction of most swaps, beef to beans and bread to rice, not from spotting what is cheap this month. We cannot show that "cheap against its own usual price" helps.

**Watching prices adds little here too.** A family that picks its swaps from last year's average prices, and never looks again, gets all but R$4 of the R$362.

The cheapest swap has on average 16% less beef, 25% less bread and potato, 25% more beans and 9% more rice. That is a real change in what people eat. This page does not say that families should make it. Taste, habit and cooking time all count. It shows how the amounts compare.

Swaps have no losing months because they are chosen at prices the family sees, and a swap that costs more is not made. The loss they can bring is in taste, time and nutrients we did not count.

## What this means for PriceCast

1. **Do not promise savings from stocking up.** A true sentence would be: "a warning can save a family of four about R$15 a year, and at most R$44".
2. **Percentage error is a fair score for a forecast, not for its use.** Beating today's price by a point or two is worth cents a month.
3. **Look where the gap is.** Our prices are averages of many shops over a month. They cannot show what a family gains by picking the cheaper shop, brand or week. That needs prices by shop, and may well be larger.
4. **A warning can matter in other ways.** A school kitchen, a food bank or a city buys tons, not kilos. A family may want to know about a rise it cannot avoid. We did not measure either.

## How we tried to break it

- **A second method.** With no limits, the linear program equals the lowest price of each window, computed directly, in all 16 capitals.
- **Other amounts.** With DIEESE's official ration, v2 saves R$12 with the forecast and R$16 with the warning.
- **One year out.** Without its best year, the ceiling is R$41 and the v2 warning saves R$13.
- **Chicken and eggs.** With both in the protein group, from 2021 on in 13 capitals, the part due to timing is R$22 (−22 to 50). Still not clear of zero.
- **Only large gaps.** If the planned swap ignores gaps under 10%, it saves R$27, and the part due to timing is R$12 (5 to 22). We tried this after the main result, so it is a lead and not a finding.

**Smallest effect we could see.** The ranges are about R$7 to R$9 on each side for the v2 rules and R$33 for the timing of swaps. A smaller gain would be invisible here.

## Changes to the plan

The plan names the main case, the rules, the placebos and the lines for "small" and "useful". We added the rest after seeing results from two or three capitals: buying on day 8, long-life milk and frozen beef, chicken and eggs, the 10% gap, and the cheapest swaps. The v2 test covers 11 capitals instead of 16 because each one takes about eight minutes of computing. We ran out of time for the other five. We took two of them out of the queue after seeing results from the first five capitals, so the choice was not fully blind.

## Limits

- **Monthly averages hide offers.** A family that waits for a promotion can save more than this, with or without a forecast. [An American study](https://insight.kellogg.northwestern.edu/article/hedge-fund-in-your-pantry) estimates high returns on household stocks, from sales and larger packs. [Another study](https://www.ama.org/2020/03/20/frugality-is-hard-to-afford/) finds that lack of cash stops poor families from using them.
- **The cash and space limits are our assumption.** We found no direct measure for Brazil. The table shows how much they matter.
- **Coffee.** Bags sold in Brazil [declare 90 days](https://www.scielo.br/j/cta/a/CTZcCZjzvNfSLxFYSxWx84n/), so we allowed two months at home.
- **Amounts are from 2018** and do not follow prices. They include food that was not paid for, and leave out meals away from home.
- **One flour per region.** It is cassava flour in the North and Northeast and wheat flour elsewhere, as in DIEESE.
- **The beef price is for a lean cut.** These families buy cheaper cuts too, so the saving from eating less beef may be too high. Its calories are those of a lean cut.
- **Calories and protein are not a diet.** We did not check iron, vitamins, cooking gas or time.
- **v2 used sources as published today.** Later revisions are not undone. São Paulo was used to build v2, and the other capitals were not. The last two months have no v2 forecast in this test, because the outcome is not known yet.
- **Chicken and egg prices are built from two sources:** IBGE's monthly changes, set at the level Conab found in 2026.
- **One gap each** in Belo Horizonte (May 2021) and Brasília (November 2019) repeats the month before.
- **Capitals move together.** The ranges resample blocks of 12 months and capitals. Nine years hold few separate price shocks.

A brief search found no earlier estimate of this kind for Brazil.

## Repeat it

```sh
pip install -r requirements-v2.txt
python tools/warning_worth.py fetch
# Save the World Bank monthly file as prices/dieese-v2/worldbank-pink-sheet-2026-12.xlsx
python tools/warning_worth.py backtest CITIES
python tools/warning_worth.py run
python tools/warning_worth.py chart
python -m unittest tests.test_warning_worth
```

`backtest` takes about eight minutes of processor time for each capital. Name no capital to run all 16. `run` takes about five minutes and writes [every result](warning-worth.csv), with the rules for six foods and the other cases. Conab keeps only 12 months, so a later copy can move the chicken and egg rows. No price is stored in this repository.

## Sources

- Prices: [DIEESE](https://www.dieese.org.br/cesta/), and its [ration by region](https://pagliacci.dieese.org.br/metodologia/metodologiaCestaBasica2016.pdf). Chicken and eggs: [Conab](https://portaldeinformacoes.conab.gov.br/) and [IPCA, table 7060](https://sidra.ibge.gov.br/tabela/7060).
- Amounts: IBGE, POF 2017-2018, [table 8157](https://sidra.ibge.gov.br/tabela/8157), households up to R$ 1,908 a month.
- Minimum wage: Banco Central do Brasil, series 1619.
- Calories and protein: [TACO, 4th edition](https://www.cfn.org.br/wp-content/uploads/2017/03/taco_4_edicao_ampliada_e_revisada.pdf), Unicamp. Milk and the edible share of chicken and eggs: [USDA, release 28](https://www.ars.usda.gov/ARSUserFiles/80400535/DATA/SR/sr28/dnload/sr28asc.zip).
- Forecasts: the [v2 model](brazil-capitals-v2.md) by [@veidt-bubastis](https://github.com/veidt-bubastis), with the [backtest command](sao-paulo-v2.md) by [@jaumdezeeniUSP](https://github.com/jaumdezeeniUSP), and the [common change rule](capital-forecasts.md) by [@Eduardo-Ferraz](https://github.com/Eduardo-Ferraz).

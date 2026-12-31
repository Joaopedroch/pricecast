# Who feels a food price rise most in Brazil?

**The poorest families in the North and Northeast.** Families there that earn up to R$1,908 a month spend about 22% of their budget on food bought for the home. The same group in the Southeast spends 16%, and the richest families there spend 5%. So a 5% rise in food prices costs a poor family in the North 1.14% of its budget, and a rich family in the Southeast 0.26%.

This is a first step on [issue 26](https://github.com/Tokens4Humanity/pricecast/issues/26). [`tools/regional_impact.py`](../tools/regional_impact.py) joins the [whole-basket forecast](whole-basket.md) to the IBGE family budget survey. It needs Python 3.11 or later and no packages.

```sh
python tools/regional_impact.py fetch
python tools/regional_impact.py build > regional-impact.csv
python tools/regional_impact.py page > regional-impact.html
python tools/regional_impact.py map > regional-impact-map.html
```

`fetch` saves the IBGE tables and the map of the regions in a `pof` folder that Git ignores. `build` writes one row per region and income class. `page` writes the two tables below as a web page. `map` draws the food share of the poorest and the richest families on two maps of the regions, from the [IBGE map service](https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=regiao&qualidade=minima&formato=application/vnd.geo%2Bjson).

## How much of the budget goes to food at home

Share of consumption spending that goes to food bought for the home. Monthly family income, in reais of January 2018.

| Region | All families | Up to 1,908 | 1,908 to 2,862 | 2,862 to 5,724 | 5,724 to 9,540 | 9,540 to 14,310 | 14,310 to 23,850 | Over 23,850 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| North | 16.5% | **22.8%** | 18.6% | 15.9% | 15.3% | 12.3% | 7.5% | 9.2% |
| Northeast | 14.9% | **21.6%** | 19.4% | 15.2% | 11.3% | 9.0% | 7.5% | 7.0% |
| Southeast | 10.4% | 15.8% | 13.5% | 13.1% | 10.1% | 9.5% | 7.6% | 5.2% |
| South | 11.8% | 16.5% | 15.0% | 13.8% | 11.2% | 10.3% | 8.4% | 7.7% |
| Center-West | 10.3% | 13.7% | 14.1% | 13.0% | 9.7% | 9.9% | 8.9% | 5.4% |

Source: IBGE, [POF 2017-2018](https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2017_2018/Primeiros_resultados/tabelas_despesas/), tables 1.2.1 to 1.2.5. The share is "alimentação no domicílio" divided by "despesas de consumo". Meals eaten out are left out because the basket does not price them.

## What the February 2027 forecast means for the budget

The basket change is the average over each region's capitals, from November 2026 to the February 2027 forecast. The budget effect is the food share times that change, in points of the budget.

| Region | Capitals | Basket change | Capitals' 80% range, averaged | Lowest income | Its range | Highest income | Lowest income, if the basket rises 5% |
| --- | ---: | ---: | --- | ---: | --- | ---: | ---: |
| North | 1 | -1.9% | -5.9% to +3.6% | -0.43 | -1.35 to +0.82 | -0.17 | +1.14 |
| Northeast | 6 | -1.7% | -6.8% to +5.9% | -0.37 | -1.47 to +1.28 | -0.12 | +1.08 |
| Southeast | 4 | -1.8% | -6.6% to +7.0% | -0.28 | -1.04 to +1.11 | -0.09 | +0.79 |
| South | 3 | -2.7% | -7.5% to +4.7% | -0.44 | -1.23 to +0.78 | -0.21 | +0.82 |
| Center-West | 2 | +0.2% | -5.2% to +9.9% | +0.03 | -0.71 to +1.35 | +0.01 | +0.69 |

**The forecast does not tell anyone to expect a saving.** Every range crosses zero. The forecast leans toward slightly cheaper baskets, but a rise is still possible everywhere. What does not depend on the forecast is the last column: whatever happens to prices, it hits the poorest families in the North and Northeast hardest.

## Limits

- **The survey is from 2017-2018.** Incomes are in reais of January 2018 and are not adjusted for inflation. Budgets may have shifted since.
- **One region, one budget.** The survey gives regions, not cities. The North has only one capital in the forecast, Belém.
- **All food is assumed to move like the basket.** The basket has 13 foods, or 12 in the North and Northeast. Food at home includes many more.
- **The range is approximate.** Averaging the ends of each capital's 80% range is not the 80% range of the regional average, which is usually narrower.
- **No test yet.** These are shares and a forecast on record. In March 2027 the actual February prices can replace the forecast with [`score_forecasts.py`](score-forecasts.md).

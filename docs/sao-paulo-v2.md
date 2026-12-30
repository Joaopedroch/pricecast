# São Paulo: the v2 forecast and a repeat of its test

The [v2 model](brazil-capitals-v2.md) was developed on São Paulo, but only the other 15 capitals had a v2 forecast on record. This page adds the one for São Paulo and repeats the model's past forecasts from freshly downloaded data.

## Two forecasts that disagree

Each forecast is for February 2027. They start from the shelf prices that DIEESE published for November 2026, in Brazilian reais.

| Food | Nov 2026 | [v1](../forecasts/sao-paulo-2027-02.csv), 27 Dec | v1 warning | [v2](../forecasts/sao-paulo-2027-02-v2.csv), 29 Dec | v2 chance of a 10% rise | v2 warning |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| Rice | 5.14 | 5.40 | yes | 5.36 | 16.9% | no |
| Beef | 59.03 | 62.13 | yes | 61.38 | 12.9% | no |
| Soybean oil | 8.11 | 8.55 | yes | 8.51 | 19.3% | no |
| Sugar | 3.85 | 4.08 | no | 4.00 | 15.9% | no |
| Coffee | 56.26 | 55.87 | no | 55.13 | 0.4% | no |

- **Cutoff:** 29 December 2026, the day we downloaded every source. The model uses months up to November 2026, the latest with a DIEESE price. The Paraná files already listed December, and the model ignores it.
- **Target:** the average price in February 2027.
- **Model:** frozen v2, as merged in [`6e16fa9`](https://github.com/Tokens4Humanity/pricecast/commit/6e16fa9). The code was reorganized to add the backtest, and the forecast file stayed identical.

The prices are close. The warnings are not: v1 warns about three foods and v2 about none. v2 warns when the chance reaches 25%.

Do not edit either file. DIEESE should publish February 2027 in early March. Five foods in one month cannot settle which model is better.

## Repeating the past forecasts

Each month was forecast three months ahead by a model trained only on outcomes known by then. Lower is better.

| Average miss | Forecasts | v2 | Today's price | Same month last year |
| --- | ---: | ---: | ---: | ---: |
| All (2015-01 to 2026-11) | 715 | 3.78% | 5.12% | 13.51% |
| Latest year (2025-12 to 2026-11) | 60 | 3.13% | 5.04% | 13.81% |
| Rice | 143 | 4.09% | 4.87% | 12.52% |
| Beef | 143 | 2.66% | 3.61% | 10.34% |
| Soybean oil | 143 | 4.76% | 6.83% | 15.66% |
| Sugar | 143 | 4.04% | 5.35% | 13.34% |
| Coffee | 143 | 3.36% | 4.96% | 15.70% |

The gain over today's price is 1.34 points, with a 90% interval from 0.98 to 1.71. The interval resamples blocks of six months. The 80% price range covered 78.2% of 595 prices.

**The published figures hold.** The repeat gives the same 3.84% (January 2015 to November 2025) and 3.13% (latest year) for São Paulo. For Vitória it gives the published 4.99% and 4.40%, 94 jumps and 79.3% coverage.

**We found no look-ahead in the prices.** We deleted every São Paulo price after six dates between March 2018 and August 2026 and ran the forecast again. All 30 prices and probabilities matched the backtest to the last published digit.

## Fewer false alarms, more missed jumps

From January 2017 to November 2026, São Paulo had 74 rises of at least 10% in three months.

| Rule | Jumps caught | Jumps missed | False alarms | Right warnings |
| --- | ---: | ---: | ---: | ---: |
| v1, [as published](../README.md) | 56 | 18 | 93 | 38% |
| v2, chance of 25% or more | 35 | 39 | 28 | 56% |
| v2, chance of 40% or more | 20 | 54 | 6 | 77% |

A quiet v2 is weak evidence that prices will stay calm, because it missed more than half of the past jumps. The v1 row was not repeated here.

## Limits

- **This is not a blind test.** The authors chose v2 using São Paulo, and looked at the latest year more than once. The [15 other capitals](brazil-capitals-v2.md#blind-results-across-15-unseen-capitals) are the fairer test. Only Vitória was repeated here.
- **The latest year says little about warnings.** It had two jumps. v2 caught one and raised two false alarms.
- **v2 can lose on one food.** For soybean oil in the latest year, the price of the same month last year missed by 2.39% and v2 by 4.36%.
- **Later revisions remain.** The sources are used as published in December 2026. A forecast made at the time may have seen different numbers.
- **Forecasts overlap.** They are made every month for three months ahead, so 715 forecasts are far fewer independent results.

## Repeat it

```sh
pip install -r requirements-v2.txt
python tools/dieese_forecast.py fetch sao-paulo --through 2026-11
# Save the World Bank monthly file as prices/dieese-v2/worldbank-pink-sheet-2026-12.xlsx
python tools/dieese_forecast.py backtest prices/dieese-v2/sao-paulo.html
python tools/dieese_forecast.py forecast prices/dieese-v2/sao-paulo.html --made 2026-12-29
```

The World Bank file is the monthly prices `.xlsx` on its [commodity markets page](https://www.worldbank.org/en/research/commodity-markets). Run on macOS with Python 3.12 and the package versions available on 29 December 2026. Other versions may move a value by a cent, as happened with one price and one range limit in Vitória.

Sources: [DIEESE](https://www.dieese.org.br/cesta/), Paraná's agriculture department (Deral), World Bank and Banco Central do Brasil. Their price files are not included.

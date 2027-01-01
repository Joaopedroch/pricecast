# Would a family save money by following our rice alerts?

**In São Paulo, yes, but only about R$2.40 a year.** That is 1% of the rice bill of a household that buys 5 kg a month. The alerts picked good moments, better than chance would. But a rule with no model did as well in total: buying ahead whenever rice got more expensive last month saved R$25.55 over the ten years, against R$24.10. It needed three times as many purchases ahead. Either amount is too small to matter much to a family.

This answers [issue 14](https://github.com/Tokens4Humanity/pricecast/issues/14). [`tools/buy_ahead.py`](../tools/buy_ahead.py) replays the household. It needs Python 3.11 or later and no packages.

## The household

The rules were fixed before any saving was computed. One comparison came later, on December 31, after we had seen the results: buying ahead after a price rise.

- **Same rice, same stock.** It buys and eats 5 kg every month, from January 2017 to November 2026: 119 purchases that cost R$2,434. Every rule buys the same total and ends with the same stock.
- **One purchase per alert.** An alert made in February uses the January price and is about April. The household buys April's rice in February, along with February's own, and buys nothing in April. It never has more than two extra bags at home.
- **First price after the alert.** That is the average of the month in which the alert comes out. It includes a few days before the alert, which helps the alert a little when prices are rising. So we also show the saving when the household buys a month later.
- **Alerts.** v2 warns when the chance of a 10% rise reaches 25%. Jumps and false alarms are counted by [`score_forecasts.py`](score-forecasts.md).

## São Paulo, January 2017 to November 2026

| Rule | Purchases moved | Saved, R$ | A year, R$ | Share of the bill | Saved if a month late, R$ | Most extra cash, R$ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **v2 alert** | **15** | **24.10** | **2.43** | **1.0%** | **11.95** | **53.40** |
| v1 alert | 28 | 29.55 | 2.98 | 1.2% | 16.05 | 60.80 |
| After a price drop | 65 | -7.00 | -0.71 | -0.3% | -3.05 | 59.45 |
| After a price rise (added later) | 48 | 25.55 | 2.58 | 1.0% | 13.10 | 61.30 |
| Always ahead, every month | 119 | 19.05 | 1.92 | 0.8% | 10.20 | 61.30 |
| Knowing every price | 55 | 60.15 | 6.07 | 2.5% | 34.25 | 59.65 |

- **False alarms cost nothing here.** Seven of the 15 v2 alerts were false alarms, and together they still saved R$4.45, because the price rose by less than 10%. If the household bought a month late, three of them lost R$0.20 in total. For v1, 18 of 28 were false alarms. Six of those lost money, R$2.40 in all.
- **Worst year.** v2 never lost money in a calendar year. It saved in six years and gave no alert in the other four. The worst year of v1 was 2017, at -R$0.35.
- **Most of it is one episode.** 2020 gives R$12.80 of the R$24.10. The 15 alerts form only five separate groups.
- **Buying after a price drop loses money.** Rice that got cheaper often kept getting cheaper.
- **Buying after a price rise saves as much as the alert.** It moved 48 purchases instead of 15 and saved R$0.53 on each instead of R$1.61. It lost money in four of the ten years. The worst was 2025, at -R$2.45. With room for one extra bag it saved R$15.00, against R$14.75 for the alert. Fourteen of the 15 alerts came after a rise, and those 14 saved R$23.00. So the model picks the better rises, but it does not add to the total.
- **Even perfect knowledge is worth little.** Knowing every price in advance would have saved R$6 a year.

## At what cash limit does the alert stop helping?

| Extra bags at most | v2 alerts followed | Saved, R$ | Most extra cash, R$ |
| --- | ---: | ---: | ---: |
| None | 0 | 0.00 | 0.00 |
| One | 10 | 14.75 | 25.50 |
| Two | 15 | 24.10 | 53.40 |

A household that can spare the price of one extra 5 kg bag keeps about 60% of the saving. Below that, the alert is useless to it. In November 2026 a bag cost R$25.70.

The cost of money matters too. Each R$100 paid ahead saved R$8.25 over two months. If money costs the household more than about 4% a month, the alert does not help.

## Other capitals

v2 was built on São Paulo, so the [15 other capitals](brazil-capitals-v2.md) are a fairer test. The rules are the same, and nothing was tuned on them.

| Average of 15 capitals | Saved, R$ | If a month late, R$ | Per purchase moved, R$ |
| --- | ---: | ---: | ---: |
| v2 alert (11 purchases moved) | 20.97 | 9.60 | 1.89 |
| After a price drop | -13.00 | -6.03 | -0.23 |
| After a price rise (56 purchases moved) | 32.84 | 16.00 | 0.59 |
| Always ahead, every month | 20.64 | 10.63 | 0.17 |

- **All 15 saved money,** from R$10.00 in Porto Alegre to R$31.75 in Florianópolis over the whole period, also when buying a month late. But 2020 alone gives 70% of it. Without 2020, the average is R$6.37.
- **Some false alarms cost money there.** Of 62 false alarms, 12 lost money, R$6.90 in all. Together, the 62 still saved R$38.75.
- **It was not just luck.** We moved the alerts of all capitals together to 108 other positions in the calendar. None saved as much (p = 0.009, the smallest this test can give). The same holds for São Paulo alone. The test does not show that the model is needed: buying after a price rise passes it too, with the same p.
- **Two rules with no model save as much or more.** Buying ahead every month saves the same total, because rice got more expensive over these years. Buying ahead after a price rise saved more than the alert in all 15 capitals. They take ten and five times as many purchases ahead. The advantage of the alert is less rice at home, not a larger total.

## Limits

- **Few episodes.** Rice moves together across the country, so the capitals repeat the same few rises. They do not show that the next one will be caught.
- **City averages.** A household pays the price of its own shop. Offers and cheaper brands can be worth far more than R$2.40 a year.
- **Reais of the time.** Savings are added up without correcting for inflation.
- **Publication dates are assumed.** A price counts as published on the 10th of the next month, and the alert comes a day later.
- **Later revisions remain.** The past forecasts use the sources as published in December 2026.
- **Missing prices.** Belo Horizonte has no price for May 2021 and Brasília none for November 2019. They are left out, never filled in. No alert was affected.
- **Only rice.** The tool accepts the other v2 foods with `--product`. We did not test them.

## Repeat it

```sh
pip install -r requirements-v2.txt
python tools/dieese_forecast.py fetch sao-paulo --through 2026-11
# Save the World Bank monthly file as prices/dieese-v2/worldbank-pink-sheet-2026-12.xlsx
python tools/dieese_forecast.py backtest prices/dieese-v2/sao-paulo.html --out prices/sao-paulo.csv
python tools/buy_ahead.py prices/sao-paulo.csv
```

Give it several backtest files to get one row per city and the average. `--quantity` changes the 5 kg.

To replay other forecasts, use the two files of [`score_forecasts.py`](score-forecasts.md): `python tools/buy_ahead.py --scorer prices.csv forecasts.csv`. The v1 row was made this way, from the result files of the [first experiment](https://github.com/orgs/Tokens4Humanity/discussions/7#discussioncomment-20811347).

Prices: [DIEESE](https://www.dieese.org.br/cesta/). They are not included.

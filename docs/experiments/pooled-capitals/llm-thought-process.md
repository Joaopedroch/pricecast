# What we tried: training on all capitals together

**Training the five fresh foods on all 16 capitals together did not improve the [whole basket forecast](../../whole-basket.md).** It looked better in São Paulo and was slightly worse on the other 15 capitals.

## Question

Can the basket forecast miss less if each model learns beans, tomato, potato, milk and banana from every capital that sells them, instead of from one city?

The rules were written down before any of these models was fitted. The ideas were picked after looking at where [the basket tool](../../../tools/basket_forecast.py) missed on the 15 capitals, so those capitals were not unseen. Claude Sonnet 5.6 wrote and ran the test on 30 December 2026. Codex GPT 6.3 Astra reviewed it.

## Experiments

Each miss is the average error of the basket's cost as a percentage of the actual cost, three months ahead. The other foods keep the basket tool's forecast.

Three versions were compared in São Paulo, on targets from January 2015 to November 2025 (131 baskets). The best one would go on to the other capitals.

| Approach | Basket miss | Decision |
| --- | ---: | --- |
| Basket tool | 3.037% | Comparison |
| `gap`: adds how far the city's price is from the average of the capitals | 2.996% | Not selected |
| `pooled`: rows from all capitals stacked together | **2.935%** | Selected |
| `gap_pooled`: both changes | 2.962% | Not selected |

`pooled` then ran once on the other 15 capitals, on targets from January 2015 to November 2026.

| | Basket tool | `pooled` |
| --- | ---: | ---: |
| All months (2,143 baskets) | **3.521%** | 3.573% |
| December 2025 to November 2026 (180 baskets) | 4.707% | 4.820% |

`pooled` had to pass all four rules to replace the basket tool.

| Rule | Result |
| --- | --- |
| Average miss of 3.37% or less | Failed: 3.57% |
| 90% range of the gain above zero | Failed: -0.098 to -0.003 points, so slightly worse |
| Better in at least 12 of the 15 capitals | Failed: 7 of 15 |
| Later prices do not change earlier forecasts | Passed, for the fresh foods only |

[results.csv](results.csv) has the selection summaries and the overall and city-level `pooled` results. `tool_miss_pct` is the basket tool and `method_miss_pct` is the version named in `method`.

For the last rule, every input after May 2016, February 2020 and July 2026 was multiplied by a random factor. The fresh food inputs up to each date stayed the same in all 16 capitals. So did their forecasts made at that date and one and two months earlier. The other foods and the summed basket were not checked this way.

## How to repeat it

Start from [`tools/basket_forecast.py`](../../../tools/basket_forecast.py) and the price files its [instructions](../../whole-basket.md#repeat-it) download, for all 16 capitals. In `_forecast_month`, change only the group with the five fresh foods:

- **Training rows.** Stack the rows of every capital that sells the food, with no city identifier. Potato is sold in 9 of the 16. A row from month `s` enters a forecast made in month `t` only if `s + 3 <= t`.
- **Ridge and median regression.** Fit one per food on its stacked rows.
- **Random forest and boosted trees.** Fit one of each on the rows of all five foods and all capitals.
- **Keep the same** inputs, settings and four-model average. Replace only the five fresh foods in the basket.
- **`gap`.** For each food, add the log of the city price over the average price, and the 1 and 3 month changes of the log average. The average covers all 16 capitals that have a price that month, including the forecast city. It uses prices as published, with no gaps filled. The city's own price fills gaps of up to two months, as the basket tool does.

For the range of the gain, subtract the miss of `pooled` from the miss of the basket tool, average over capitals for each target month, and resample blocks of 6 months that wrap from the last month to the first, 5,000 times, with NumPy `default_rng(0)`.

The row order changes the random forest. Stack the foods as milk, beans, potato, tomato and banana, and the capitals in the order below, by the names the tool saves them under. Run with Python 3.12, scikit-learn 1.10.0 and pandas 3.1.2.

`sao-paulo`, `belo-horizonte`, `rio-de-janeiro`, `vitoria`, `goiania`, `brasilia`, `aracaju`, `belem`, `fortaleza`, `joao-pessoa`, `natal`, `recife`, `salvador`, `curitiba`, `florianopolis`, `porto-alegre`

## Recommendation

Do not replace the basket tool with this pooled version. A gain of 0.10 points in one city was not enough evidence: it did not carry over.

A new test would be worth it with a different way to share information between cities, such as a model that knows which city each row comes from. It should be judged on prices published after November 2026.

## Limits

- Only `pooled` ran on the 15 capitals. Nothing is known about `gap` or `gap_pooled` there.
- The years 2015 to 2026 have been looked at many times, so even a small gain would have been weak evidence.
- The leak check covered only the fresh food features and forecasts. It did not recompute the other foods or the summed basket.

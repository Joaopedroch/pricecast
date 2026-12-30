# Score of the 90-day warnings on record

Written by `tools/world_forecast.py score` on 2026-12-30. Do not edit by hand.

**0 forecasts were changed or removed after they were first committed.** The first version is the one scored.

## Chance of a rise of 10% or more

| Target month | State | Chance on record from | Forecasts | Scored | Jumps | Warnings | Right | Error of the model | Error of the usual rate | Gain (90% interval) | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 2027-03 | no price yet | model | 4615 | 0 |  |  |  |  |  |  |  |
| 2027-03 | no price yet | usual rate | 3172 | 0 |  |  |  |  |  |  |  |

The error is the Brier score: 0 is perfect. The two error columns weigh every forecast the same. The gain weighs countries the same.

## Expected price

| Target month | State | Price on record from | Forecasts | Scored | Average miss of the model | Miss of the latest price | Inside the 90% range |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2027-03 | no price yet | model | 3956 | 0 |  |  |  |
| 2027-03 | no price yet | no change | 3831 | 0 |  |  |  |

## The rule, written before any price of March 2027 existed

- **What is scored.** The first committed version of each forecast, if it was committed before its month began. A later change is listed above and does not count.
- **When a month closes.** On the first run on or after the first day of the fourth month after it. For March 2027 that is 1 July 2027, because the slowest countries publish three months late. Until then the result is marked "so far".
- **Which price counts.** The one in the first `docs/world-warnings-results/outcomes-2027-03.csv` merged into the main branch after the month closes. Everyone scores with that file. It holds the prices that the World Food Programme had published on the day written in it. Later corrections, and later files, do not change the score. A forecast with no price in it is not scored.
- **What a jump is.** The price of the month is at least 10% above `latest_price` in the forecast file. If a country has changed its currency unit since, the new price is converted back first.
- **What counts as success.** The main number is the gain on the rows whose chance comes from the model: how much lower its error is than that of the usual rate. We average each error over the markets of a food, then over the foods of a country, then over countries. The gain is 1 minus the model's average error divided by that of the usual rate. In the test this figure was 11.7%. The interval comes from 2,000 redraws of the countries. With fewer than five countries there is no verdict. The warnings **held** if the whole 90% interval is above zero, **failed** if all of it is below zero, and otherwise the month **cannot tell**. The interval is too narrow, because prices in many countries can move together in one month, so one good or bad month settles little.
- **The other rows.** Where nothing passed the test, the forecast on record is the usual rate itself. It can neither win nor lose. For those rows the table shows the model's own answer, `model_prob_10pct`, which we did not trust. It does not count for success.

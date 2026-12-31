# Which city sees a grocery price spike first?

If rice gets more expensive in one Brazilian capital this month, does that warn shoppers in another capital a month ahead? [@igmarinelli asked](https://github.com/Tokens4Humanity/pricecast/issues/13). We tried every pair of 16 capitals, for five foods.

**No capital stood out as an early warning.** For each capital and food we picked the other capital with the best record from 2005 to 2014. From 2015 to 2026, adding it to a forecast that already knew the average of the others made the forecast slightly worse.

**The other capitals help once the price has jumped in one of them.** Knowing their average raised the jumps caught from 91 to 146, of 295, with the same 555 false alarms. Where another capital had jumped but this one had not, it caught 62 of 108, against 25. When no capital had jumped the month before, it caught 12 of 97, against 9.

**PriceCast's v2 forecast gains nothing clear from that average.** So we do not propose a change to v2.

![Bar chart of the jumps caught with only the city's own prices and with the average of the other 15 capitals. No capital had jumped yet: 9 and 12 of 97. Another capital had jumped, not this one: 25 and 62 of 108. This capital had already jumped: 57 and 72 of 90.](../assets/city-routes.svg)

## Run it

```sh
pip install "numpy>=2.0"
python tools/city_routes.py fetch
python tools/city_routes.py report
python tools/city_routes.py check
```

The first command saves 16 [DIEESE](https://www.dieese.org.br/cesta/) pages in one to two minutes. Each of the others takes seconds.

## Results

11,384 forecasts, one month ahead, from January 2015 to November 2026. Each January the forecast learns again, only from past prices. Each line adds one piece to the line above it.

| Forecast | Average miss | Gain | 90% range | Jumps caught, of 295 |
| --- | ---: | ---: | --- | ---: |
| Same month last year | 16.13% | | | |
| Today's price | 2.54% | | | |
| The city's own last two changes | 2.41% | +0.129 | +0.051 to +0.213 | 91 |
| + the average change in the other 15 capitals | 2.18% | +0.231 | +0.175 to +0.289 | 146 |
| + the distance from their average price | 2.23% | -0.049 | -0.063 to -0.035 | 142 |
| **+ the capital with the best record** | 2.25% | **-0.019** | -0.029 to -0.010 | 138 |

- **Gain** is in percentage points. A minus sign means a worse forecast.
- **90% range** is where the gain falls in 90% of 2,000 redraws of the months, in blocks of six.
- **A jump** is a rise of 10% or more in the next month. **A shock** groups the jumps of one food in consecutive months, in any city. The 295 jumps make 54 shocks.
- Every forecast gives a false alarm in 5% of the months without a jump.

The last line is the planned test. We looked at the other lines, and at the kinds of jump below, after seeing its result.

### When do the other capitals help?

| Jumps caught | Own prices only | With the average of the other 15 |
| --- | ---: | ---: |
| In the first month of a shock | 9 of 97 | 12 of 97 |
| Another capital had jumped in this shock, not this one | 25 of 108 | 62 of 108 |
| This capital had already jumped in this shock | 57 of 90 | 72 of 90 |

Read the middle line with care:

- **It rests on few events.** The average caught 38 jumps that the city's own prices missed, and lost one. The 38 come from 9 shocks.
- **Most of these cities were not at rest.** In 85 of the 108 cases the price had already risen by 2% or more in the last month.
- **Part of it may come from the monthly averages.** A national rise in the middle of a month shows up partly in that month and partly in the next.

### Did any route last?

| Strongest routes from 2005 to 2014 | Gain then | 2015 to 2020 | 2021 on |
| --- | ---: | ---: | ---: |
| Sugar, Goiânia to João Pessoa | +0.359 | -0.116 | -0.044 |
| Sugar, São Paulo to Rio de Janeiro | +0.245 | -0.037 | -0.036 |
| Sugar, João Pessoa to Recife | +0.217 | +0.024 | +0.078 |

A good record in the past did not last. Of 80 routes, 7 helped in both later periods, and 8 would do so by chance. The chosen capitals did worse than all of 500 random choices.

### Does it improve v2?

[v2](brazil-capitals-v2.md) forecasts three months ahead and does not look at the other capitals. We added their last average change to its past forecasts.

| Months forecast | v2 | v2 corrected | Gain | 90% range |
| --- | ---: | ---: | ---: | --- |
| 2015 on | 4.38% | 4.35% | +0.029 | -0.062 to +0.115 |
| 2015 to 2020 | 4.38% | 4.30% | +0.088 | -0.001 to +0.189 |
| 2021 on | 4.37% | 4.40% | -0.032 | -0.171 to +0.112 |

The corrected forecast caught 642 of 1,487 jumps, against 627, but fewer separate shocks: 23 of 59, against 26. From 2017 on it caught 559 of 1,229, against 531 for v2 and 522 for v2's own chance of a jump.

Our rule asked for a range above zero and a gain both before and after 2021. The answer is no. A possible reason is that v2 already reads farm, wholesale and world prices.

To repeat it, install [`requirements-v2.txt`](../requirements-v2.txt), get the v2 files as in [the v2 guide](brazil-capitals-v2.md#repeat-or-score-a-forecast) and run `python tools/city_routes.py v2`. It takes some minutes per capital.

### Trying to break it

| | Gain from the best capital | 90% range | Jumps caught without and with it |
| --- | ---: | --- | ---: |
| As planned | -0.019 | -0.029 to -0.010 | 142 and 138, of 295 |
| The three best capitals (`--capitals 3`) | -0.041 | -0.055 to -0.027 | 141 and 136, of 292 |
| Three months ahead (`--ahead 3`) | -0.046 | -0.073 to -0.021 | 472 and 462, of 1,481 |
| 12 foods (`--all-foods`) | -0.018 | -0.043 to +0.007 | 581 and 598, of 1,569 |
| One capital per food, for every city (`check`) | -0.010 | -0.018 to -0.002 | 143 and 142, of 298 |

The last row and the checks below were added after the result. The totals change a little because each test uses the months with all the prices it needs.

- **One capital does help a forecast that ignores the others.** It raises the jumps caught from 91 to 110, of 298. A random capital does as well (107). So it carries the national trend, not an early warning of its own.
- **Our conclusions are about the five foods.** With 12 foods, the average still helps where another capital had jumped but this one had not: 190 of 480, against 110. But it lowers the jumps caught in the first month of a shock from 52 to 28, of 429. Tomatoes jump after 31% of the months. They deserve their own study.

**Could we miss a real route?** Yes, if there are only a few. We planted routes in the real prices, where a city repeats 30% of another capital's own move a month later.

With 8 or 20 routes planted among the 80, the 90% range of the gain still included zero. With all 80 it did not (+0.064, +0.051 to +0.079). A few real routes could stay hidden.

## Limits

- **Monthly averages hide fast moves.** If a rise takes two weeks from one city to another, both show it in the same month. Weekly prices could answer that.
- **The warning is shorter than a month.** DIEESE publishes all the capitals together, early in the next month. That leaves about three weeks.
- **The warning level was set with all the test months in view**, in the same way for every forecast. The counts compare forecasts. They are not what a shopper would have got.
- **Only 16 state capitals.** Smaller cities may follow the nearest capital.
- **Past v2 forecasts use farm and world prices as published today**, with later revisions.
- The first tables measure log changes, which are close to percentages for small moves. The v2 table uses true percentages, as in the v2 guide.

## The plans

The plan for the main test was [public on the issue](https://github.com/Tokens4Humanity/pricecast/issues/13#issuecomment-8235030495) before any result. The plan for v2 was written after the first result and before running v2, but it was not public. It corrects each v2 forecast with one weight per food, learned only from outcomes already known. "Yes" needed a 90% range above zero, a gain both before and after 2021, and more jumps caught. As a check, the change of 12 months before must not help. It did not (-0.034, range -0.099 to +0.021).

Prices: [DIEESE](https://www.dieese.org.br/cesta/), not included here.

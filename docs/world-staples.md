# Can a simple method beat "no change" outside Brazil?

**In 16 of 40 countries, yes. But the gain is small.** We tested one simple model on staple food prices three months ahead, in countries it had never seen. It lost to today's price in 5 countries. In the other 19 we cannot tell. On average it removed 2.5% of the miss (90% interval 0.7% to 4.1%). Today's price misses by about 10%. The model misses by about 9.7%.

**What makes a market predictable is clearer than the average.** The gain sits in local crops with a strong season, in markets where prices really move. Imported and processed foods, and prices that stay still for months, are best guessed with today's price.

![Gain in each test country](../assets/world-staples.svg)

## What we compared

The data are monthly prices from the [World Food Programme](https://data.humdata.org/dataset/global-wfp-food-prices): 14,541 long price series in 85 countries, of which 84 can be scored. Foods are cereals, tubers, pulses, nuts and oils.

We wrote [the plan](world-staples-plan.md) first. Then we split the countries at random: 42 to build the method, 42 to test it. The choices were committed before the test half was scored. The test has 455,179 forecasts made from January 2012 on. Two test countries have too few months for a verdict.

| Guess, three months ahead | Average miss | Gain over today's price (90% interval) | Beats / cannot tell / loses |
| --- | ---: | ---: | ---: |
| Today's price | 10.0% | | |
| Same month last year | 18.1% | −85% (−98 to −74) | 0 / 0 / 40 |
| Today's price plus the usual seasonal change | 9.9% | +0.4% (−1.4 to +1.8) | 8 / 28 / 4 |
| **Pooled model** (the method we froze) | **9.7%** | **+2.5% (+0.7 to +4.1)** | **16 / 19 / 5** |

The miss is a difference of logs, close to a percentage. Each country weighs the same. The interval redraws whole countries and 12-month blocks. The verdicts allow for 40 tests at once (10% false discovery rate).

Two lessons for this project:

- **Last year's price is an easy opponent.** It lost in all 40 countries. Beating it says little. Today's price is the guess to beat.
- **The usual season is not enough by itself.** Added to every price, it gains almost nothing. The model gains because it uses the season less where prices rarely change, and adds recent moves. Without the season, its gain falls to 0.5% (−0.9 to +1.7).

## What makes a market predictable

We named six traits in the plan. Each is known on the day of the forecast. The table compares prices with and without the trait inside the same country.

| Trait | Gain with it | Gain without it | Difference (90% interval) | Countries | Same sign in the first half? |
| --- | ---: | ---: | ---: | ---: | --- |
| Large seasonal swing in the past | +4.8% | −2.1% | +6.9 (+4.0 to +10.2) | 30 | yes |
| Local crop, not imported or processed | +4.8% | −1.7% | +6.5 (+3.9 to +9.2) | 34 | yes |
| Many months without a price change | −1.3% | +5.3% | −6.7 (−8.4 to −5.2) | 37 | yes |
| Large move in the last three months | +4.0% | +0.9% | +3.2 (+1.9 to +4.4) | 38 | yes |
| Food inflation above 30% a year | +6.6% | +2.1% | +4.5 (+1.9 to +6.8) | 5 | yes, but unclear |
| Five or more markets report the food | +3.4% | −2.0% | +5.3 (+2.7 to +8.6) | 17 | **no** |

By the rule in the plan, the last trait does not count. The inflation trait rests on five countries. "Local crop" is read from the name of the food: maize, millet, beans or cassava count, but flour, oil, bread, imported rice and rice without a stated origin do not.

We then counted how many of the first three good signs a price has: local crop, large swing, and prices that move. **This cut was chosen after the test, so treat it as a lead.**

| Good signs | Share of forecasts | Gain (90% interval) |
| --- | ---: | ---: |
| 0 | 20% | −5.5% (−9.3 to −2.7) |
| 1 | 24% | −0.4% (−2.7 to +1.6) |
| 2 | 26% | +3.4% (+1.5 to +4.9) |
| 3 | 29% | **+8.8% (+6.4 to +10.9)** |

A practical rule to test next: forecast only the prices with two or three signs. Use today's price for the rest.

## Currency collapse and inflation

- The main result uses local currency. We looked for months when all prices of a country moved more than five times at once, which means a new currency unit. There was one, in Mauritania in November 2026. We converted the older prices.
- With food inflation above 30% in the past year the gain is 6.6% (1.2 to 10.5), but only 7 countries have enough such months. Below 30% it is 2.3% (0.5 to 3.9). So the result does not depend on inflation crises.
- We also divided each price by the country's own food index. This asks if a food gets dearer than the others. The gain is 1.7% (−0.1 to 3.1). The interval touches zero. Part of the gain is therefore general inflation, not knowledge of one food.

## Attempts to break it

| Check | Gain (90% interval) |
| --- | ---: |
| Season taken from the wrong half of the year | −7.7% (−10.1 to −6.0) |
| Season taken from the right months, same prices | +0.5% (−1.4 to +1.9) |
| Model trained on scrambled outcomes | −0.2% (−0.7 to +0.2) |
| No limit on large misses | +2.5% (+0.7 to +4.1) |
| Percentage error, as in the rest of this project | +1.9% (+0.0 to +3.5) |
| Without markets that rarely change | +4.2% (+2.4 to +5.6) |
| Origins from 2012 to 2019 | +0.6% (−12.2 to +3.2) |
| Origins from 2020 on | +2.9% (+0.6 to +4.8) |
| Wholesale prices, 15 countries | +7.2% (+4.9 to +9.3) |
| One country left out at a time | +2.2% to +2.7% |
| One year left out at a time | +2.2% to +2.6% |

Both placebos fail, as they should. **The weak spot is time.** Before 2020 the average gain is not clear: 21 of 37 countries were above zero, against 26 of 33 after.

The length of the forecast matters too. One month ahead, today's price wins or ties: −0.6% (−1.5 to +0.3). The gain grows to 3.4% at four months and 3.8% at six.

A 10% rise followed 24% of all forecasts. When the model itself predicted a 10% rise it was right 62% of the time, but it caught only 10% of the rises. This is another look made after the test.

## Forecasts on record for 2027

[`forecasts.csv`](../forecasts/world-2027/forecasts.csv) holds **5,958 forecasts for January, February and March 2027**: 1,986 prices in 48 countries, made on 2026-12-30. It covers prices last seen between September and December 2026, with at most five markets per food and country. The model was refitted on all countries for this. Mauritania is left out because its currency unit is unclear.

[`known-prices.csv`](../forecasts/world-2027/known-prices.csv) holds the prices they start from and those of the same months in 2026. SHA-256 of the forecasts: `f897dde93ba0aef1ce911d050e2156518e1a605a41845eba3c167a63beb3c2e4`.

From about May 2027, anyone can score them:

```sh
python tools/world_prices.py fetch --first 2027
python tools/world_staples.py known --day 2027-05-15
python tools/score_forecasts.py prices/world-2027.csv forecasts/world-2027/forecasts.csv --outcomes outcomes.csv | grep -vE "^\| [A-Z]{3} \|"
```

Write the day of the download after `--day`. We expect the forecasts to miss by slightly less than today's price. The expected gain is so small that one quarter can go the other way. It would take several quarters to settle the question.

## Repeat everything

It needs Python 3.11 or later, numpy and pandas, 600 MB of disk and about ten minutes.

```sh
python tools/world_prices.py fetch      # saves the source files in prices/world
python tools/world_prices.py build
python tools/world_staples.py split
python tools/world_staples.py develop   # writes docs/world-staples-method.json
python tools/world_staples.py test      # writes the results and the country table
python tools/world_staples.py explore   # the looks made after the test
python tools/world_staples.py forecast --day 2026-12-30
python tools/world_chart.py
python -m unittest tests/test_world_staples.py
```

The source is updated every week, so a later download can give slightly different numbers. Results: [method](world-staples-method.json), [test](world-staples-results.json), [countries](world-staples-countries.csv), [extra looks](world-staples-extra.json).

## Limits

- **Prices arrive late.** The test assumes that a month's price is known at the end of that month. Many reach the public database one or more months later. A true 90-day warning must look four or five months past the latest price.
- **Today's version of the past.** The database can be corrected later. We cannot see what it said on each date.
- **The test was slightly underpowered.** From the first half we expected to detect an average gain of 2.8% or more. We found 2.5%. The size is uncertain.
- **"Cannot tell" is not "no".** For a typical country the smallest gain we could detect was about 4%, before allowing for many tests at once.
- **Not every country is here.** The World Food Programme works where food is at risk. Rich countries are almost absent, and Brazil is not in the test.
- **Series end.** A price that stops being collected cannot be scored.
- **One simple model.** It uses only past prices and exchange rates. The project's [Brazilian model](brazil-capitals-v2.md) also uses farm and world prices and gains far more there. The two scores are not directly comparable, but earlier links of the chain are the obvious next input.

## Changes from the plan

The traits, the split, the guesses and the score did not change. We added the choice of at most five markets per food, the exclusion of Mauritania from the 2027 file, results for one to six months ahead, and the looks marked as made after the test.

A separate short script in plain Python, sharing no code with the tools, recounted the raw files for Niger and Laos. It matched the misses of today's price, last year's price and the seasonal guess to two decimals. It did not recount the pooled model.

## Earlier work

[Gilbert, Christiaensen and Kaminski (2017)](https://doi.org/10.1016/j.foodpol.2016.09.016) measured seasonal gaps in 193 markets of seven African countries. They warn that common methods overstate the season. That fits our result: the season helped only after strong shrinkage. [Cedrez, Chamberlin and Hijmans (2020)](https://doi.org/10.1016/j.gfs.2020.100438) described seasonal prices in 168 African markets and predicted prices for places and months without data. We read the abstracts of both. A brief search found no public test of these guesses against today's price in this many countries.

Source of all prices: World Food Programme Price Database, via the Humanitarian Data Exchange, downloaded on 2026-12-30, [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/). We selected, converted and summarised them.

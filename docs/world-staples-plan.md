# Plan: staple food forecasts outside Brazil

Written on 2026-12-30, before any forecast error was computed. At this point only coverage had been counted: which countries, foods and months have prices.

## Question

In how many countries does a simple public method beat "the price will stay the same" for staple foods three months ahead? What makes a market predictable?

## Data

The World Food Programme price database, published by the Humanitarian Data Exchange under [CC BY-IGO](https://data.humdata.org/dataset/global-wfp-food-prices). It holds monthly prices by market and food.

- Foods: cereals and tubers, pulses and nuts, oils and fats. Food aid items and prices the source marks as forecasts are out.
- A series is one food, unit, currency and price type in one market. It needs 60 monthly prices.
- A country uses retail prices. It uses wholesale prices only if it has fewer than five long retail series.
- A country counts if it has at least 24 months from January 2012 with three or more prices that can be scored.
- No gap is filled.

## Two halves

The countries that qualify are sorted by code and shuffled with `numpy.random.default_rng(20261230)`. The first half is for development. Every choice is made there. The second half is scored once, after the choices are committed.

## Guesses

All start from the latest price at month `t` and aim at month `t+3`.

1. **Today's price.** The guess to beat.
2. **Same month last year.**
3. **Today's price plus the usual seasonal change.** The change from `t` to `t+3` in earlier years, for that food in that country. It takes the median across markets in each year, then the mean across years. At least three earlier years are needed. Six versions compete on the development half: with or without the average trend, and three strengths of shrinkage toward zero (`years / (years + k)`, `k` = 0, 3, 10).
4. **One pooled model.** One linear equation for all countries. It sees the seasonal change, the average trend, recent changes in that market, in that food and in all foods of the country, the gap to other markets, the distance from the past-year average, the change in the exchange rate, last year's change over the same months, and the share of months without any change. Two fits compete: least squares and least absolute error. It is refitted each year on targets already known by then. It is trained on development countries only, so it never sees a price from a test country. In the development half, each country is predicted by a model that did not see it.

The better of 3 and 4 on the development half becomes **the method**. It is the one that answers the question.

## Score

The miss is the absolute difference between log prices. A miss above 1 (a factor of 2.7) counts as 1, so one typing error cannot decide a country. Foods weigh the same within a country and month, months weigh the same within a country, and countries weigh the same in the world result. The gain is the percentage of today's miss that disappears.

- **World result:** mean gain over test countries, with a 90% interval that redraws whole countries and 12-month blocks of the calendar, the same blocks for all countries.
- **Country verdict:** 12-month blocks, a t distribution with one degree of freedom less than the number of blocks, and a 10% false discovery rate over the test countries. A country with under 36 scored months gets no verdict. The three verdicts are "beats", "loses" and "cannot tell".

## Currency collapse and inflation

- A change of more than five times in one month, in the median of all series of a country and currency, is read as a new currency unit. Earlier prices are converted. Every case is listed.
- The main result uses local currency. Origins are also split by food inflation in the past 12 months, above or below 30%.
- A second version divides each price by the country's own food price index. It asks whether a food will become dearer than the others, so general inflation cannot help.

## Tests meant to break the result

- **Wrong season.** The seasonal change is taken from six months away. The gain should vanish.
- **Scrambled past.** The pooled model is trained on outcomes from random other months of the same country. The gain should vanish, apart from any average trend.
- Leave one country out, leave one year out, without the cap, percentage error as in the rest of this project, without markets where most months show no change, wholesale prices, and 6-month blocks.

## What makes a market predictable

Six traits, known at the forecast date, with the direction we expect:

| Trait | Expected gain |
| --- | --- |
| Large seasonal swing in the past | higher |
| Many months without a price change | lower |
| High recent food inflation | higher |
| Large move in the last three months | higher |
| Local grain, tuber or pulse, not an imported or processed food | higher |
| Five or more markets report the food | higher |

A trait counts only if it has the same sign in both halves and its 90% interval, over countries, leaves out zero in the test half.

## What would change our mind

We would say simple methods do not travel if the world interval includes zero, or if fewer than a quarter of the test countries with a verdict beat today's price. If the wrong season gains as much as the right one, the gain is not seasonal.

The smallest gain the test can detect will be computed from the development half and written down before the test half is opened.

## Forecasts on record

After the test, the method is refitted on all countries and used once for January, February and March 2027, for series with a price from September 2026 or later. The file is dated and follows the project's format. Nobody can score it before those prices are published.

## The two halves as drawn

Development: 42 `AFG AGO BDI BGD BOL CAF CIV COL DJI DOM EGY GHA GIN GMB GTM HTI IND IRQ KGZ KHM LBN LBR MDG MEX MLI MNG MOZ NIC PAK PAN PER PRY RUS RWA SEN SSD SWZ TJK TUR UKR YEM ZMB`

Test: 42 `ARM BEN BFA BTN CHN CMR COD COG CPV ECU ETH GNB HND IDN JOR JPN KAZ KEN LAO LBY LSO MDA MMR MRT MWI NAM NER NGA NPL PHL PSE SDN SLE SLV SOM SYR TCD TGO TLS TZA UGA ZWE`

# Plan: food price warnings 90 days ahead, around the world

Written on 30 December 2026, before any forecast error, warning or saving was computed here. We had looked only at coverage: which countries, foods and months have prices, and how late they arrive.

## Question

Can public data warn of a food price jump 90 days ahead, better than knowing how often prices usually jump in that place? Where can it, where can it not, and is the warning worth anything to someone who buys ahead?

## Data and what was known when

| Input | Source | Used up to |
| --- | --- | --- |
| Staple prices by market | World Food Programme, on the Humanitarian Data Exchange, CC BY-IGO | the latest month published for that country |
| World prices of grain, oilseeds and crude oil | World Bank Pink Sheet | the month before the forecast |
| Rain on cropland and vegetation health | FAO ASIS, by province, averaged over the country | the month before the forecast |
| Exchange rate | the rate the World Food Programme used for each price | same month as the prices |
| General consumer prices | FAOSTAT, official values only | results only, never a forecast input |

- Series are selected as in the [plan for staples outside Brazil](world-staples-plan.md): 60 or more monthly prices, retail where there are at least five retail series, else wholesale.
- **Delay.** On 30 December 2026, a country's latest usable month is the last one with prices for at least 30% of its series that were active in the past year. That gives a delay of 0 to 3 months. Every past forecast for that country is made with the same delay. A country with no usable month since September 2026 gets a delay of one month in the test and no new forecast.
- **Target.** Three months after the forecast month. With a one-month delay that is four months after the latest price. A rise is measured from the latest published price.
- We know today's delay, not past delays. We also use world, rain and vegetation figures as they stand now, after revision.

## Years

- **Development:** targets from January 2016 to December 2022. All choices are made here.
- **Final years:** targets from January 2023 on. They are scored once, after the choices are committed.
- Models are refitted at the start of each year on outcomes known by then.

## What each forecast says

For each food in each market: the middle price, a 50% and a 90% range, and the chance of a rise of at least 10% and at least 25%.

**Warnings.** The guess to beat is the usual rate: how often this food rose that much in this country over the same number of months, using only the past, pulled toward the country and world rates when the record is short. Two versions compete in development: the whole past, or the latest 36 months. The better one is the guess to beat, so high inflation gives no free credit. Candidates:

1. Usual rate in the same season.
2. Momentum: recent changes of this price and this food.
3. The gap from the seasonal trend, the idea behind the ALPS alert that the World Food Programme uses.
4. One equation for all countries, with prices only, then with outside drivers.
5. Boosted trees for all countries, with prices only, then with outside drivers.

**Middle price.** The guess to beat is no change. Candidates: same month last year, usual season, momentum, one equation, boosted trees, the last two with and without outside drivers.

**Ranges.** Past changes of the same food and country, against quantile trees.

The candidate with the best average over countries in development becomes the method. Outside drivers stay only if they help in development.

## Score

- Warnings: Brier skill, the share of the usual rate's squared error that disappears. Middle price: share of the average miss that disappears, misses capped at a factor of 2.7. Ranges: pinball loss, and how often the price fell inside.
- Foods weigh the same within a country and month, months within a country, countries within the world.
- **World:** 90% interval that redraws countries and 12-month blocks of the calendar together.
- **Country:** 6-month blocks, t distribution with one degree of freedom less than the number of blocks, 24 months or more, 10% false discovery rate. The method "works" in a country if it passes in the final years with a gain above zero and also gained in development.
- **Food in a country:** trusted if the country passes and that food also gained in the final years, over 24 months or more.
- **After general inflation:** the same test on prices divided by the consumer price index, with a usual rate computed the same way.

## Tests meant to break it

- **Wrong time.** Each forecast is moved by 12 or more months within its own series. What skill is left comes from knowing the place, not the moment.
- **Scrambled past.** The model learns from outcomes of random other months of the same country.
- **Unseen country.** Each country is forecast by a model that never saw it.
- Leave out each year, leave out each country, and leave out markets where most months show no change.
- False alarms of our own verdict: how many countries "pass" with the wrong-time forecasts.

## What it is worth

A buyer needs one month of food in the target month. The buyer can pay the shelf price now or wait. Money and storage cost 5% over the three months (also 0% and 10%). Prices are after general inflation. The rule buys now when the forecast says the price will rise by more than the cost. We compare the saving with never buying ahead, always buying ahead, and a perfect forecast, for each country, as a share of the money spent on that food. The [Brazilian study](warning-worth-plan.md) gives the household view.

## Smallest effect

The half-width of each interval is the smallest gain that test can tell from zero. In development the 90% interval of the main figure, the world skill of the 10% warning, was 1.6 points wide on each side over 84 months. The final years have about 47 months, so we expect about 2 points. A world gain under 2% would be too small to see.

## What would change our mind

- If the world interval includes zero, or fewer than a quarter of the countries tested pass, we say that warnings do not work in general and name the places where they do.
- If the wrong-time forecasts keep more than half of the gain, we say that the method knows places, not moments.
- If the rule saves no more than the better of never and always buying ahead, we say the forecast has no use for buyers, even where it has skill.

## Changes before the final years

Made on 30 December 2026, after the development scores and before any final-year score.

- **The 25% jump.** Averaging the gain over countries broke down in development. In a few countries such jumps almost never happen, the usual rate's error is close to zero, and one false alarm there outweighs all other countries. For this target only, the method and the guess to beat were chosen by the gain on the average error of all countries. We report both figures. By the first measure, boosted trees lost 23% to the recent rate and only the same-season rate gained anything. By the second they gained 7%.
- **Unconfirmed currency changes.** Mauritania's November 2026 prices came in the old currency, ten times too high. A change of unit under three months old is now dropped until later months confirm it. This was seen in the coverage check, not in a score.
- **What was chosen.** Boosted trees with outside drivers for the 10% jump, the middle price and the ranges. Boosted trees with prices only for the 25% jump. The guess to beat is the whole past for 10% and the latest 36 months for 25%. All scores are in [`world-warnings-results/development.json`](world-warnings-results/development.json).

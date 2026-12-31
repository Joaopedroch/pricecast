# Plan: estimate today's price first, then warn

Written on 31 December 2026, before any new error was computed. Before writing it we did three things: repeated the published figures below, counted how many forecasts can be scored, and looked at which sources exist and how late they arrive.

## Question

The [90-day warnings](world-warnings.md) start from the latest published price, which can be three months old. In 37% of the warnings the price had already risen 10% by the month of the forecast. If we estimate the current price first, do warnings get better at catching rises that are still ahead of the buyer?

## Starting point, repeated

| Warnings of 50% or more, 410,459 forecasts | On record | Repeated today |
| --- | ---: | ---: |
| Right, counted from the month of the forecast | 47% | 46.9% |
| Share of the rises still to come that they caught | 26% | 26.4% |
| Price already up 10% by the month of the forecast | 37% | 37.1% |

## Words

- **Latest month:** the last month with published prices in a country. **Forecast month:** the month the forecast is made. The gap between them is the delay, 0 to 3 months. Each country keeps the delay it had on 30 December 2026, in every year of the test.
- **Target month:** three months after the forecast month.

## Target

**The observed price in the target month against the observed price in the forecast month.** A rise is 10% or more. A forecast is scored only when both prices were observed. An estimate is never used to score anything.

## What each method may see

Prices of a country up to its latest month. Prices of other countries up to their own latest month. World prices, rain and vegetation up to the month before the forecast. A model is refitted every January on outcomes published by then. The outcome of a price estimate counts as known only after the delay of that country has passed once more.

**The World Bank's estimates.** [Its file](https://microdata.worldbank.org/index.php/catalog/4483) may estimate past months again using later prices. That history would leak the future into a replay. It enters the test only if dated past versions exist for most months from 2016 to 2026. If not, our own estimate is built only from what was public at each date. If its terms allow, we then compare the two only on forecasts recorded from now on.

**Exchange rates** come only from the price file. The monthly file of the International Monetary Fund arrives about as late as the prices. The United Nations page says its history download is suspended.

## Years

- **Choice:** target months from January 2016 to December 2022. Every choice below is made here and committed.
- **Final test:** target months from January 2023 on. **These years are not unseen.** We scored other forecasts on them in earlier work, and the question itself comes from what we saw there. The forecasts on record for 2027 are the only clean test.

## Step 1: the estimate of the current price

Error: the average absolute difference of logs between the estimate and the observed price in the forecast month, capped at a factor of 2.7. Only countries with a delay of one month or more count.

Guess to beat: the last published price, unchanged. Candidates:

1. The usual move of that food over those months of the year, shrunk when the record is short.
2. One equation for all countries, with the inputs of the current system.
3. Boosted trees with the same inputs.
4. Boosted trees with those inputs and the extra ones: the usual move over the gap and over the next three months, world prices since the latest month, and recent moves in nearby countries that publish sooner.

The best average over countries in 2016 to 2022 is used in step 2.

## Step 2: the warnings

All methods give a chance for the same forecasts.

| Method | What it is |
| --- | --- |
| Usual rate | How often that food rose 10% in three months in that country, in the past only. Whole past or latest 36 months, whichever is harder to beat in 2016 to 2022 |
| Current system | The published method, number unchanged |
| Current system, rescaled | The same number, moved to the new target by one equation fitted on its own past forecasts. It cannot change much in the ranking. It stops us from winning only because the old number answered another question |
| Retrained | The same trees and the same inputs, trained on the new target |
| Retrained, extra inputs | The same, plus every extra input the estimate uses |
| Estimate then forecast, added | The better retrained model plus the estimate: the expected move since the latest month, and the chances that the price has already moved up or down 10% |
| Estimate then forecast, replaced | Trees trained on real current prices, then given the estimated price in their place |

Estimates used to train step 2 are themselves forecasts made in earlier years, never fitted values. The better of the last two in 2016 to 2022 is **the method**. The better of the two retrained models is **the retrained model**.

## Score

- **Main score:** Brier score, as the share of error that disappears. Foods weigh the same in a country and month, months in a country, countries in the world. The 90% interval redraws countries and 12-month blocks of the calendar. A block keeps all foods and all countries of those months together, so prices that move together stay together.
- **Warnings at the same number.** The current system warns at 50% or more. Every other method warns on its highest chances until it has given the same weighted number of warnings. We report the share that were right, the share of rises caught, and the share where the price was already up 10%.
- **By age** of the latest price (0, 1, 2 and 3 months) and **by country**, with 24 months or more. Countries: 6-month blocks as in the earlier work, 12-month blocks beside them, 10% false discovery rate.

## Success and failure

The estimate **passes** if, in the final years, its error is lower than that of the unchanged price and the whole 90% interval is above zero.

**The idea succeeds only if all of these hold in the final years:**

1. The estimate passes.
2. The method beats the usual rate, the current system, and the current system rescaled, each with the whole 90% interval above zero.
3. The method beats the retrained model with the whole 90% interval above zero. If not, the extra step is not needed.
4. At the same number of warnings, the share that were right is at least 3 points above the current system, with the whole 90% interval above zero.

If any of them fails, the answer to the question is no, and we say which one failed.

**If 3 fails and the retrained model itself meets 2 and 4,** we say that the target mattered and the estimate did not. The retrained model is then the one to use.

The intervals for a country and for each check are not success rules.

## Tests meant to break it

- Forecasts moved by 12, 18, 24 and 30 months inside their own series. This must lose the gain.
- Outcomes of other months given to the model.
- Whole countries left out of both steps. Each country and each year left out of the score.
- **Bad readings.** One wrong price that corrects itself looks like a move we foresaw. So we score the shared move of five or more markets, and we score prices smoothed over three months.
- Markets where most months show no change left out.
- One headline number recomputed from the raw files with separate code.
- A reviewer that has not seen our conclusion.

## What goes on record

If the idea succeeds, forecasts from the method. If only the retrained model meets 2 and 4, forecasts from that model. If neither, none. They go in a new folder with their scoring rule. No forecast already on record is touched.

## Added after the source check, before any score was seen

Written on 31 December 2026. Models for the years up to 2022 were already training. No error had been computed or read.

**Dated versions of the World Bank file exist.** Its catalogue keeps 113 of them, from 6 June 2023 to 14 December 2026, free and without a login. We found none before June 2023 in the places we could reach. The Internet Archive was not reachable. The current file does rewrite the past: between the versions of June 2023 and December 2024, 81% of the estimates for the same months up to 2022 moved by more than 1%, and 31% by more than 10%.

So the World Bank's numbers cannot be used to choose or train anything. They can be compared fairly from June 2023 on:

- For each forecast month, take the last version dated at least four days before the end of that month. Never a later one.
- Match a market and food only when their own observed price in that version follows ours up to a constant (12 or more shared months, typical gap under 1%), looking only at months published by then.
- Their estimate of the current price is our latest published price plus their move from that month to the forecast month, both read from the same version.
- **Comparison A:** average error of the unchanged price, our estimate and theirs, on the same prices.
- **Comparison B:** their move put in place of ours in "estimate then forecast, replaced", which was trained on real prices and needs no new training.
- These comparisons are reported whatever they show. They are not part of the success rule, because they cover fewer countries and months.

**Delays.** The change log of the Humanitarian Data Exchange shows how late each country's prices really were in past years. We will compare it with the single delay used here and report the difference. Its dates for 2023 are known to be wrong for many countries.

# If we estimate today's price first, do warnings get better?

**No.** We can estimate today's price a little better than "the last published price, unchanged" (2.3% less error, 90% interval 1.6 to 3.0). But that estimate did not improve the warnings. A model that was simply retrained on the right question, with no estimate, did as well: adding the estimate made its error 0.4% larger, a difference that could be chance (−1.1 to 0.1 in gain). At the same weighted warning rate, 49% were right with the estimate, 49% with retraining alone, and 47% with the current system. Our [plan](current-price-plan.md), written before any score, asked for at least 3 points more than the current system. We got 2. So by our own rule the idea failed, and **no new forecasts go on record**.

These are results for 2023 to 2026, years this project had already looked at. They are not unseen years. **No person has checked them yet.**

![Of every 100 warnings, how many were followed by a further rise](../assets/current-price-warnings.svg)

## Who can use this, and what to do differently

- **People who build price forecasts.** Skip the step that estimates today's price. Train on the question the buyer has: the price in three months against the price *now*, not against the last published one. In this test, that did as well with less work. It is still a lead and not a finished answer, because it missed our bar too.
- **Food aid planners and school meal buyers.** Nothing changes yet. Keep using the [90-day warnings](world-warnings.md) as one hint among others, and only for what they say: the rise since the last published price, which can be three months old. About half of them are not followed by a further rise of 10%.
- **Do not drop a warning only because your market is already up.** We thought we had found that rule, and it did not hold. See [below](#a-tempting-rule-that-did-not-hold).

## What was tested

- **Prices:** the same World Food Programme data and the same 410,459 forecasts as the [current system](world-warnings.md). Before changing anything we repeated its figures: 46.9% right, 26.4% of rises caught, 37.1% already up 10%.
- **Target:** the observed price in the target month against the observed price in the month of the forecast. A rise is 10% or more. Our estimate is never used to score anything.
- **Delay:** each country keeps the delay it had on 30 December 2026, 0 to 3 months, in every year.
- **Choice:** every method was chosen on 2016 to 2022 and [committed](current-price-results/choices.json) before 2023 to 2026 was scored.
- **The method:** boosted trees estimate how far the price has moved since the last published one. That estimate then goes into the retrained model.

### The estimate alone

It did better than the unchanged price in 41 of 51 countries. In 18 of them the gain passed our test for many countries (11 with 12-month blocks). The typical miss fell from 8.6% to 8.3%, in logs. That is a small step.

**It hardly dares to move.** Real prices moved about eight times as much as the estimate did. The price was already up 10% in 14% of the cases. The estimate said so in 0.03% of them.

| Age of the last published price | Less error than "unchanged" | 90% interval |
| --- | ---: | ---: |
| One month | 2.3% | 1.4 to 3.2 |
| Two months | 2.9% | 1.6 to 4.4 |
| Three months | 1.8% | 0.2 to 3.8 |
| Prices smoothed over three months | −0.6% | −1.9 to 0.5 |

**The last row is a warning.** When we smooth the prices, the gain is gone. So part of it may be single odd readings that corrected themselves. The shared move of five or more markets, which one bad reading cannot change, still gained 2.9% (0.5 to 4.5).

### The warnings

Less error is measured with the Brier score. Each method warns on roughly 12.26% of forecasts after weighting. Each country and month gets equal weight, divided equally among foods and then among their markets. The raw counts differ. The current system issued 50,583 warnings, retraining alone issued 49,292 and adding the estimate issued 49,729.

| Method | Less error than the usual rate | Right | Rises caught | Already up 10% |
| --- | ---: | ---: | ---: | ---: |
| Usual rate | | 39% | 22% | 26% |
| Current system | 0.5% (−2.6 to 2.5) | 47% | 26% | 37% |
| Current system, rescaled to the new question | 3.7% (1.4 to 5.8) | 47% | 27% | 37% |
| Retrained, no estimate | **5.7%** (3.9 to 7.7) | 49% | 28% | 32% |
| **Estimate, then forecast** | 5.3% (3.6 to 7.1) | 49% | 28% | 32% |

| Estimate, then forecast, against | Less error | 90% interval |
| --- | ---: | ---: |
| The current system | 4.6% | 2.8 to 6.9 |
| The current system, rescaled | 1.6% | 0.1 to 2.9 |
| **The retrained model** | **−0.4%** | **−1.1 to 0.1** |

**What the plan asked for:**

| Rule | Met? |
| --- | --- |
| 1. The estimate beats the unchanged price | Yes |
| 2. The warnings beat the usual rate and the current system, also rescaled | Yes |
| 3. They beat the retrained model | **No** |
| 4. At least 3 points more warnings are right than now | **No:** +2.1 (−0.8 to 4.8) |

The retrained model meets rule 2 but not rule 4: +2.4 points (0.1 to 4.6). The plan puts it on record only if it meets both. So it does not go on record either.

**The fourth rule depends on the delay.** We gave each country the delay it has today. In the past, prices were often later. When we rebuilt everything with those longer delays, both models cleared rule 4: +4.0 points for retraining (1.8 to 6.3) and +3.6 with the estimate (1.2 to 5.7). Rule 3 failed again, at 0.0% (−0.5 to 0.5). So "the estimate adds nothing" is a firm result. "Retraining is not enough" is not. The plan fixed the main test before we saw any of this, so the verdict stays.

### By age of the last published price

We matched the weighted warning rate within each age group and measured the share of warnings that were right.

| Age | Forecasts | Current system | Retrained | Estimate, then forecast |
| --- | ---: | ---: | ---: | ---: |
| Same month, 2 countries | 18,074 | 60% | 61% | 52% |
| One month | 255,825 | 53% | 54% | 54% |
| Two months | 77,478 | 35% | 40% | 37% |
| Three months | 59,082 | 37% | 43% | 42% |

We hoped the estimate would help most where prices are oldest. It did not. Against retraining, its error was 1.0% higher at two months (0.3 to 2.8) and 0.7% higher at three (−0.3 to 2.3).

### By country

With at least 24 months and a correction for testing many countries, the new warnings beat the usual rate in 17 of 53 countries, and the retrained model in 18. With 12-month blocks these fall to 8 and 7. **In no country could we show that the estimate beat retraining.** Every country is in [this table](current-price-results/countries.csv).

## Attempts to break it

| Check on "estimate, then forecast" | Against the usual rate | Against retraining |
| --- | ---: | ---: |
| Main result | 5.3% | −0.4% |
| Countries neither step ever saw | 5.0% (2.8 to 7.0) | −0.5% |
| Prices smoothed over three months | 5.9% | −0.6% |
| Shared move of five or more markets | 11.3% | −0.6% |
| Without markets where most months show no change | 5.1% | |
| One country left out at a time | 5.0% to 5.5% | |
| One year left out at a time | 5.0% to 5.7% | |
| Longer past delays | | 0.0% (−0.5 to 0.5) |
| Trained on scrambled months | 1.8% (0.5 to 3.0) | |

**One planned placebo did not behave.** We moved the forecasts by 12, 18, 24 and 30 months. The plan said the gain must vanish. At 18 and 30 months it did. At 12 and 24 months it stayed (6.4% and 3.3%). That placebo wraps around, so it also hands out forecasts made *later* than the month scored, and those have seen it. We then used only forecasts that were truly 12 or 24 months old. The gain was gone: −0.3% (−3.7 to 2.0) and 0.0%. This second version was added after the result.

**Scrambled months keep 1.8 points,** so that test is not a clean zero either. It keeps the usual level of each place, and it can borrow outcomes from later years. Part of the gain is simply a better usual rate. A usual rate counted for the same season gains 1.8% on its own, and the new warnings still gain 3.6% over it.

**Were prices later in the past?** Often, yes. The [public change log](https://data.humdata.org/dataset/global-wfp-food-prices) shows that, on average over 48 countries, the newest price was older than the delay we used in 38% of past months. The typical delay was longer in 16 of the 48. The log for November 2022 to December 2023 is unreliable, so we left it out.

### A tempting rule that did not hold

We looked for a simple use of the current price. At first there seemed to be one: warnings were right 51% of the time where the price had not yet risen 10%, and 41% where it had. That can come from one bad reading. A price that is too high by mistake ends one rise and starts the next fall. So we checked in ways that a single reading cannot fool, or much less.

| Warnings of the current system, split by the move already seen | Not yet up 10% | Already up 10% | Difference in points |
| --- | ---: | ---: | ---: |
| The price itself | 51% | 41% | 10 (5 to 15) |
| The same, later rise measured on smoothed prices | 47% | 46% | 1 (−4 to 8) |
| Both on smoothed prices | 47% | 46% | 1 (−4 to 8) |
| Other markets in the country, same food | 44% | 52% | −8 (−14 to 0) |

The rule vanished, and with the other markets it turned around. **So we do not recommend it.** The same thing happened to a second look. With the true price of the forecast month, the model seemed to gain 2.7% over retraining (1.4 to 3.7). On smoothed prices that became −0.7% (−2.1 to 0.3). We cannot say that knowing today's price would help.

All looks in this section were added after the main result.

### Second checks

**A separate count.** A script in plain Python, sharing no code with the tools, read the raw price files and counted the outcomes again. It found the same 410,459 forecasts, the same shares of right warnings (47.0%, 49.5% and 49.1%) and the same gains (5.3%, 5.7% and −0.4%). It used the saved forecasts and did not train the models again. Its 47.0% is our 46.9% with rises of exactly 10% counted.

**An automated review.** A separate automated reviewer checked the code and the data before it saw our conclusion. It was not a person. It reached the same verdict on all four rules. It trained two models again for 2024 and got the same forecasts, and it found no use of unpublished prices in training. It also found these problems:

- The tempting rule above, and the look at a perfect price. We had both in our draft as advice. We checked them, agreed, and took them out.
- The estimate added nothing even to a model told that the price had not moved at all (−0.1%, −0.5 to 0.2).
- An error in our World Bank comparison. We treated markets without a match as "no move". It is fixed, and the numbers below are the new ones.
- A small leak from the earlier work. In one input, a country with a short delay can see the outcomes of slower countries a little early. In the month it tested, this moved six inputs by 0.003 at most. We left it, because it is the same for every model.
- Rule 2 is narrow. With 6-month blocks, the gain over the rescaled current system could be zero.
- Rule 4 depends a little on how countries are weighed. In its versions the method gained 2.0 to 2.3 points and retraining 2.0 to 2.9. None reached 3.

## The World Bank's estimates

The World Bank publishes [monthly estimates](https://microdata.worldbank.org/index.php/catalog/4483) for similar markets. **Today's file cannot be used to test the past.** It rewrites old months: between the versions of June 2023 and December 2024, 81% of the older estimates moved by more than 1%, and 31% by more than 10%. But the catalogue keeps 113 dated versions, from June 2023 on. So for each month we used only a version that already existed.

| June 2023 to November 2026 | Prices | Ours, against "unchanged" | Theirs, against "unchanged" |
| --- | ---: | ---: | ---: |
| All matched prices, 30 countries | 107,174 | 2.8% (1.6 to 4.2) | −25% (−40 to −14) |
| Only where their file held the same latest price, 11 countries | | 5.8% (2.7 to 9.0) | −41% (−78 to −18) |

Their move, added to our last published price, was further from the truth than no change at all. Putting it in place of ours made the warnings worse by 2.2% (1.1 to 3.5).

**This does not mean their data is bad.** It was built to fill gaps in a price history, not for this use. Our replay also reads corrected prices, which they did not have. We could match only part of the prices, and only 41% of those had our latest month as a surveyed price in their file. The fairest comparison covers just 11 countries. So we do not claim that our estimate is better in general. Their estimates were never used to choose or train anything, and none of their data is stored here.

## What this rules out, and what it does not

- **Ruled out, with these data:** that this estimate, added to a retrained model, brings a gain worth having. The top of the interval is 0.1%.
- **Not ruled out:** that a better source for today's price would help. We could not show it, even with the true price.
- **Not settled:** whether retraining alone is worth it. It beat the current system's error by 4.9% (3.1 to 7.5), and missed our bar for warnings under the planned delays.
- **Also learned:** counted from the month of the forecast, we cannot show that the current system's *number* beats the usual rate (0.5%, −2.6 to 2.5). Its *ranking* still does: 47% of its warnings are right, against 39%. The number answers another question, the rise since the last published price. Read it that way.

## Limits

- **2023 to 2026 are not unseen.** This question came from what we saw in those years.
- **This is a replay.** We used today's version of the World Food Programme's prices. Later corrections are not undone.
- **A forecast is scored only when a price exists both in its month and in the target month.** Places that stop reporting are missing, and those may be the ones in trouble.
- **Four years hold few separate price shocks.** The intervals redraw countries and 12-month blocks, so foods and months that move together stay together. That helps only as far as four years can.
- **Each country has one delay,** so the table by age also compares different countries.
- **A few countries weigh a lot.** South Sudan and Sudan hold about a fifth of the new warnings.
- **The overall comparison matched the weighted warning rate across all four years.** That compares rankings. It is not a cutoff someone could have set in advance.
- **Exchange rates were left out.** The monthly file of the International Monetary Fund arrives about as late as the prices.
- **We tested one family of models.** Another kind of estimate could do better.

## Repeat everything

First build the data of the [current system](world-warnings.md#repeat-everything), with its forecasts. Then:

```sh
python tools/world_current.py build
python tools/world_current.py fit --span dev && python tools/world_current.py choose
python tools/world_current.py fit --span final
python tools/world_current_test.py checks && python tools/world_current_test.py report
python tools/world_current_chart.py
python -m unittest tests.test_world_current tests.test_world_current_score
```

The two side checks:

```sh
python tools/world_bank_compare.py fetch     # about 3.3 GB
python tools/world_bank_compare.py match && python tools/world_bank_compare.py report
python tools/world_delays.py log && python tools/world_delays.py build
python tools/world_current.py fit --span dev --folder prices/world-late
python tools/world_current.py fit --span final --folder prices/world-late
python tools/world_delays.py report
```

All results are in [`current-price-results/`](current-price-results). The sources change every week, so a later download gives slightly different numbers. On our machine the World Bank's commodity price file refused Python's download, and we saved it with `curl` instead.

## Sources

Opened on 30 and 31 December 2026: [World Food Programme prices](https://data.humdata.org/dataset/global-wfp-food-prices) (CC BY 3.0 IGO, via the Humanitarian Data Exchange; we selected, converted and summarised them) · its [change log](https://data.humdata.org/) · [World Bank Pink Sheet](https://www.worldbank.org/en/research/commodity-markets) · [FAO ASIS](https://www.fao.org/giews/earthobservation/) rain and vegetation · World Bank estimates: Andrée, B. P. J. (2021). *Monthly food price estimates by product and market*, WLD_2021_RTFP_v02_M, dated versions from June 2023 to December 2026. Washington, DC: World Bank Microdata Library. https://doi.org/10.48529/2ZH0-JF55 (CC BY 4.0; we only computed summaries from it).

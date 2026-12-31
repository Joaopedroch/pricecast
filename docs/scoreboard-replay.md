# PriceCast scoreboard: replay of the past

> **These are not real forecasts.** They were written today, dated in the past and scored with the code of the real scoreboard, to test it. The simple rule expects half of the last monthly change again. The copy repeats today's price and the range of the past, so it must tie. One edit and six deletions were made on purpose.

**4,290 forecasts on record, 4,290 with a result.** 7 forecasts changed or removed since the first commit. The scores below use the first version.

Checked on 30 December 2026 (UTC). [How the scoreboard works](scoreboard-guide.md).

## How far off were they?

The average distance from the published price. Lower is better. A useful forecast beats all three guesses.

| Model | Forecasts | Months | Forecast | Today's price | Usual season | Last year |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Copy of today | 1,430 | 143 | 5.20% | 5.20% | 5.39% | 13.97% |
| Simple rule | 1,430 | 143 | 4.88% | 5.20% | 5.39% | 13.97% |
| v2 model | 1,430 | 143 | 3.84% | 5.20% | 5.39% | 13.97% |

How many points the forecast gained, and whether luck could explain it:

| Comparison | Gain | 95% range | Verdict |
| --- | ---: | ---: | --- |
| Copy of today against today's price | +0.00 | +0.00 to +0.00 | no clear difference |
| Copy of today against usual season | +0.19 | -0.21 to +0.63 | no clear difference |
| Copy of today against last year | +8.77 | +6.74 to +10.89 | better |
| Simple rule against today's price | +0.32 | +0.15 to +0.50 | better |
| Simple rule against usual season | +0.51 | +0.12 to +0.92 | better |
| Simple rule against last year | +9.09 | +6.93 to +11.31 | better |
| v2 model against today's price | +1.37 | +0.96 to +1.79 | better |
| v2 model against usual season | +1.55 | +1.10 to +2.03 | better |
| v2 model against last year | +10.14 | +7.79 to +12.51 | better |

### Price jumps

| Model | Jumps | Caught | Missed | False alarms |
| --- | ---: | ---: | ---: | ---: |
| Copy of today | 161 | 0 | 161 | 0 |
| Simple rule | 161 | 3 | 158 | 0 |
| v2 model | 161 | 69 | 92 | 64 |

## Are the ranges honest?

An 80% range should hold the real price 8 times in 10.

| Model | Covered | 95% range | Verdict |
| --- | ---: | ---: | --- |
| Copy of today, 80% range | 78.4% | 73% to 83% | fits the claim |
| Simple rule, 80% range | 80.8% | 76% to 85% | fits the claim |
| v2 model, 80% range | 78.4% | 74% to 82% | fits the claim |

The interval score is the width of the range plus a fine for each miss, in percent of the price. Lower is better: a good range is narrow and rarely wrong. History is the score of a range made only from past price changes. A skill of 0% is a tie with it.

| Model | Interval score | History | Skill |
| --- | ---: | ---: | ---: |
| Copy of today, 80% range | 29.7 | 29.7 | 0% |
| Simple rule, 80% range | 28.2 | 29.7 | +5% |
| v2 model, 80% range | 22.7 | 31.3 | +28% |

## Are the chances right?

The Brier score is the squared gap between the chance given and what happened (1 for a jump, 0 for none). Lower is better: 0 is perfect, and saying 50% every time gives 0.25. History is the score of always giving the share of past jumps.

| Model | Forecasts | Brier score | History | Skill |
| --- | ---: | ---: | ---: | ---: |
| Copy of today, rise of 10% | 1,430 | 0.101 | 0.101 | 0% |
| Simple rule, rise of 10% | 1,430 | 0.0948 | 0.101 | +6% |
| v2 model, rise of 10% | 1,190 | 0.0732 | 0.104 | +29% |

When a model says 30%, it should happen about 3 times in 10:

<details>
<summary>Copy of today, rise of 10%</summary>

| Chance given | Forecasts | Average | Happened |
| --- | ---: | ---: | ---: |
| 0% to 5% | 120 | 4.4% | 10.0% |
| 5% to 10% | 703 | 6.9% | 9.7% |
| 10% to 25% | 607 | 16.2% | 13.3% |

</details>

<details>
<summary>Simple rule, rise of 10%</summary>

| Chance given | Forecasts | Average | Happened |
| --- | ---: | ---: | ---: |
| 0% to 5% | 327 | 3.3% | 5.2% |
| 5% to 10% | 489 | 7.0% | 8.0% |
| 10% to 25% | 586 | 14.8% | 15.9% |
| 25% to 50% | 25 | 32.4% | 36.0% |
| 50% to 100% | 3 | 73.8% | 100.0% |

</details>

<details>
<summary>v2 model, rise of 10%</summary>

| Chance given | Forecasts | Average | Happened |
| --- | ---: | ---: | ---: |
| 0% to 5% | 743 | 1.4% | 2.3% |
| 5% to 10% | 144 | 7.1% | 8.3% |
| 10% to 25% | 175 | 15.8% | 23.4% |
| 25% to 50% | 89 | 35.2% | 39.3% |
| 50% to 100% | 39 | 64.0% | 76.9% |

</details>

## Forecast by forecast

Changes are measured from the last price known on the day of the forecast. In the strips, the bar is the range, the dot is the forecast and the vertical line is no change. The diamond is the real result.

<details>
<summary>Copy of today, November 2026: 10 forecasts</summary>

| Forecast | Change | Range | Chance of +10% | Result |
| --- | ---: | --- | ---: | ---: |
| Beef, Natal | 0.0% | -3.3 to +8.2% | 6% | +2.9% |
| Coffee, Natal | 0.0% | -3.0 to +10.0% | 10% | +1.8% |
| Rice, Natal | 0.0% | -6.1 to +9.4% | 8% | +14.3% |
| Soybean oil, Natal | 0.0% | -8.7 to +13.9% | 15% | +5.3% |
| Sugar, Natal | 0.0% | -6.9 to +12.7% | 15% | +5.1% |
| Beef, São Paulo | 0.0% | -3.8 to +8.6% | 7% | +6.5% |
| Coffee, São Paulo | 0.0% | -4.2 to +10.1% | 11% | -3.7% |
| Rice, São Paulo | 0.0% | -6.4 to +9.1% | 8% | +12.7% |
| Soybean oil, São Paulo | 0.0% | -9.1 to +12.1% | 16% | +4.1% |
| Sugar, São Paulo | 0.0% | -8.6 to +13.7% | 15% | +6.6% |

</details>

<details>
<summary>Simple rule, November 2026: 10 forecasts</summary>

| Forecast | Change | Range | Chance of +10% | Result |
| --- | ---: | --- | ---: | ---: |
| Beef, Natal | -0.1% | -4.7 to +6.6% | 4% | +2.9% |
| Coffee, Natal | -0.5% | -4.8 to +7.9% | 8% | +1.8% |
| Rice, Natal | -0.7% | -6.9 to +8.5% | 7% | +14.3% |
| Soybean oil, Natal | +0.9% | -8.4 to +14.2% | 15% | +5.3% |
| Sugar, Natal | -1.4% | -8.8 to +10.4% | 11% | +5.1% |
| Beef, São Paulo | +0.1% | -5.3 to +7.0% | 7% | +6.5% |
| Coffee, São Paulo | -0.7% | -5.7 to +8.3% | 7% | -3.7% |
| Rice, São Paulo | +1.5% | -5.3 to +10.3% | 11% | +12.7% |
| Soybean oil, São Paulo | +0.7% | -8.8 to +12.4% | 17% | +4.1% |
| Sugar, São Paulo | -2.0% | -11.2 to +10.5% | 11% | +6.6% |

</details>

<details>
<summary>v2 model, November 2026: 10 forecasts</summary>

| Forecast | Change | Range | Chance of +10% | Result |
| --- | ---: | --- | ---: | ---: |
| Beef, Natal | +2.8% | -3.1 to +9.0% | 6% | +2.9% |
| Coffee, Natal | -0.3% | -5.2 to +5.5% | 1% | +1.8% |
| Rice, Natal | +14.1% | +4.9 to +27.9% | 69% | +14.3% |
| Soybean oil, Natal | +6.3% | +0.3 to +14.0% | 20% | +5.3% |
| Sugar, Natal | +0.3% | -6.3 to +4.7% | 1% | +5.1% |
| Beef, São Paulo | +2.1% | -3.4 to +8.2% | 5% | +6.5% |
| Coffee, São Paulo | -0.7% | -4.5 to +6.2% | 1% | -3.7% |
| Rice, São Paulo | +7.9% | +0.4 to +15.7% | 40% | +12.7% |
| Soybean oil, São Paulo | +6.4% | 0.0 to +14.1% | 33% | +4.1% |
| Sugar, São Paulo | -0.7% | -5.5 to +4.4% | 0% | +6.6% |

</details>

## Has anyone changed a forecast?

| File | What happened | First commit |
| --- | --- | --- |
| forecasts/sao-paulo-2026-10-simple.csv | Rice, 2026-10: the file was deleted | 01d17cc |
| forecasts/sao-paulo-2026-10-simple.csv | Beef, 2026-10: the file was deleted | 01d17cc |
| forecasts/sao-paulo-2026-10-simple.csv | Soybean oil, 2026-10: the file was deleted | 01d17cc |
| forecasts/sao-paulo-2026-10-simple.csv | Sugar, 2026-10: the file was deleted | 01d17cc |
| forecasts/sao-paulo-2026-10-simple.csv | Coffee, 2026-10: the file was deleted | 01d17cc |
| forecasts/sao-paulo-2026-11-simple.csv | Rice, 2026-11: price was 4.62690745, now 4.86 | 0fa0ead |
| forecasts/sao-paulo-2026-11-simple.csv | Beef, 2026-11: the row was deleted | 0fa0ead |

<details>
<summary>The record: 858 files</summary>

| File | Rows | First commit | Committed | Joined | State |
| --- | ---: | --- | --- | --- | --- |
| forecasts/natal-2015-01-copy.csv | 5 | b69dd63 | 2014-11-15 | 2014-11-15 | 5 unchanged |
| forecasts/natal-2015-01-simple.csv | 5 | b69dd63 | 2014-11-15 | 2014-11-15 | 5 unchanged |
| forecasts/natal-2015-01-v2.csv | 5 | b69dd63 | 2014-11-15 | 2014-11-15 | 5 unchanged |
| forecasts/natal-2015-02-copy.csv | 5 | 5e613b2 | 2014-12-15 | 2014-12-15 | 5 unchanged |
| forecasts/natal-2015-02-simple.csv | 5 | 5e613b2 | 2014-12-15 | 2014-12-15 | 5 unchanged |
| forecasts/natal-2015-02-v2.csv | 5 | 5e613b2 | 2014-12-15 | 2014-12-15 | 5 unchanged |
| forecasts/sao-paulo-2026-10-copy.csv | 5 | 01d17cc | 2026-08-15 | 2026-08-15 | 5 unchanged |
| forecasts/sao-paulo-2026-10-simple.csv | 5 | 01d17cc | 2026-08-15 | 2026-08-15 | 5 removed |
| forecasts/sao-paulo-2026-10-v2.csv | 5 | 01d17cc | 2026-08-15 | 2026-08-15 | 5 unchanged |
| forecasts/sao-paulo-2026-11-copy.csv | 5 | 0fa0ead | 2026-09-15 | 2026-09-15 | 5 unchanged |
| forecasts/sao-paulo-2026-11-simple.csv | 5 | 0fa0ead | 2026-09-15 | 2026-09-15 | 1 changed, 1 removed, 3 unchanged |
| forecasts/sao-paulo-2026-11-v2.csv | 5 | 0fa0ead | 2026-09-15 | 2026-09-15 | 5 unchanged |

</details>

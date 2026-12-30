# PriceCast scoreboard: replay of the past

> **These are not real forecasts.** They were written today, dated in the past and scored with the code of the real scoreboard, to test it. The simple rule expects half of the last monthly change again. The copy repeats today's price and the range of the past, so it must tie. One edit and six deletions were made on purpose. Links to the files do not work here.

**2,860 forecasts on record, 2,860 with a result.** 7 forecasts changed or removed since the first commit. The scores below use the first version.

Checked on 30 December 2026 (UTC). [How the scoreboard works](scoreboard-guide.md).

## How far off were they?

The average distance from the published price. Lower is better. A useful forecast beats all three guesses.

| Model | Forecasts | Months | Forecast | Today's price | Usual season | Last year |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Copy of today | 1,430 | 143 | 5.20% | 5.20% | 5.39% | 13.97% |
| Simple rule | 1,430 | 143 | 4.88% | 5.20% | 5.39% | 13.97% |

How many points the forecast gained, and whether luck could explain it:

| Comparison | Gain | 95% range | Verdict |
| --- | ---: | ---: | --- |
| Copy of today against today's price | +0.00 | +0.00 to +0.00 | no clear difference |
| Copy of today against usual season | +0.19 | -0.19 to +0.60 | no clear difference |
| Copy of today against last year | +8.77 | +6.88 to +10.73 | better |
| Simple rule against today's price | +0.32 | +0.16 to +0.49 | better |
| Simple rule against usual season | +0.51 | +0.15 to +0.89 | better |
| Simple rule against last year | +9.09 | +7.09 to +11.15 | better |

### Price jumps

| Model | Jumps | Caught | Missed | False alarms |
| --- | ---: | ---: | ---: | ---: |
| Copy of today | 161 | 0 | 161 | 0 |
| Simple rule | 161 | 3 | 158 | 0 |

## Are the ranges honest?

An 80% range should hold the real price 8 times in 10. The penalty is the width of the range plus a fine for each miss, in percent of the price. A good range is narrow and rarely wrong. Skill compares it with a range made only from past price changes: 0% is a tie.

| Model | Claim | Covered | 95% range | Verdict | Penalty | History | Skill |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| Copy of today | 80% | 78.4% | 74% to 83% | in line with the claim | 29.7 | 29.7 | 0% |
| Simple rule | 80% | 80.8% | 76% to 85% | in line with the claim | 28.2 | 29.7 | +5% |

## Are the chances right?

The Brier score is the squared gap between the chance given and what happened (1 for a jump, 0 for none). Lower is better: 0 is perfect, and saying 50% every time gives 0.25. History is the score of always giving the share of past jumps.

| Model | Event | Forecasts | Brier score | History | Skill |
| --- | --- | ---: | ---: | ---: | ---: |
| Copy of today | 10% rise | 1,430 | 0.101 | 0.101 | 0% |
| Simple rule | 10% rise | 1,430 | 0.0948 | 0.101 | +6% |

When a model says 30%, it should happen about 3 times in 10:

| Model | Chance given | Forecasts | Average chance | Happened |
| --- | --- | ---: | ---: | ---: |
| Copy of today | 0% to 5% | 120 | 4.4% | 10.0% |
| Copy of today | 5% to 10% | 703 | 6.9% | 9.7% |
| Copy of today | 10% to 25% | 607 | 16.2% | 13.3% |
| Simple rule | 0% to 5% | 327 | 3.3% | 5.2% |
| Simple rule | 5% to 10% | 489 | 7.0% | 8.0% |
| Simple rule | 10% to 25% | 586 | 14.8% | 15.9% |
| Simple rule | 25% to 50% | 25 | 32.4% | 36.0% |
| Simple rule | 50% to 100% | 3 | 73.8% | 100.0% |

## Forecast by forecast

Changes are measured from the last price known on the day of the forecast. In the strips, the bar is the range, the dot is the forecast and the vertical line is no change. The diamond is the real result.

<details>
<summary>Copy of today, November 2026: 10 forecasts</summary>

| Forecast | Change | Range | Chance of +10% | Result |
| --- | ---: | --- | ---: | ---: |
| Beef, Natal | 0.0% | -3.3% to +8.2% | 6% | +2.9% |
| Coffee, Natal | 0.0% | -3.0% to +10.0% | 10% | +1.8% |
| Rice, Natal | 0.0% | -6.1% to +9.4% | 8% | +14.3% |
| Soybean oil, Natal | 0.0% | -8.7% to +13.9% | 15% | +5.3% |
| Sugar, Natal | 0.0% | -6.9% to +12.7% | 15% | +5.1% |
| Beef, São Paulo | 0.0% | -3.8% to +8.6% | 7% | +6.5% |
| Coffee, São Paulo | 0.0% | -4.2% to +10.1% | 11% | -3.7% |
| Rice, São Paulo | 0.0% | -6.4% to +9.1% | 8% | +12.7% |
| Soybean oil, São Paulo | 0.0% | -9.1% to +12.1% | 16% | +4.1% |
| Sugar, São Paulo | 0.0% | -8.6% to +13.7% | 15% | +6.6% |

</details>

<details>
<summary>Simple rule, November 2026: 10 forecasts</summary>

| Forecast | Change | Range | Chance of +10% | Result |
| --- | ---: | --- | ---: | ---: |
| Beef, Natal | -0.1% | -4.7% to +6.6% | 4% | +2.9% |
| Coffee, Natal | -0.5% | -4.8% to +7.9% | 8% | +1.8% |
| Rice, Natal | -0.7% | -6.9% to +8.5% | 7% | +14.3% |
| Soybean oil, Natal | +0.9% | -8.4% to +14.2% | 15% | +5.3% |
| Sugar, Natal | -1.4% | -8.8% to +10.4% | 11% | +5.1% |
| Beef, São Paulo | +0.1% | -5.3% to +7.0% | 7% | +6.5% |
| Coffee, São Paulo | -0.7% | -5.7% to +8.3% | 7% | -3.7% |
| Rice, São Paulo | +1.5% | -5.3% to +10.3% | 11% | +12.7% |
| Soybean oil, São Paulo | +0.7% | -8.8% to +12.4% | 17% | +4.1% |
| Sugar, São Paulo | -2.0% | -11.2% to +10.5% | 11% | +6.6% |

</details>

## Has anyone changed a forecast?

| File | What happened | First commit |
| --- | --- | --- |
| forecasts/sao-paulo-2026-10-simple.csv | Rice, 2026-10: the file was deleted | ad44c74 |
| forecasts/sao-paulo-2026-10-simple.csv | Beef, 2026-10: the file was deleted | ad44c74 |
| forecasts/sao-paulo-2026-10-simple.csv | Soybean oil, 2026-10: the file was deleted | ad44c74 |
| forecasts/sao-paulo-2026-10-simple.csv | Sugar, 2026-10: the file was deleted | ad44c74 |
| forecasts/sao-paulo-2026-10-simple.csv | Coffee, 2026-10: the file was deleted | ad44c74 |
| [forecasts/sao-paulo-2026-11-simple.csv](../forecasts/sao-paulo-2026-11-simple.csv) | Rice, 2026-11: price was 4.62690745, now 4.86 | 72a1a2d |
| [forecasts/sao-paulo-2026-11-simple.csv](../forecasts/sao-paulo-2026-11-simple.csv) | Beef, 2026-11: the row was deleted | 72a1a2d |

<details>
<summary>The record: 572 files</summary>

| File | Rows | First commit | Committed | Joined | State |
| --- | ---: | --- | --- | --- | --- |
| [forecasts/natal-2015-01-copy.csv](../forecasts/natal-2015-01-copy.csv) | 5 | ec77a0f | 2014-11-15 | 2014-11-15 | 5 unchanged |
| [forecasts/natal-2015-01-simple.csv](../forecasts/natal-2015-01-simple.csv) | 5 | ec77a0f | 2014-11-15 | 2014-11-15 | 5 unchanged |
| [forecasts/natal-2015-02-copy.csv](../forecasts/natal-2015-02-copy.csv) | 5 | 043461a | 2014-12-15 | 2014-12-15 | 5 unchanged |
| [forecasts/natal-2015-02-simple.csv](../forecasts/natal-2015-02-simple.csv) | 5 | 043461a | 2014-12-15 | 2014-12-15 | 5 unchanged |
| [forecasts/natal-2015-03-copy.csv](../forecasts/natal-2015-03-copy.csv) | 5 | d6fe6bb | 2015-01-15 | 2015-01-15 | 5 unchanged |
| [forecasts/natal-2015-03-simple.csv](../forecasts/natal-2015-03-simple.csv) | 5 | d6fe6bb | 2015-01-15 | 2015-01-15 | 5 unchanged |
| [forecasts/sao-paulo-2026-09-copy.csv](../forecasts/sao-paulo-2026-09-copy.csv) | 5 | 2bf280c | 2026-07-15 | 2026-07-15 | 5 unchanged |
| [forecasts/sao-paulo-2026-09-simple.csv](../forecasts/sao-paulo-2026-09-simple.csv) | 5 | 2bf280c | 2026-07-15 | 2026-07-15 | 5 unchanged |
| [forecasts/sao-paulo-2026-10-copy.csv](../forecasts/sao-paulo-2026-10-copy.csv) | 5 | ad44c74 | 2026-08-15 | 2026-08-15 | 5 unchanged |
| [forecasts/sao-paulo-2026-10-simple.csv](../forecasts/sao-paulo-2026-10-simple.csv) | 5 | ad44c74 | 2026-08-15 | 2026-08-15 | 5 removed |
| [forecasts/sao-paulo-2026-11-copy.csv](../forecasts/sao-paulo-2026-11-copy.csv) | 5 | 72a1a2d | 2026-09-15 | 2026-09-15 | 5 unchanged |
| [forecasts/sao-paulo-2026-11-simple.csv](../forecasts/sao-paulo-2026-11-simple.csv) | 5 | 72a1a2d | 2026-09-15 | 2026-09-15 | 1 changed, 1 removed, 3 unchanged |

</details>

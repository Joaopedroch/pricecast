# Score a price forecast

[`tools/score_forecasts.py`](../tools/score_forecasts.py) checks dated forecasts against published prices. It compares each one with two simple guesses: the latest known price and the price in the same month last year. It also counts the price jumps you caught, missed or announced by mistake. It needs Python 3.11 or later and no packages. To score every forecast on record at once, use [the scoreboard](scoreboard-guide.md).

```sh
python tools/score_forecasts.py prices.csv forecasts.csv
```

## Your files

`prices.csv` holds every published price. A revision is a new row with its own date. Leave a missing price blank. Other columns are ignored.

```csv
product,month,published,price
Rice,2026-02,2026-03-05,8
Rice,2026-11,2026-12-05,10
Rice,2027-02,2027-03-05,12.5
Beans,2026-02,2026-03-05,5
Beans,2026-11,2026-12-05,4
Beans,2027-02,2027-03-05,4
```

`forecasts.csv` holds one forecast per product and target month. `made` is the day you wrote it down. The `warning` column is optional. Without it, a forecast counts as a warning when it reaches the jump threshold by itself.

```csv
made,month,product,price,warning
2026-12-27,2027-02,Rice,11,yes
2026-12-27,2027-02,Beans,5,yes
```

These prices are invented. They give this result:

Forecasts: 2. With a published price: 2.

| Average miss | Scored | Forecast | Unchanged price |
| --- | --- | --- | --- |
| Beans | 1 | 25.00% | 0.00% |
| Rice | 1 | 12.00% | 20.00% |
| All forecasts | 2 | 18.50% | 10.00% |

| Average miss | Scored | Forecast | Same month last year |
| --- | --- | --- | --- |
| Beans | 1 | 25.00% | 25.00% |
| Rice | 1 | 12.00% | 36.00% |
| All forecasts | 2 | 18.50% | 30.50% |

| Rises of at least 10% | Result |
| --- | --- |
| Jumps caught | 1 of 1 (100%) |
| Jumps missed | 0 |
| Warnings that were right | 1 of 2 (50%) |
| False alarms | 1 |
| Forecasts followed by a jump, warned or not | 1 of 2 (50%) |
| Separate episodes with a warning | 1 of 1 |

Options:

- `--basket basket.csv` adds the error of the whole basket. The file has the columns `product` and `quantity`, in the same units as the prices.
- `--jump 15` changes the threshold, in percent. Choose it before you see the results.
- `--outcomes outcomes.csv` saves every forecast with its guesses and its result.

## Rules

- **Only what was known.** Both guesses use prices published on or before the day of the forecast. Later prices and revisions cannot change them.
- **No late forecasts.** The tool stops if the target price was already out on the day of the forecast. It trusts the date you give, so publish the forecast when you make it.
- **One original estimate.** A second forecast for the same product and month is refused.
- **First published price.** This is the outcome that counts. A later revision does not change the score.
- **Same rows for both sides.** The forecast and the guess are always compared over the same months. A missing price is left out, never filled in.
- **Jumps.** A jump is a rise of at least the threshold, measured from the latest price known on the day of the forecast. Jumps of one product in consecutive months count as one episode.

## Read the result with care

The average miss is the difference from the published price, as a percentage of that price. Lower is better.

Forecasts made every month for three months ahead overlap, so their results are not independent. Check how many separate episodes there are. Compare the share of right warnings with the share of all forecasts followed by a jump, which is what random warnings would get.

If your source does not give publication dates, estimate them on the late side and say so.

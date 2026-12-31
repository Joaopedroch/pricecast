# How the scoreboard works

**One command finds every forecast in this repository, shows whether anyone changed it and compares it with three simple guesses.** The result is [one page](scoreboard.md). There is also [an HTML copy](scoreboard.html) made for phones. GitHub shows only its source, so download it or publish `docs/` with GitHub Pages. No forecast has a result yet, so we tested the tool on the past: [see the replay](scoreboard-replay.md).

```sh
python tools/scoreboard.py build --fetch
```

It needs Python 3.11 or later, git and no packages. It takes about a minute. If a price source is down, the page is still written, with the prices saved before and a warning.

## What it checks

1. **Is this the original?** For each row, the tool looks up the first commit that contained it. That version is scored, even if the row was edited or deleted later. Every change is listed.
2. **Was it made in time?** A forecast must be committed, and must have joined the branch, before the target month ended. If a newer price came out between its date and its commit, it does not count.
3. **How far off was it?** The average miss, next to the miss of three guesses: today's price, last year's price, and today's price plus the usual change for the season.
4. **Are the ranges honest?** An 80% range should hold the real price 8 times in 10.
5. **Are the chances right?** When a model says 30%, it should happen about 3 times in 10.

To run only the first check, use `python tools/scoreboard.py check`. It fails if a committed forecast was changed or removed.

## The two scores, in plain words

**Brier score, for chances.** You say 30% and the price jumps. The gap to 100% is 70 points. Square it: 0.7 × 0.7 = 0.49. If it does not jump, the gap is 30 points: 0.3 × 0.3 = 0.09. Average over all forecasts. Lower is better. You cannot improve it by saying something you do not believe.

**Interval score, for ranges.** You pay for the width of the range. If the price falls outside an 80% range, you also pay ten times the distance to the nearest limit. A range from 8 to 12 costs 4. If the price is 13, it costs 4 + 10 = 14. A huge range is never wrong and still costs a lot. The page divides the result by today's price, so that coffee and sugar can be averaged. The formula is equation 43 of [Gneiting and Raftery (2007)](https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jasa.pdf).

**Skill** compares each score with what past price changes alone would have said on that day. 0% is a tie, 100% is perfect, and below zero is worse than knowing only the past.

## Does it work?

We tried to prove it wrong in four ways. Three passed. The fourth failed, and we changed the tool.

**1. Cheating on purpose.** We tampered with invented forecasts in 27 ways. The tool caught all 27 and never accused the file we left alone. It also accepted 4 harmless changes, such as reordering rows or renaming the file. Repeat it with `python tools/scoreboard_replay.py drill`.

<details>
<summary>The 27 ways</summary>

- Edit a price
- Edit a price by one cent
- Switch a warning on
- Raise the chance of a jump
- Widen the range
- Blank the range
- Change the date it was made
- Move the forecast to another month
- Rename the product
- Delete one row
- Delete the file
- Delete the file and bring it back edited
- Rename the file and edit it
- Add an edited copy, then delete the original
- Replace the file with a rewritten one
- Hide the edit inside a merge
- Merge a forecast but drop its file
- Edit without a commit
- Break the file so it cannot be read
- Move the file out of the folder
- Swap the file for a link
- Commit after the month ended with an old date
- Commit after a newer price came out
- Give the commit a date before the one below it
- Forge the date on a side branch
- Never commit the file
- Fill in the warnings two months later

</details>

**2. The published figures of the v2 model.** We ran its past forecasts through the scoreboard. Every figure matched. A separate short count from the same file gave the same averages.

| | Forecasts | v2 | Today's price | Last year | 80% range covered |
| --- | ---: | ---: | ---: | ---: | ---: |
| São Paulo, [published](sao-paulo-v2.md) | 715 | 3.78% | 5.12% | 13.51% | 78.2% |
| São Paulo, scoreboard | 715 | 3.78% | 5.12% | 13.51% | 78.2% |
| Natal, [published](brazil-capitals-v2.md) | not given | 3.89% | 5.28% | not given | 78.7% |
| Natal, scoreboard | 715 | 3.89% | 5.28% | 14.44% | 78.7% |

**3. A forecast that says nothing new.** One that copies today's price and the range of the past got a gain of 0.00 points and a skill of 0%.

**4. False alarms.** We simulated records with invented numbers and honest 80% ranges, and counted wrong verdicts. The first version was wrong in 18% of the records of 24 months, and it called two equal forecasts different in 23%. Our limit was 10%. A few blocks of months say less than the method assumed, so the ranges are now wider (Student's t). We then drew new records:

| Months | Real coverage of an 80% range | Called too narrow | Called too wide | Equal forecasts called different |
| ---: | ---: | ---: | ---: | ---: |
| 24 | 80% | 0% | 5% | 6% |
| 24 | 70% | 12% | 0% |  |
| 24 | 60% | 52% | 0% |  |
| 36 | 80% | 1% | 6% | 4% |
| 36 | 70% | 30% | 0% |  |
| 36 | 60% | 88% | 0% |  |
| 48 | 80% | 1% | 6% | 10% |
| 48 | 70% | 43% | 0% |  |
| 48 | 60% | 98% | 0% |  |
| 96 | 80% | 2% | 6% | 8% |
| 96 | 70% | 84% | 0% |  |
| 96 | 60% | 100% | 0% |  |

Read the first line like this: with 24 months, honest ranges are blamed 5% of the time. The price of that caution is patience. Ranges that really hold 70% are exposed after 24 months in only 12% of cases, and after 96 months in 84%. More foods or cities should help less than more months, because prices move together.

**What the replay says about the models.** It uses São Paulo and Natal, from January 2015 to November 2026. v2 missed by 3.84%, today's price by 5.20% and today's price plus the season by 5.39%. For these foods, the seasonal guess was no better than doing nothing. v2's ranges scored 28% better than ranges made from the past alone, and its chances 29% better. Jumps still came 2.6 points more often than it said (95% range -0.4 to +6.0), which could be luck. v2 was developed on São Paulo, so this repeats known results and is not a new test of it.

To repeat the replay, first follow [the v2 page](sao-paulo-v2.md#repeat-it) and save each backtest under the name of its city:

```sh
python tools/dieese_forecast.py backtest prices/dieese-v2/natal.html --out prices/dieese-v2/natal.csv
python tools/scoreboard_replay.py run sao-paulo natal --fetch --backtest prices/dieese-v2/sao-paulo.csv --backtest prices/dieese-v2/natal.csv
```

Without `--backtest`, it needs no packages and replays only the two simple rules.

## Add a forecast to the scoreboard

Commit a CSV in `forecasts/` with the columns of [the scoring guide](score-forecasts.md). These extra columns are read when they exist:

| Column | Meaning |
| --- | --- |
| `q10`, `q90` | Limits of the 80% range. `q05` and `q95` make a 90% range, and so on |
| `prob_jump_10pct` | Chance of a rise of at least 10%, from 0 to 1. `prob_rise_5pct` is the same for 5% |

If no line of [`tools/scoreboard_sources.csv`](../tools/scoreboard_sources.csv) fits your file name, add one. `source` is `dieese`, `conab`, or `file` for a price file of your own in the format of the scoring guide. In `place`, `{file}` takes the city from the file name and `{product}` takes it from the product name.

**Found a mistake?** Before the pull request is merged, replace your commit so that the file has one clean version. After that, leave the old file alone and add a new one with today's date. Both are scored.

## What it cannot see

- **A rewritten history.** If someone force-pushes a new past, a fresh copy shows no trace. The commit names on the page change, so compare them with an older copy of the page. GitHub can block force pushes to `main`.
- **A false date by someone who can push straight to `main`.** Commit dates are typed by the author's computer. A merge made on GitHub is dated by GitHub, and the tool uses that date too.
- **Exact publication dates.** DIEESE's price table has none. The tool assumes the 12th of the next month. The reports from January 2023 to November 2026 were on the server by the 11th, except for four files that carry a much later date and were probably uploaded again. For Conab we assume the 28th, because its file of 27 December had November prices. That one is a guess.
- **Revisions made before our first download.** The first price we saw is the one that counts.
- **Conab's price of last year, unless a copy was saved.** Its file holds 12 months. **Run the command once before March 2027**, or the February 2026 prices for Vitória will be gone.
- **Forecasts that were never merged.** Only what is in this branch's history counts.
- **Whether a model is good after one month.** There is no verdict before 24 months.

Prices are saved in `prices/`, which git ignores, because their terms do not let us share them here. The page shows changes in percent. Add `--outcomes prices/outcomes.csv` to get every price, guess and result.

## Run it by itself (proposal)

This GitHub Action needs no secrets and cannot write to the repository. It rejects a pull request that edits an old forecast, and shows a fresh scoreboard in the run's summary after DIEESE publishes. We have not added it or run it on GitHub.

```yaml
name: Scoreboard
on:
  pull_request:
    branches: [main]
  schedule:
    - cron: "0 15 10-13 * *"
  workflow_dispatch:
permissions:
  contents: read
jobs:
  scoreboard:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262
        with:
          fetch-depth: 0 # The whole history is needed to find the first commits.
          persist-credentials: false
      - run: python3 tools/scoreboard.py check
      - if: github.event_name != 'pull_request'
        run: |
          python3 tools/scoreboard.py build --fetch
          cat docs/scoreboard.md >> "$GITHUB_STEP_SUMMARY"
```

## Earlier work

The [COVID-19 Forecast Hub](https://www.nature.com/articles/s41597-022-01517-w) collected forecasts through pull requests, checked each file automatically and refused late ones. [Bracher and co-authors](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1008618) explain the interval score for such forecasts. The average miss and the guesses for today and last year come from this project's own [scoring tool](score-forecasts.md), and the seasonal guess follows the one proposed for the [whole basket](https://github.com/Tokens4Humanity/pricecast/pull/10).

## The plan, written before any score was computed

Written on 30 December 2026. The formats of the forecast files, the git log of `forecasts/` and the publication dates of DIEESE's monthly reports had been read. No forecast had been scored and no replay had been run.

**Question.** Can one command take every forecast on record, show that nobody changed it, and say fairly how good it was?

**What gets built.** `tools/scoreboard.py` finds every CSV in `forecasts/`. For each row it looks up the first commit that contained it. It scores that first version, not the current one. It reads and matches files with `tools/score_forecasts.py`.

**Rules fixed now.**

- A changed value, a deleted row or a deleted file is reported. The first version is still scored.
- A blank that is filled in within one day of the first commit counts. Later than that, it is ignored.
- A row first committed more than two days after its `made` date is reported as late. Two days is the limit used by the [COVID-19 Forecast Hub](https://www.nature.com/articles/s41597-022-01517-w).
- A row is not scored when it was first committed after the target month ended, or after a newer price came out than the one known on its `made` date.
- Guesses to beat: today's price, the same month last year, and today's price plus the usual seasonal change (average of at least five earlier years).
- Probabilities get the Brier score. Ranges get the interval score, divided by today's price so that foods can be averaged. Both are compared with what the price history alone would have said on that day.
- No verdict on ranges or on who is better before 24 target months. Uncertainty comes from resampling blocks of six months, because three-month forecasts overlap and foods and cities move together.

**Tests that could fail.**

1. *The drill.* A replay writes backdated forecasts, clearly labelled, into a temporary git repository and tampers with some of them in every way we can think of. The tool must report each one and accuse no untouched row.
2. *The recount.* The v2 model's past forecasts are run through the scoreboard. It must give the figures already published for São Paulo: average miss 3.78%, today's price 5.12%, last year's price 13.51% on 715 forecasts, and 78.2% coverage on 595. If it does not, one of the two is wrong.
3. *The placebo.* A forecast that copies today's price must tie with today's price exactly. A forecast that copies the price-history range must get a skill of zero.
4. *The false alarm test.* In simulated records where the ranges are honest, the coverage verdict should be wrong in at most 10% of cases. If it is worse at 24 months, the minimum goes up.

**Smallest effect we can detect.** Test 4 will also say how often a record of 24, 48 and 96 months exposes 80% ranges that really cover 70% or 60%. One month, February 2027, will not settle anything, and the page must say so.

**What would change our mind.** If the drill finds a way to change a forecast without a report, or the recount disagrees, the scoreboard is not ready to be trusted.

## Changes to the plan

- The interval was widened after test 4 failed. The minimum of 24 months stayed, because the corrected version passes there. The new simulation used other random numbers.
- A forecast that joins the branch after the target month ended is not counted. The plan only looked at its commit. A false date on a side branch would have passed.
- A forecast without a price 45 days after its month is listed as not counted, so it cannot wait forever in silence.

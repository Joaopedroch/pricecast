# How the scoreboard works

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

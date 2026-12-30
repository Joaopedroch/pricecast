# Can public data warn of a food price jump 90 days ahead?

**Yes, a little, in 33 of the 53 countries we could test.** The chance we gave of a 10% rise had 11.3% less error than the usual rate of rises in that place (90% interval 8.8% to 13.9%). That was measured on 2023 to 2026, years kept aside until the method was fixed. In the other 20 countries we could not show that it helps. It did not show itself to be worse in any.

[**Look up a country, a food and a market**](world-warnings.html). Download the page and open it in a browser. It works offline and on a phone. It shows the forecast for March 2027, its past record there, and whether to rely on it.

![Where the warning beat the usual rate](../assets/world-warnings-map.png)

## Who can use it, and for what

- **Food aid planners and school meal buyers** who decide three months ahead. Look for foods whose chance is far above its usual level and check those markets first. For March 2027 these include maize in the Central African Republic (68%, usually 39%), white maize in Togo (63%, usually 35%) and millet in Niger (61%, usually 36%). Buy ahead only when the expected rise is larger than the cost of money and storage.
- **Families: rarely.** The money at stake is small. See [what it is worth](#what-it-is-worth).
- **Nobody, where it did not pass.** There the files carry the usual rate and today's price. Of the 48 countries with recent prices, 28 passed.

A warning is a hint, not a promise. When the chance was 50% or more, a jump followed 61% of the time, and those warnings caught 29% of all jumps. At one in three, 49% of warnings were right and 55% of jumps were caught. The usual rate alone, at one in three, was right 37% of the time.

## What was tested

The [plan](world-warnings-plan.md) was committed before any error was computed, and the [choice of method](world-warnings-results/choices.json) before the final years were scored.

- **Prices:** 14,541 monthly series of grains, tubers, pulses, nuts and oils in 85 countries, from the World Food Programme. Of these countries, 53 have at least 24 months to score from January 2023. That is 422,343 forecasts.
- **Delay:** each country is tested with the delay it has today. If its latest price is from October, every past forecast also starts two months back and looks five months ahead. World prices, rain and vegetation stop at the month before the forecast.
- **The guess to beat** is how often that food rose 10% in that country over the same number of months, in the past only. "Prices will rise" is therefore worth nothing where prices always rise.
- **The method** is boosted trees fitted to all countries together, refitted every January on what was known by then.

| Final years, 53 countries | Gain | 90% interval | Countries that pass |
| --- | ---: | ---: | ---: |
| **Chance of a 10% rise, against the usual rate** | **11.3%** | **8.8 to 13.9** | **33** |
| Chance of a 25% rise, against the rate of the latest three years | 12.0% | 9.4 to 16.2 | 29 |
| Middle price, against no change | 5.6% | 4.0 to 7.0 | 24 |
| 50% and 90% ranges, against past changes | 14.2% | 12.3 to 16.3 | |

Gain is the share of the error that disappears: Brier score for chances, average miss for prices, pinball loss for ranges. Countries weigh the same. The interval redraws countries and 12-month blocks. A country passes after correction for many tests (10% false discovery rate), and only if the method also gained there before 2023.

**The chances mean what they say.** When we said 35%, 35% rose. When we said 65%, 65% rose ([table](world-warnings-results/calibration-10.csv)). The price fell inside the 50% range 50% of the time and inside the 90% range 88% of the time. In the worst country the 90% range held only 75%.

## Attempts to break it

| Check, for a 10% rise | Gain | 90% interval |
| --- | ---: | ---: |
| Country the model never saw | 10.5% | 7.6 to 13.5 |
| After general inflation, 50 countries, 31 pass | 10.9% | 8.9 to 13.3 |
| Shared move of five or more markets, 47 countries | 13.3% | 8.0 to 18.3 |
| Without markets where most months show no change | 11.1% | 8.7 to 13.6 |
| Against the rate of the latest three years | 15.2% | 12.2 to 18.1 |
| One country left out at a time | 10.9% to 11.6% | |
| One year left out at a time | 10.7% to 11.9% | |
| **Same forecasts moved by a year or more** | −4.1% | −7.8 to −1.2 |
| **Trained on scrambled months** | 1.9% | 0.5 to 3.5 |

The first placebo removes all skill, so the forecasts know the moment and not only the place. With them, 1 to 3 of 53 countries still "passed", so a few of the 33 may be luck. The second placebo keeps about 2 points. They come from a better guess of the usual rate, not from timing.

The check on shared moves was added after the main result. One market's price can be a bad reading that corrects itself next month, and a model can earn credit for that. The middle of five or more markets cannot.

**Does the list of trusted places hold later?** We picked countries again with 2023 and 2024 alone, by the same rule but with at least 18 months of record. It picked 22. In 2025 and 2026, 20 of them had enough new prices, and all 20 still beat the usual rate, by 16.0% on average (12.0 to 20.1). The countries it did not pick also gained, 11.7% (7.4 to 17.3), in 28 of 32. So the list is cautious: "not shown" often means too little proof, not a bad forecast. Two years are few, so these intervals are rough. This check was also added after the main result.

A separate script in plain Python, sharing no code with the tools, recounted jumps, usual rates and gains for Niger, Uganda and Afghanistan from the raw files. All outcomes matched, and the gains agreed to 0.02 points. It did not refit the model. We also rebuilt all 7,787 forecasts in a clean copy of the repository from the saved source files, in about five minutes. Every number was identical.

## What did not work

- **Rain, vegetation and world prices.** They added 0.7 points to past prices (−0.6 to 2.1). They won in development, so the method keeps them, but prices alone do nearly as well.
- **The gap from the seasonal trend: 0.7% (−0.4 to 1.9).** This is the idea of the [ALPS alert](https://documents.wfp.org/stellent/groups/public/documents/manual_guide_proced/wfp264186.pdf) of the World Food Programme, in our own version. It describes a crisis that is here. It does not say that prices will jump further.
- **The usual season, 2.2%, and recent momentum, 3.6%,** each work a little. Trees gain more by combining them.
- **Twenty countries.** Syria, and among those with recent prices: Afghanistan, Bangladesh, Congo, Egypt, Ethiopia, Gambia, Guinea, Indonesia, Jordan, Kyrgyzstan, Lebanon, Lesotho, Malawi, Nigeria, Sierra Leone, South Sudan, Sudan, Ukraine and Yemen. For El Salvador there were too few months to test. Not shown is not the same as no skill: the typical country interval reaches about 7 points to each side.

## What it is worth

A buyer needs food in the target month and can pay today's shelf price or wait. All figures are after general inflation, for 49 countries.

| Share of the money spent on the food | Money and storage cost 0% | 5% (main) | 10% |
| --- | ---: | ---: | ---: |
| Buy ahead when the forecast says so | 2.2% (1.7 to 2.8) | **0.9% (0.6 to 1.1)** | 0.4% (0.2 to 0.5) |
| Always buy ahead | 0.9% (−0.1 to 1.8) | −4.1% (−5.1 to −3.1) | −9.0% (−10.1 to −8.1) |
| Perfect forecast | 6.1% (5.1 to 7.0) | 4.5% (3.7 to 5.3) | 3.5% (2.7 to 4.2) |

The saving passes our test in 25 countries. It is largest in the Central African Republic (4.3%), Timor-Leste (3.3%), Uganda (2.4%) and South Sudan (2.4%). **In 13 countries the warning has skill and we could not show that it saves money:** Bolivia, Cambodia, Cameroon, Chad, DR Congo, Eswatini, Laos, Libya, Madagascar, Mauritania, Myanmar, Nepal and Pakistan. In 11 countries even a perfect forecast would save under 2%.

**This agrees with Brazil.** [For a Brazilian family](warning-worth.md), knowing every price three months ahead saves at most R$44 a year on six staples that cost it about R$131 a month. That is 2.8% of the spending on them, and 0.16% of its whole basket. Our 4.5% is a share of the spending on the food itself. The two differ probably because city averages in Brazil move less than single markets elsewhere, and because that family can hold only a little stock. The saving in reais is small for the same reason in both: storable staples are a small part of the bill, and they seldom move much in three months. It could be a larger share for a family that spends most of its income on grain, but we did not measure that.

## Forecasts on record

[`forecasts/world-2027-03/`](../forecasts/world-2027-03) holds 7,787 forecasts for March 2027 in 47 countries, made on 2026-12-30. Each line has the middle price, both ranges, both chances and the usual rates. `chance_from` and `price_from` say whether the number comes from the model or from the plain guess. `model_price` and `model_prob_10pct` keep the model's own answer, so we can also check the places we did not trust.

From about May 2027, [the score](world-warnings-score.md) can be filled with:

```sh
python tools/world_prices.py fetch && python tools/world_prices.py build
python tools/world_forecast.py score
```

It reads the first committed version of each forecast from git and reports every later change. [`world-warnings.yml`](../.github/workflows/world-warnings.yml) can do this every month: fetch, score, forecast and commit. It is **not active**. A maintainer can start it by hand, or switch on its schedule by removing two `#` signs. It needs no secrets. The workflow has not been run on GitHub.

## Repeat everything

Python 3.11 or later, 1 GB of disk, 3 GB of memory and about two hours of one processor.

```sh
pip install -r requirements-v2.txt
python tools/world_prices.py fetch && python tools/world_prices.py build
python tools/world_inputs.py fetch && python tools/world_inputs.py build --today 2026-12
python tools/world_warnings.py develop   # scores of every candidate, 2016 to 2022
python tools/world_test.py choose        # fixes the method
python tools/world_test.py run           # final years and the tests meant to break it
python tools/world_test.py report        # docs/world-warnings-results/
python tools/world_page.py
python -m unittest tests.test_world_warnings
```

The sources change every week, so a later download gives slightly different numbers. The World Bank file has a new address every year, set at the top of `tools/world_inputs.py`.

## Limits

- **This is a replay.** We used today's version of all data. Later corrections to prices, rain and vegetation are not undone. The real test starts with March 2027.
- **We changed how the 25% method was chosen.** The planned score, an average of country gains, broke down where 25% rises almost never happen. We used the gain of all countries taken together instead. That was decided and [written down](world-warnings-plan.md) before the final years were opened.
- **One delay per country.** It was read on one day, 30 December 2026. Past delays may have been longer.
- **The gain of each trusted food is a little flattering,** because the same years chose it and scored it. The check on 2025 and 2026 above suggests that the list itself holds.
- **Food in one country moves together.** Four years hold few separate price shocks. The intervals allow for this, but only as well as four years can.
- **A rise is measured from the latest published price,** which is up to three months old, not from today's shelf.
- **Usual rates look at the whole past.** Where inflation has just taken off, as in Bolivia, the usual rate is too low and part of the gap is general inflation.
- **Prices come from places where the World Food Programme works.** Rich countries and Brazil are absent.
- **We did not test what a warning does to a market.** If many buyers act on it, prices may rise sooner.

## Related tests here

- [Can a simple method beat "no change" outside Brazil?](world-staples.md) asks which prices are predictable, with a simple equation tested on whole countries it never saw. It found a smaller gain in the middle price (2.5%), and that local crops with a strong season hold most of it. Trees and longer horizons explain most of the difference from our 5.6%.
- [What a price warning is worth to a family](warning-worth.md) in Brazil.
- [The scoreboard](scoreboard.md) of this project's Brazilian forecasts, with its check of the git history.

## Earlier work

Others forecast these prices already. The World Food Programme has a [price forecasting tool](https://docs.wfp.org/api/documents/WFP-0000155936/download) that picks between ARIMA and seasonal Holt-Winters models and passes the result to ALPS. Its public note, which we read, gives no record of how often the forecasts were right. The World Bank publishes [monthly food price estimates](https://microdata.worldbank.org/index.php/catalog/4483) that fill gaps in similar data. FAO follows [food prices and unusual rises](https://www.fao.org/giews/food-prices/en/). We did not compare our forecasts with any of them, because we did not find their past forecasts in a form we could score.

What this adds is a public record: dated chances for each market, the usual rate beside them, and a list of places where they do not help. A brief search found no other record of that kind. It was brief, so one may exist.

Sources, all opened on 30 December 2026: [World Food Programme prices](https://data.humdata.org/dataset/global-wfp-food-prices) (CC BY 3.0 IGO, via the Humanitarian Data Exchange; we selected, converted and summarised them) · [World Bank Pink Sheet](https://www.worldbank.org/en/research/commodity-markets) · [FAO ASIS](https://www.fao.org/giews/earthobservation/) rain and vegetation · [FAOSTAT consumer prices](https://www.fao.org/faostat/en/#data/CP) · map from [Natural Earth](https://www.naturalearthdata.com/), public domain.

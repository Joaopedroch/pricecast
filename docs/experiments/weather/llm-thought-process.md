# What we tried: weather and satellite data

**Adding public weather data did not reliably improve our grocery forecasts.** Across 2015 to 2025 every version did worse than the same model without it, or no better. Fresh foods in the latest year are the one exception, and they are worth another look.

## Question

Does weather in Brazil's growing regions improve a price forecast that already uses past prices, farm prices and the season?

The rules and features were written down before the tests ran. Claude Opus 5.6 repeated every test on 30 December 2026, checked the comparisons and wrote this page. The model used for the original scripts was not recorded. Claude Sonnet 5.6 later wrote [the script](weather_test.py) that repeats the tests.

## Experiments

Each miss is the average error as a percentage of the actual price. Gain is the price model's miss minus the miss with weather, so **a negative gain means weather made the forecast worse**. Both models are scored on the same forecasts, from January 2015 to November 2025.

| Approach | Target | Today's price | Price model | With weather | Gain in points (90% range) | Decision |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Broad weather, 19 features | Five fresh foods in São Paulo shops, 3 months ahead | 13.84% | 11.50% | 11.98% | -0.48 (-0.94 to -0.04) | Leave out |
| Satellite vegetation, 5 features | Same | 13.80% | 11.39% | 11.57% | -0.18 (-0.32 to -0.05) | Leave out |
| Broad weather | Five staples at the farm in Paraná, 6 months ahead | 11.11% | 10.92% | 11.16% | -0.26 (-0.59 to +0.09) | Leave out |
| Crop calendar, 2 features per food | Beans, tomato and potato in São Paulo shops, 3 months ahead | 18.04% | 14.36% | 14.74% | -0.35 (-0.84 to +0.16) | Leave out |
| Crop calendar | Five staples in São Paulo shops, 3 months ahead | 5.13% | 3.91% | 3.97% | -0.07 (-0.12 to -0.01) | Leave out |
| Crop calendar | Five staples at the farm, 6 months ahead | 11.17% | 11.03% | 11.39% | -0.36 (-0.67 to -0.06) | Leave out |
| Crop calendar | Five staples at the farm, 12 months ahead | 17.35% | 16.83% | 17.80% | -0.97 (-1.62 to -0.34) | Leave out |

[results.csv](results.csv) has every comparison, including weather and vegetation together and the latest year. The gain is averaged by month, so it can differ slightly from subtracting the two misses.

Weather did not clearly improve warnings of large price jumps either. No range for the change in warning accuracy was entirely above zero.

### The exception: fresh foods in the latest year

From December 2025 to November 2026, broad weather cut the miss on the five fresh foods from 10.27% to 8.96%. It was better in 10 of 12 months. Most of the gain came from potato and tomato.

We do not count this as a finding. The same model lost to prices alone in 8 of the 11 earlier years, counted from December to November, so the first year, 2015, has 11 months. [See every year](yearly-fresh-foods.csv). One good year out of many comparisons can be luck. It is a reason to keep watching.

### Why it may have failed

These are explanations that fit the results. We did not test them separately.

- **There are few harvests to learn from.** Most of these crops have about one main harvest a year. For the staples 6 months ahead, 7 of 9 crop calendar features changed direction between 2007 to 2014 and 2015 to 2025. A dry coffee flowering season went with lower prices in the first period and higher prices in the second. [See each correlation](crop-calendar-signs.csv). Some are close to zero, and coffee frost could not be measured.
- **The weather grid is coarse.** NASA POWER gives one value for an area about 50 km wide. It never fell to 3 °C at our two Minas Gerais coffee points, not even in the July 2021 frost. The lowest value was 3.05 °C, so the frost feature was always zero.
- **Prices may already include the weather.** Farm and shop prices can react before a three-month forecast is made.

## How to repeat it

[weather_test.py](weather_test.py) writes the three tables in this folder. It does not repeat the jump warnings. Run these commands from the repository root:

```sh
pip install -r requirements-v2.txt
python tools/dieese_forecast.py fetch sao-paulo --through 2026-11
# Download the monthly prices file from the World Bank (link below) and
# save it as prices/dieese-v2/worldbank-pink-sheet-2026-12.xlsx
python docs/experiments/weather/weather_test.py fetch
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python docs/experiments/weather/weather_test.py
git diff --stat docs/experiments/weather
```

The first `fetch` saves the Brazilian prices and exchange rates, not the World Bank file, which is on its [commodity markets page](https://www.worldbank.org/en/research/commodity-markets). Use Python 3.12, scikit-learn 1.10.0 and pandas 3.1.2 to compare numbers. The second `fetch` saves weather, vegetation and El Niño files. No raw data is stored in this repository. The vegetation download is slow. The tests took about 5 minutes on 8 cores. No output from `git diff` means you got the same numbers. Sources can be revised. On later downloads on 30 and 31 December 2026, four farm price rows that use vegetation moved by up to 0.06 points. The other rows and the two other tables did not change.

**Sources**

- Shop prices: DIEESE. Farm and wholesale prices: Deral, Paraná. World prices: World Bank, converted with Banco Central exchange rates.
- Daily weather: [NASA POWER](https://power.larc.nasa.gov/), `AG` community, 2004-01-01 to 2026-11-30, `PRECTOTCORR`, `T2M`, `T2M_MIN`, `T2M_MAX`, `GWETROOT` and `ALLSKY_SFC_SW_DWN`.
- Vegetation: MODIS `MOD13Q1` NDVI from [ORNL DAAC](https://modis.ornl.gov/). El Niño: NOAA ONI, delayed two months.

**Growing regions.** Each food uses a weighted average of these points. The weights are approximations of where each food is grown.

| Food | Points (latitude, longitude) and weights |
| --- | --- |
| Beans | (-24.79, -50.01) 0.30; (-17.80, -50.92) 0.20; (-23.98, -48.88) 0.20; (-18.94, -46.99) 0.15; (-12.09, -45.79) 0.15 |
| Tomato | (-17.80, -50.92) 0.35; (-23.98, -48.88) 0.25; (-15.80, -43.31) 0.25; (-24.79, -50.01) 0.15 |
| Potato | (-21.55, -45.43) 0.30; (-18.94, -46.99) 0.20; (-23.98, -48.88) 0.20; (-24.79, -50.01) 0.20; (-28.26, -52.41) 0.10 |
| Milk | (-21.55, -45.43) 0.25; (-24.79, -50.01) 0.25; (-18.94, -46.99) 0.20; (-30.04, -52.89) 0.15; (-28.26, -52.41) 0.15 |
| Banana | (-24.49, -47.84) 0.30; (-26.43, -49.24) 0.25; (-15.80, -43.31) 0.20; (-19.39, -40.07) 0.15; (-12.09, -45.79) 0.10 |
| Coffee | (-21.55, -45.43) 0.45; (-19.39, -40.07) 0.25; (-18.94, -46.99) 0.20; (-21.18, -47.81) 0.10 |
| Soy | (-12.55, -55.72) 0.40; (-24.96, -53.46) 0.25; (-17.80, -50.92) 0.20; (-30.04, -52.89) 0.15 |
| Beef | (-12.55, -55.72) 0.30; (-20.45, -54.62) 0.25; (-17.80, -50.92) 0.20; (-8.03, -50.03) 0.15; (-24.96, -53.46) 0.10 |
| Rice | (-29.75, -57.09) 0.55; (-30.04, -52.89) 0.30; (-28.26, -52.41) 0.15 |
| Sugar | (-21.18, -47.81) 0.50; (-17.80, -50.92) 0.20; (-24.96, -53.46) 0.15; (-20.45, -54.62) 0.15 |

**Broad weather.** Three-month rain, dry days (under 1 mm), heavy rain days (30 mm or more), temperature, hot days (33 °C or more), cold days (3 °C or less), soil moisture and sunlight. Rain is split into drought and flood, and drought, flood and temperature are also multiplied by the season. Except for cold days, each value is compared only with the same month in earlier years.

**Crop calendar.** Two features per food, such as dry soil while coffee flowers from September to December, or excess rain during the rice harvest from February to May. Growing regions change with the season for beans, tomato and potato.

**Price model.** Own price changes over one and three months, distance from the five-year average, season, and farm or wholesale prices. The forecast averages a ridge regression per food, a random forest and boosted trees. It is refitted every month using only outcomes known by then. For staples in shops, the inputs are those of the [v2 model](../../brazil-capitals-v2.md).

**Versions.** Python 3.12.13, scikit-learn 1.10.0, pandas 3.1.2 and NumPy 2.6.0. The ranges resample blocks of 6, 9 or 12 months for forecasts 3, 6 or 12 months ahead, 20,000 times. Blocks wrap from the last month to the first. The latest year has only 12 months, so its ranges resample single months and are a rough guide.

## Recommendation

Do not add these weather averages to a PriceCast model for staples. Prices and seasonality do as well or better with far fewer inputs.

These results would justify another look:

- The weather gain for fresh foods continues on prices published after November 2026.
- Station or finer grid data that shows local frosts.
- Daily or weekly fresh food prices. Weather may matter within weeks, which a three-month forecast cannot show.

## Limits

- Shop prices are for São Paulo only. The other capitals were not tested.
- Satellite vegetation covers 7 of the 18 points, because the download service was too slow for the rest. Tomato had no vegetation data for its own regions. Treat that test as incomplete.
- Missing weather features removed 59 tomato forecasts from the crop calendar test, and forecasts made in July for potato, milk and rice from the broad test. An earlier draft averaged the two models over different forecasts. This page uses only forecasts that both models made.
- Today's published weather and price files may include later corrections, so this is not exactly what a forecaster would have seen.
- The script does not repeat the jump warnings, so this record cannot be used to check them.
- Some features use data published after the forecast date. A vegetation reading is filed under the month its 16-day window starts, so it can reach into the next month. The El Niño values are today's version, and NOAA measures past years against averages that include later years. Both would be expected to favor the weather models, but we did not measure by how much.
- The two models do not always train on the same months, because a month with a missing weather feature is dropped only from the weather model. Adding `--match-rows --out matched` to the last command gives both the same months. From 2015 to November 2025, no weather version then beat prices alone by more than 0.03 points, but the losses were mostly smaller, and several ranges that were below zero now include it. Fresh foods with broad weather lost in 6 of the 11 earlier years, not 8.
- The shared price loader drops one month of the farm coffee price, April 2017, and repeats the month before. The farm tests treat that repeated price as observed.

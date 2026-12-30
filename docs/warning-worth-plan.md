# Plan: what is a price warning worth to a family?

Written on 30 December 2026, before any saving was computed. We had looked at the price files for a few months and at the household quantities, and expected a ceiling below R$ 100 a year. The result is in [What a warning is worth](warning-worth.md). Any later change is listed there.

## Question

PriceCast scores forecasts by percentage error. Its promise is money: warn families before they pay. How many reais a year could a perfect warning save, how much of that do today's forecasts catch, and does a rule with no forecast do better?

## Data

- Monthly average prices in 16 capitals, 2005 to November 2026, from DIEESE, read with `tools/dieese_forecast.py`.
- Quantities bought by households with income up to R$ 1,908 a month (two minimum wages of 2018), per person and region, from IBGE's POF 2017-2018, SIDRA table 8157. A family is four people.
- Second definition of quantities: DIEESE's official ration for three adults, which is how DIEESE counts a family of four.
- Minimum wage: Banco Central series 1619.
- Past forecasts: `backtest_city_v2` as merged, for rice, soybean oil, sugar and coffee. It has none for beans or flour.
- Calories and protein: TACO, the Brazilian food composition table.

## The ceiling

A family knows every price for the next three months. Each month it may buy ahead rice, beans, oil, sugar and flour for up to three months, and coffee for up to two. It eats the usual amount. A linear program finds the cheapest plan.

- Cash held in stock: at most 5% of the minimum wage (main case). Also 2.5%, 10% and no limit.
- Storage: at most 40 kg. Also no limit.
- Cost of money: none (main case). Also 2% and 6% a month.
- Check by a second method: with no limits, the answer must equal the lowest price of the window, computed directly.

## The rules, on the same months

Every rule has the same limits as the ceiling. A signal means "fill the cupboard", and no signal means "buy what you need". Foods with the strongest signal go first. DIEESE publishes a month early in the next one. So in the main case a rule acting in month t uses published prices up to t-1 and the shelf price of month t, which the family can see.

1. **v2 forecast:** the price forecast for t+2 is above the shelf price.
2. **v2 warning:** the published rule, a chance of 25% or more.
3. **Common change:** the rule of `forecast_capitals.py`, applied to DIEESE.
4. **Last year:** the price of the target month one year earlier is above the shelf price.
5. **Season:** the average change over the same calendar months in all earlier years is positive.
6. **Always full,** with no signal.
7. **Buy when cheap:** the shelf price is below its average of the previous 12 months. No forecast.
8. **Swap:** no stock and no forecast. In a food group, move up to 25% of the usual amount of each food toward what is cheap today against its own average of the previous 12 months. Calories and protein of the group must not fall and the bill must not rise. Groups: rice, flour, bread and potatoes; and beef, milk and beans. Part of this saving comes from a cheaper diet that never changes. We report the part due to timing apart.

A generous case gives the forecasts no publication delay. A "perfect warning" knows every rise of 10% or more.

Months eaten: February 2017 to November 2026, the first with v2 warnings that can be acted on. The ceiling is also given for 2006 on.

## Main comparison

Saving per family per year of the ceiling, of the v2 forecast and of the swap. In reais at the latest 12 months' prices, as a share of the family's DIEESE basket and of the minimum wage. The 90% interval resamples blocks of 12 months, shared by all capitals, and capitals.

## Placebos

- Slide each v2 forecast in time by at least a year. The rule then buys as often, with no knowledge of the timing.
- Slide the "cheap today" signal of the swap in the same way. The timing part should vanish.

## Losses

Count capital-months and capital-years in which the family pays more than with no rule.

## Smallest effect

We will report the half-width of each interval as the smallest saving this test can tell from zero.

## What would change our mind

- We call the ceiling **small** if it is below 1% of a year of minimum wages in the main case. Then no better model can make the warning matter through stocking up.
- We call forecasting useful if v2 beats both its placebo and the best rule with no forecast, with the interval above zero.
- If the swap's timing part is not above zero, "buy what is cheap against its own usual price" is not supported, even if a cheaper fixed diet saves money.

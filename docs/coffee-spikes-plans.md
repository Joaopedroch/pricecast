# The plans behind the coffee spike study

Each plan was written on 30 December 2026 before opening the data it is about, and is copied here unchanged. They were not published in advance. The results are in [When coffee jumps in price, how long does it stay expensive?](coffee-spikes.md)

## What changed from the plans

- **First plan.** We added the 12-month rows and the highest price in 12 months. The checks judge the same spikes under each rule, except when the waiting time changes, so that they compare the same events. "From 2005 on" keeps the planned spikes that began in 2005 or later.
- **First plan, warning rule.** Changing the limit to 10% moved the chance by more than half its size, and so did inflation. The opening says so, as promised.
- **Second plan.** The rows of signs tested from 2005 were added later. The checks for the signs were not run, because no sign helped.
- **After both plans.** The fall of March 2009 in São Paulo was checked after we read DIEESE's note about its survey.

> ## The plan, written before looking at any price
>
> Written on 30 December 2026, before downloading any price for this study. We had read this repository's pages, which say that São Paulo coffee cost R$56.26 in November 2026 and that v2 sees almost no chance of a new jump. We also knew from the news that coffee became much dearer in 2021 and again in 2024 and 2025. We had seen the first month of each city's series, but no prices.
>
> **Question.** After ground coffee jumps, how likely is it to come back down within three and six months?
>
> **Prices.** DIEESE monthly average shelf price of coffee, R$ per kg, as published. Main city: São Paulo. Other city: Vitória, the second city already used in this project, in a state that grows mostly Robusta. Both start in January 1995, the first full year of the real, and end in November 2026.
>
> **Spike.** A month whose price is at least 10% above the price three months earlier, in exact decimals. The month before must not qualify. The *pre-jump price* is the price three months before the first such month.
>
> **Recovery.** Two consecutive months at or below 105% of the pre-jump price. The length of the spike is the number of months from the spike to the first of those two. "Recovered within three months" means that both months fall within three months of the spike, so the answer is known by then. The same applies to six.
>
> **No double counting.** A new spike can start only after the last one recovered, or 12 months after it began if it did not. An episode that did not recover is followed to the end of the data and stays in the table as unfinished. If a later spike starts first, its length still counts from its own pre-jump price. A missing month breaks a pair of months and is never filled in.
>
> **Estimate.** Episodes that began before 2015 give the chance of recovery, with a 95% Wilson interval. Episodes from 2015 on are the test, the same split as the other São Paulo tests here.
>
> **Comparison.** For every later spike we make two forecasts, using only São Paulo spikes whose three or six months had already passed:
>
> - *Historical average*: the share of all earlier spikes that recovered.
> - *Size rule*: the same share, counting only earlier spikes on the same side of their median first rise. The idea is that a bigger jump has further to fall.
>
> Shares are (recovered + 1) / (spikes + 2), so that no forecast is 0% or 100%. The score is the Brier score: the average squared miss, where 0 is perfect and always saying 50% scores 0.25. Vitória's later spikes are forecast from São Paulo's history.
>
> **What would count as a result.** We say that size helps only if it beats the historical average at both horizons in both cities. There will be few spikes, and both cities share the same coffee shocks, so even that would be a lead and not proof.
>
> **Checks.** Recovery within 2% and within 10%. A wait of 6 and of 24 months before a new spike can start. Only data from 2005 on, the period of the São Paulo page. Prices corrected by inflation (IPCA), because a price that never falls can still become cheaper next to everything else.
>
> **What would change our mind.** If the chance of recovery moves by more than half its size under these checks, the definition is driving the answer and we will say so in the opening.

> ## The second plan, for 14 cities we had not looked at
>
> Written on 30 December 2026, after seeing the results for São Paulo and Vitória and before looking at coffee prices in any other city or at any world price. We had checked only which months each file contains.
>
> **Why.** Two cities gave 26 spikes that share the same shocks. That is too few to say how rare a recovery is, to test a warning sign, or to know whether "seldom" is surprising at all.
>
> **Cities.** The 14 other capitals with DIEESE prices since 1995: Aracaju, Belém, Belo Horizonte, Brasília, Curitiba, Florianópolis, Fortaleza, Goiânia, João Pessoa, Natal, Porto Alegre, Recife, Rio de Janeiro and Salvador. The rules for a spike and a recovery stay exactly as in the first plan. A missing month is never filled in.
>
> **Uncertainty.** Cities share shocks, so spikes in the same year are not independent. Every range comes from drawing whole calendar years of spikes again, with replacement, 5,000 times.
>
> **Question 1. How rare is a recovery?** The share within 3, 6 and 12 months in the 14 new cities. Also, without any threshold for "back": the median price 6 and 12 months after a spike compared with the old price, and how often it was lower than in the month of the spike.
>
> **Question 2. Is that rarer than chance?** From each spike we let the price wander at random: its next monthly changes are drawn from that city's own history, in blocks of six months. We apply the same recovery rule to 2,000 such paths. If the observed share is lower, coffee spikes last longer than a random price would. If it is higher, they fade faster. If the 95% range of the difference includes zero, we cannot tell.
>
> **Question 3. Can anything known at the time tell short spikes from long ones?** Three yes or no signs, all fixed now:
>
> 1. *Size*: the first rise is below the median of earlier spikes (the rule from the first plan).
> 2. *World price, six months*: the world coffee price in reais rose less over the last six months than at the median earlier spike. A shelf price that rose without a push from the bean should fade sooner.
> 3. *World price already falling*: the world price in reais is lower than three months before.
>
> The world price is the plain average of World Bank Arabica and Robusta in dollars, times the monthly exchange rate of Banco Central. For each spike from 2015 on in the 14 cities, the chance is the share of earlier spikes with the same sign that recovered, from all 16 cities, using only results already known. It is compared with the share of all earlier spikes. A sign helps only if its gain in Brier score at six months has a 95% range above zero. We try three signs, so one success could still be luck.
>
> **Checks.** Prices corrected by inflation. Recovery within 2% and 10%. Each question again without the spikes of 2020 to 2026.
>
> **What would change our mind.** If the 14 cities show a six-month recovery share above one third, the opening of this page is wrong and will be rewritten.

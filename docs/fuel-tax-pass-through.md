# When Brazil cut the tax on gasoline, how much reached the pump?

**About all of it, in about a month.** In mid-2022 every Brazilian state cut its tax on gasoline in the same few weeks, some by R$0.60 a litre and some by R$1.25. Where the tax fell by one real more, the pump price fell by R$1.13 more. The 95% range is R$0.84 to R$1.42, so we cannot tell it from exactly one real. We can rule out that drivers got nothing, and in the planned test a pass-through as low as a half looks unlikely. One later check weakens this: with the starting price held fixed, the number is R$0.68, with a range of R$0.07 to R$1.30.

**We could not measure the rises well enough to compare.** In the main test, the rise of June 2023 passed on 0.71 (0.23 to 1.20), but that number leans on three states. The answer to "do cuts pass through as fully as rises?" is still open.

![Two charts. Above: states that cut the gasoline tax more saw a larger fall in the pump price. Below: the share of the cut that reached the pump goes from none to all in about five weeks.](../assets/fuel-tax-pass-through.svg)

## Run it

```sh
pip install "numpy>=2.0"
python tools/fuel_tax_pass_through.py fetch
python tools/fuel_tax_pass_through.py report
python tools/fuel_tax_pass_through.py check
python tools/fuel_tax_pass_through.py extra
```

The first command downloads about 35 MB from ANP, the fuel regulator. The others take seconds. `chart` redraws the picture.

## Results

1 means the whole tax change reached the price. 0 means none did. The federal tax cut and refinery prices are shared by all states, so they do not count here.

| Gasoline | Share passed on | 95% range | By chance |
| --- | --- | --- | --- |
| **The cut, June to August 2022** | **1.13** | 0.84 to 1.42 | 0.0001 |
| The rise, June 2023 | 0.71 | 0.23 to 1.20 | 0.015 |
| The rises, March and April 2023 | 1.28 | -0.06 to 2.61 | 0.060 |
| June 2023 rise minus the cut | -0.42 | -0.92 to 0.09 | |

"By chance" is how often shuffled tax changes gave a result at least as large.

### Did the placebos hold?

| Should be zero | Slope | 95% range |
| --- | --- | --- |
| Diesel on the gasoline cut, own tax held fixed | 0.17 | -0.23 to 0.58 |
| Diesel on the June 2023 rise | -0.08 | -0.57 to 0.41 |

Both ranges include zero, so the test passed by the rule we set. The ranges are wide: they would miss a small problem.

**False dates give a stricter range.** While the tax was frozen, the same calculation on 22 false dates gave slopes from -0.51 to 0.26. None came near 1.13. But their spread (0.22) is larger than our error estimate (0.14). Taking the larger one, the range for the cut is about 0.7 to 1.6.

### How fast?

| First day of the week | Cut, share so far | First day of the week | June 2023 rise, share so far |
| --- | --- | --- | --- |
| 26 June 2022 (cuts begin) | -0.01 | 28 May 2023 (rise on 1 June) | 0.27 |
| 3 July | 0.45 | 4 June | 1.08 |
| 10 July | 0.58 | 11 June | 1.07 |
| 17 July | 0.88 | 18 June | 0.91 |
| 24 July | 0.92 | 25 June | 0.89 |
| 31 July | 0.98 | 2 July | 0.86 |
| 7 August | 1.13 | 9 July | 0.76 |

The cut reached half of its final effect in the week of 10 July and 90% in the week of 7 August. The rise was there in the first full week. That looks like "up fast, down slowly", but we cannot claim it: the gap between the rise's first full week and the week of 10 July 2022 is 0.49, with a range from -0.27 to 1.26. States also cut on different days.

The later national rises have no comparison group, so they only show timing. In the two weeks after, the average price was higher by:

| Rise | Tax, R$ | Price, R$ | Other weeks with a step this large |
| --- | --- | --- | --- |
| 1 February 2024 | 0.15 | 0.21 | 5% |
| 1 February 2025 | 0.10 | 0.19 | 6% |
| 1 January 2026 | 0.10 | 0.11 | 9% |

We did not check what else moved in those weeks. Refinery and ethanol prices could explain part of it.

### Trying to break it

| The cut | Share | 95% range |
| --- | --- | --- |
| As planned | 1.13 | 0.84 to 1.42 |
| Without Bahia and Amazonas (private refineries) | 1.19 | 0.93 to 1.45 |
| Weighted by stations surveyed | 1.10 | 0.57 to 1.64 |
| State capitals only | 1.20 | 0.90 to 1.51 |
| Rate part only as the dose | 1.22 | 0.94 to 1.50 |
| Gasoline minus diesel in the same state (added later) | 0.96 | 0.70 to 1.21 |
| Holding the price level before the cut fixed (added later) | 0.68 | 0.07 to 1.30 |

Leaving out one state gives 1.03 (without Roraima) to 1.19 (without Rio de Janeiro).

**The last row is the weakest point.** States with dearer gasoline also cut the tax more. If dear states were going to get cheaper anyway, part of the 1.13 is not the tax. Holding the starting price fixed leaves a range that excludes zero and says little else.

**The June 2023 rise is fragile.**

- Without Alagoas, Amazonas and Piauí, the three states where the fixed rate meant a small cut, it falls to 0.14 (-0.46 to 0.74).
- With the May price level held fixed it is 0.18 (-0.80 to 1.16).
- Weighted by stations it is 0.39 (-0.55 to 1.33).
- On 167 later false dates, when every state had the same tax, 4% gave a slope as large.

So June 2023 tells us that the tax arrived quickly in the first weeks. It does not tell us how much stayed.

Hydrous ethanol, a substitute, also fell more where gasoline tax was cut more (0.37, -0.01 to 0.75, with its own tax held fixed). As planned, we report it as a spillover and not as a test.

## What it says about groceries

The [grocery study](https://github.com/Tokens4Humanity/pricecast/pull/11) estimated a four-month effect of 0.33 (range 0.05 to 0.61). A failed placebo check means other factors could explain the change in grocery prices.

- **State taxes can reach Brazilian prices nearly in full within weeks.** Slow or absent pass-through is not a general rule here. A third is low next to gasoline.
- **It does not say that shops kept the other two thirds.** For gasoline we know the tax per litre. For groceries that study knew only the standard rate, and many foods pay less.
- **The yardstick matters.** Measured with the grocery study's formula, which uses only the standard rate and the shelf price, the same gasoline cut scores 0.77 (0.51 to 1.04) and not 1.13.
- **The direct check was too weak.** Gasoline paid the same rises of March and April 2023 that the grocery study used. It scored 1.28, with a range from nothing to more than all. It neither clears nor sinks the grocery design.

The next step for groceries is a table of the rate each product really pays. Without it, 0.33 cannot be read as a pass-through share.

Gasoline is also a special case. The tax is collected once, at the refinery, as a known amount per litre. Prices are on a sign by the road, and the cut was national news. Expect less from a packet of biscuits.

## Limits

- **There are 27 states, not thousands of prices.** Ranges come from leaving out whole states.
- **State prices drifted more than we expected**: R$0.15 between states in the frozen weeks, not the R$0.10 of the plan. The cut test can tell full from about half, not from 80%.
- **A small trend was there before.** From April to June 2022, prices were already easing in the states that later cut more. It may add 0.1 to 0.3 to the 1.13.
- **The tax cut in the table is what the ministry expected.** It combines each state's rate with the published tax base. We checked it against Rio Grande do Sul's own number (R$0.71) and against Acre's (25% of R$6.79 to 17% of R$5.32). We did not read every state decree.
- **Dates are approximate.** São Paulo acted on 27 June, most states around 1 July, Mato Grosso do Sul on 6 July and Acre on 8 July. Piauí's law is dated 12 July. The table by week mixes these.
- **ANP was changing its survey in 2022.** The number of cities and stations grew. The capitals-only row is the check for that.
- **Only the state tax is measured.** The federal cut of R$0.69 was the same everywhere, so this method cannot see it.
- **Rates in the table for 2022 were worked back from the ministry's numbers**, to about half a point. They are used only in the grocery yardstick row.

## Earlier work

[Moreira and Pontual Ribeiro](https://aaep.org.ar/works/works2025/24.pdf) followed the twice-monthly changes in the gasoline tax base in small cities from 2006 to 2020 and found pass-through very close to one in both directions, with no anticipation. Our cut agrees, for a much larger change that came later. A brief search found no study that compares states by the size of their 2022 cut, but it was a brief search.

## Sources

- Prices: [ANP weekly survey](https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/serie-historica-do-levantamento-de-precos). Not included here. For the week before the cut, our reading matches the ministry's list to the cent for 27 states and three fuels.
- The 2022 cut by state: [energy ministry table, 4 July 2022](https://www.gov.br/mme/pt-br/assuntos/noticias/decreto-determina-a-divulgacao-transparente-dos-precos-dos-combustiveis-em-postos/ADI7164PLP182022v20220704_v92.pdf). New tax base: [Convênio ICMS 82/2022](https://www.legisweb.com.br/legislacao/?id=433326). Cross-checks: [Rio Grande do Sul](https://estado.rs.gov.br/upload/arquivos/coletiva-1-de-julho-de-2022.pdf), [Acre](https://sovos.com/pt-br/blog/tributos/reducao-do-icms-apos-relutar-acre-e-o-ultimo-estado-do-pais-a-reduzir-o-icms-de-25-para-17/).
- Roraima already at 23%: [Folha BV](https://www.folhabv.com.br/cotidiano/roraima-oficializa-reducao-do-icms-sobre-combustiveis/). The ministry's table used 25%. With 25% the result is 1.12.
- Tax by state in the second half of May 2023, from Fecombustíveis: [Canaltech](https://canaltech.com.br/veiculos/por-que-a-gasolina-ja-vai-ficar-mais-cara-a-partir-de-amanha-251318/), and the same numbers in [Jornal Opção](https://www.jornalopcao.com.br/economia/preco-da-gasolina-sobe-nesta-quinta-com-novo-icms-veja-valores-495824/).
- Rate rises of 2023: [Sovos](https://sovos.com/pt-br/blog/tributos/12-estados-aumentam-a-aliquota-do-icms-em-2023/). Tax base of March 2023: [Ato COTEPE/PMPF 5/2023](https://www.legisweb.com.br/legislacao/?id=442625). Sergipe set 22% for 12 days and then 19%. We use 19%.
- Later rises: [Convênio ICMS 173/2023](https://www.normasbrasil.com.br/norma/convenio-173-2023_451210.html) (2024), [O Povo](https://mais.opovo.com.br/jornal/economia/2025/09/09/icms-em-gasolina-e-etanol-sobe-rs-010-em-2026-diesel-sobe-rs-005.html) (2025 and 2026).

## What changed from the plan

- Added after seeing the results: gasoline minus diesel, the price level held fixed for the cut, June 2023 without three states, later false dates, the comparison of speeds and the grocery yardstick. The command `extra` prints them, except the price level, which is in `check`.
- We initially expected every state to adopt the tax cut by 8 July. We later found that the law in Piauí was dated 12 July.
- The tax table gained a column with the 2022 rate after the cut, and Rondônia's rates were restated (17.5% and 26%). The doses did not change.

## The plan, written before looking at any result

Written on 30 December 2026. The tax table ([fuel-tax-doses.csv](fuel-tax-doses.csv)) was built first. No price file had been opened. We had seen news reports that gasoline fell everywhere in July 2022, and the ministry's list of pump prices for the week before the cut.

**Question.** When a state cuts the tax on gasoline, how much of the cut reaches the driver, how fast, and does a cut pass through as fully as a rise?

**Why gasoline.** The [grocery study](https://github.com/Tokens4Humanity/pricecast/tree/main/docs) had to use each state's standard rate, because the rate each product really pays is not in one table. For gasoline the tax in reais per litre is published for every state. The unknown dose becomes a known one.

**Prices.** ANP weekly average pump price of regular gasoline, by state, 27 states. One number per state per week.

**The cut (main test).** Complementary Law 194 of 23 June 2022 capped the rate. On 1 July the price used to compute the tax also changed, from a value frozen in November 2021 to a 60-month average. States acted between 23 June and 8 July. The dose is the fall in ICMS in R$ per litre, rate part plus base part, from the energy ministry's table of 4 July 2022. It runs from R$0.61 to R$1.25. Roraima is corrected: it already charged 23%, not 25%.

- Before: the two weeks from 12 to 25 June 2022. After: the four weeks from 31 July to 27 August 2022.
- Estimate: across the 27 states, the slope of the price change on the tax change. 1 is full pass-through, 0 is none.
- What every state shares (the federal tax cut of R$0.69 on the same date, refinery prices, oil) goes into the intercept and does not count.

**The rises.**

- *June 2023 (main rise).* On 1 June 2023 every state moved to R$1.22 per litre. The dose is 1.22 minus the state's tax in the second half of May 2023 (Fecombustíveis). It runs from -R$0.12 to +R$0.30. Before: 14 to 27 May. After: 2 to 29 July 2023, the same distance from the change as in the cut.
- *March and April 2023.* Twelve states raised the standard rate between 8 March and 1 April, and gasoline paid it. The dose is the rate rise times the tax base of 1 March. Before: 12 to 25 February. After: 30 April to 27 May 2023. These are the same tax rises as in the grocery study, so this is its missing positive control: a product known to pay the full rise.
- *National rises* (February 2024, February 2025, January 2026). All states move together, so there is no comparison group. We only describe them.

**Placebos.**

1. *Diesel S10 on the gasoline dose*, with diesel's own tax change held fixed. It should not move with the gasoline tax. This applies to the cut and to June 2023.
2. *False dates.* Between November 2021 and June 2022 the tax was frozen. The same calculation on every window that ends before the law should give slopes around zero.
3. Hydrous ethanol and natural gas are not clean placebos. Ethanol is a substitute and its own tax was cut in the same weeks. Natural gas is sold in few states. We report ethanol with its own tax held fixed, as a spillover and not as a test.

**Speed.** The slope for each week from 12 weeks before to 16 weeks after. We report the first week that reaches half, and 90%, of the main estimate.

**Uncertainty.** One observation per state, so 27 clusters. 95% range from leaving out one state at a time (jackknife, t with 25 degrees of freedom). Second test: shuffle the doses between states 10,000 times. For cut against rise, the difference is computed leaving out the same state in both.

**What we could detect.** If state prices drift apart by about R$0.10 in these weeks, the standard error is about 0.11 for the cut, 0.16 for June 2023 and 0.33 for March and April. So the cut can tell full from 70%. The June rise can tell full from half. The spring rises can only tell full from nothing. We will measure the drift on the frozen weeks and report it.

**Checks.** Leave one state out. Leave out Bahia and Amazonas, whose refineries are private. Weight by stations surveyed. Use only the rate part as the dose, since the states chose neither part of it but the law set the cap. Recount with state capitals only, from ANP's city file. For June 2023, hold the May price level fixed, because the old tax partly followed local prices.

**What would change our mind.**

- If the diesel range excludes zero, or false dates often give slopes as large as the estimate, the design has failed and the number is a lead only.
- If the range for the cut includes 1, we cannot say that anyone kept part of the cut.
- We claim that cuts and rises differ only if the range of the difference excludes zero.

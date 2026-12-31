# When coffee jumps in price, how long does it stay expensive?

**Usually longer than a year.** Since 1995, coffee has had 180 separate jumps of at least 10% in 16 Brazilian capitals. Six months later the price was back near the old one in 16 of them (9%). A year later, in 32 (18%). In the 14 capitals we kept for a blind test, the typical price was still 18% above the old one after six months.

**Coffee is not especially stubborn.** Prices that move at random, with the same ups and downs, come back about as rarely. A rise of 10% is seldom undone by luck, so do not wait for it.

**No warning sign we planned could tell short spikes from long ones.** The size of the jump did not help, and neither did the world coffee price.

Here "back" means two months in a row at most 5% above the old price. The answer depends on that choice, and on inflation: [see how much](#trying-to-break-it).

![Share of coffee spikes still above the old price in 14 capitals. After 12 months 83% are still high, against 77% for prices moving at random.](../assets/coffee-spikes-capitals.svg)

## Run it

```sh
python tools/coffee_spikes.py fetch
python tools/coffee_spikes.py report
python tools/coffee_spikes.py check
python tools/coffee_spikes.py capitals
```

It needs Python 3.11 or later and no packages. Each command takes a few seconds and `fetch` under two minutes. `chart` redraws the pictures. Prices stay in `prices/`, which is not published.

## 14 capitals we had not looked at

The issue asks about São Paulo and one other city. Two cities are too few to say how rare a recovery is, so we wrote a second plan and only then opened 14 more. Ranges come from drawing whole calendar years again, because one harvest or exchange rate shock hits many cities together.

| Recovered within | Spikes | Share | 95% range | Random paths | Difference | 95% range |
| --- | --- | ---: | --- | ---: | ---: | --- |
| 3 months | 5 of 154 | 3% | 1% to 7% | 4% | -0 | -3 to +3 |
| 6 months | 13 of 154 | 8% | 4% to 15% | 12% | -4 | -8 to +2 |
| 12 months | 27 of 154 | 18% | 10% to 29% | 23% | -5 | -13 to +5 |

"Random paths" start from the same jump and then draw their next changes from that city's own history. Differences are in percentage points. Every range includes zero, so we cannot say that real spikes last longer or shorter than luck.

Without choosing any limit for "back":

| After the spike | Median price against the old one | 95% range | Lower than in the spike month | 95% range |
| --- | ---: | --- | ---: | --- |
| 6 months | +18% | +14% to +29% | 33% | 22% to 48% |
| 12 months | +25% | +19% to +40% | 25% | 16% to 37% |

Six months after a jump, the price was lower than at the jump in one spike of three. In the other two, waiting would not have helped.

## Can anything known at the time tell which spikes will last?

We forecast each later spike from earlier ones only. The Brier score is the average squared miss, and lower is better. "Average" uses the share of all earlier spikes that recovered. "With the sign" uses only those that looked alike.

| Sign | Test | Within | Spikes | Average | With the sign | Gain | 95% range |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| Small first rise | From 2015 | 6 months | 44 | 0.048 | 0.052 | -0.004 | -0.010 to -0.001 |
| Small first rise | From 2005 | 6 months | 89 | 0.074 | 0.075 | -0.000 | -0.005 to +0.006 |
| World price rose little in 6 months | From 2015 | 6 months | 44 | 0.047 | 0.048 | -0.001 | -0.003 to +0.001 |
| World price rose little in 6 months | From 2005 | 6 months | 89 | 0.074 | 0.076 | -0.002 | -0.006 to +0.004 |
| World price already falling | From 2015 | 6 months | 44 | 0.048 | 0.049 | -0.001 | -0.003 to +0.002 |
| World price already falling | From 2005 | 6 months | 89 | 0.074 | 0.081 | -0.006 | -0.021 to +0.005 |

No sign helped. But the planned test was weak: of the 44 spikes from 2015 on, only 2 ended within six months, so there was almost nothing to get right. The rows from 2005 were added later to have more cases, and they agree. A sign that helps a little could still exist.

## São Paulo and Vitória, spike by spike

![Three charts of São Paulo coffee after a jump. In 1998 the price was first back in month 3. After April 2005 it took 60 months, with a new jump and a survey change on the way. After September 2024 it rose more than 80% and was still 37% above the old price 26 months later.](../assets/coffee-spikes.svg)

The old price is the one three months before the jump. "Open after 26" means that it was not back 26 months later, in November 2026. The longest open spike, from 1999, is not drawn.

### São Paulo

| Spike began | Before (R$/kg) | First rise | Highest in 12 months | First month back |
| --- | ---: | ---: | ---: | --- |
| 1997-02 | 5.49 | +13.5% | +44% | 21 |
| 1998-02 | 7.14 | +10.6% | +12% | 3 |
| 1999-02 | 5.76 | +17.9% | +45% | open after 333 |
| 2002-11 | 6.04 | +17.2% | +48% | open after 288 |
| 2005-04 | 9.90 | +10.2% | +28% | 60 |
| 2007-02 | 11.05 | +11.2% | +19% | 25 |
| 2012-12 | 13.54 | +10.0% | +12% | 4 |
| 2014-07 | 13.48 | +10.1% | +15% | open after 148 |
| 2017-04 | 19.86 | +10.1% | +13% | 15 |
| 2020-05 | 18.42 | +17.3% | +29% | open after 78 |
| 2021-09 | 22.94 | +15.8% | +83% | open after 62 |
| 2024-09 | 41.06 | +11.3% | +81% | open after 26 |

### Vitória

| Spike began | Before (R$/kg) | First rise | Highest in 12 months | First month back |
| --- | ---: | ---: | ---: | --- |
| 1995-06 | 5.18 | +10.4% | +10% | 6 |
| 1997-03 | 4.23 | +31.7% | +64% | 49 |
| 1999-02 | 5.15 | +28.9% | +29% | 2 |
| 1999-11 | 4.98 | +17.1% | +29% | 12 |
| 2002-06 | 3.27 | +10.4% | +80% | open after 293 |
| 2003-09 | 5.58 | +15.2% | +28% | open after 278 |
| 2006-02 | 6.76 | +10.1% | +38% | open after 249 |
| 2009-04 | 8.26 | +14.8% | +16% | open after 211 |
| 2011-03 | 9.31 | +14.0% | +28% | open after 188 |
| 2012-10 | 12.26 | +13.2% | +20% | 12 |
| 2016-01 | 12.23 | +12.6% | +44% | open after 130 |
| 2017-02 | 16.23 | +11.6% | +17% | 11 |
| 2021-05 | 12.99 | +11.5% | +154% | open after 66 |
| 2024-05 | 25.24 | +11.5% | +154% | open after 30 |

### How often did it come back?

A second month must confirm the return inside the period. So the spike of 1998, first back in month 3, was over in month 4 and does not count as "within 3 months".

| Recovered within | City | Before 2015 | 95% range | 2015 on |
| --- | --- | --- | --- | --- |
| 3 months | São Paulo | 0 of 8 | 0% to 32% | 0 of 4 |
| 3 months | Vitória | 1 of 10 | 2% to 40% | 0 of 4 |
| 6 months | São Paulo | 2 of 8 | 7% to 59% | 0 of 4 |
| 6 months | Vitória | 1 of 10 | 2% to 40% | 0 of 4 |
| 12 months | São Paulo | 2 of 8 | 7% to 59% | 0 of 4 |
| 12 months | Vitória | 2 of 10 | 6% to 51% | 1 of 4 |

We also tried the size of the first rise here, on the eight spikes from 2015 on. None of the eight ended within six months, so that test could not show anything. `report` prints it.

## Trying to break it

The first rows judge the same spikes by another rule. The last two change which spikes are counted.

| 14 new cities | Within 3 months | Within 6 months | Random paths, 6 months | Within 12 months | Still open |
| --- | --- | --- | ---: | --- | ---: |
| As planned | 5 of 154 | 13 of 154 | 12% | 27 of 154 | 91 |
| Same spikes, within 2% of the old price | 1 of 154 | 5 of 154 | 7% | 15 of 154 | 103 |
| Same spikes, within 10% of the old price | 24 of 154 | 43 of 154 | 31% | 52 of 154 | 70 |
| Same spikes, corrected by inflation | 15 of 154 | 32 of 154 | 28% | 51 of 154 | 46 |
| Same spikes, only before 2020 | 4 of 123 | 11 of 123 | 12% | 24 of 123 | 63 |
| Same spikes, only from 2005 on | 3 of 89 | 7 of 89 | 14% | 12 of 89 | 66 |
| 6 months before a new spike | 5 of 194 | 17 of 194 | 12% | 37 of 194 | 113 |
| 24 months before a new spike | 5 of 129 | 10 of 129 | 12% | 16 of 129 | 78 |

- **The limit for "back" matters.** At 10% above the old price, recoveries within six months go from 8% to 28%. That is a loose limit: a jump of 10.1% needs almost no fall to pass.
- **So does inflation.** In reais of November 2026, 21% were back within six months and 33% within a year. Some coffee gets cheaper next to everything else while its price tag stays up. Vitória moves the most, from 1 of 14 to 7 of 14, because several of its jumps hovered just above the limit.
- **Neither changes the comparison with luck.** Random paths recover more often too under both. Only the strict 2% limit hints at a difference: 3% of real spikes came back, against 7% on random paths.
- **São Paulo's longest finished spikes are doubtful.** Those of 2005 and 2007 ended only after coffee fell by 16% in March 2009. The next largest fall among the 16 capitals that month was 7%, and [DIEESE says](https://www.dieese.org.br/analisecestabasica/2009/200903cestabasica.pdf) it was changing its survey then. It does not name coffee. Without that fall both would still be open. The six-month count stays at 2 of 12.

## What others found

- **Shelves do follow the bean.** In Brazil from 1996 to 2006, retail prices took [four to five months](https://www.alice.cnptia.embrapa.br/alice/bitstream/doc/1180939/1/CNPCa-1939-AA.pdf) to absorb 90% of a shock to the farm price (Ferreira and others, 2011). So a slow shelf alone does not explain spikes that last for years.
- **Falls are not clearly slower than rises.** A [study of US coffee](https://ageconsearch.umn.edu/record/7253/files/er070038.pdf) found no "robust evidence that coffee prices respond more to increases than to decreases in costs" (Leibtag and others, 2007).
- **The latest spike fits.** In November 2026, coffee was cheaper than a year before in all 27 capitals, by 8% to 26%, after [a record harvest](https://www.dieese.org.br/analisecestabasica/2026/202611cestabasica.pdf). In São Paulo it still cost 37% more than before the jump of 2024.

A short search found no earlier study of how long price spikes last in shops.

## Limits

- **180 spikes are far fewer independent cases.** Many are the same national shock seen from different cities. The ranges allow for that by year, but a shock can cross into the next year.
- **A spike can hide another.** While one is open, a new jump counts only after 12 months. In Vitória, the spike of June 2002 was back at the old price one month later, only for that month, and the larger jump of October 2002 was absorbed into it.
- **"Open" does not mean rising.** After September 2024, São Paulo peaked at R$74.38 in June 2025 and fell to R$56.26 by November 2026.
- **The survey changed.** DIEESE revised shops, brands and units [in January 2016](https://www.dieese.org.br/metodologia/metodologiaCestaBasica2016.pdf). It collected prices remotely [from March 2020](https://www.dieese.org.br/analisecestabasica/2020/202004cestabasica.pdf) and warned that they could be too low or too high.
- **Missing months stay empty.** Belo Horizonte and Brasília miss one month each. Aracaju starts in September 1995.
- **Nothing here explains why.** Harvests, stocks and exports were left out.

## Sources

- Shelf prices: [DIEESE basic basket survey](https://www.dieese.org.br/cesta/), read on 30 December 2026. Not included here.
- World coffee prices: World Bank monthly file, from its [commodity markets page](https://www.worldbank.org/en/research/commodity-markets).
- Exchange rate and inflation (IPCA, from IBGE): Banco Central do Brasil, series [3698](https://api.bcb.gov.br/dados/serie/bcdata.sgs.3698/dados?formato=json&dataInicial=01/01/1995&dataFinal=31/12/2026) and [433](https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/01/1995&dataFinal=31/12/2026).

## Plans

[Two plans](coffee-spikes-plans.md) were written before each step, with what we already knew and what we changed later. They were not published in advance, so you have only our word for the order.

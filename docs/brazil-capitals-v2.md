# 90-day grocery forecasts for 15 Brazilian capitals (v2)

[`tools/dieese_forecast.py`](../tools/dieese_forecast.py) freezes the v2 grocery forecast and jump-warning model developed on São Paulo and applies it blind to the other 15 Brazilian capitals with pre-2005 [DIEESE](https://www.dieese.org.br/cesta/) monthly price series.

![Frozen São Paulo v2 model tested blind on 15 unseen Brazilian capitals](../assets/brazil-capitals-v2.png)

## What changed from v1

Two changes from the São Paulo v2 development work (`2015-01` to `2025-11` selection window, `2025-12` to `2026-11` held-out year) account for the gain:

- **Causal 60-month rolling z-score margins.** The v1 pooled models mixed raw log differences `log(shelf) - log(upstream)` across foods quoted in different units, such as R$/kg against R$/metric ton or 900 ml bottles. Replacing raw gaps with `causal_rolling_z` (60-month window, 24-month minimum, 12-month expanding fallback, clipped to `[-5, 5]`) makes every margin unit-invariant and improved all seven pooled models on São Paulo (`ridge pooled` `4.43%` to `4.04%`, `knn15` `4.58%` to `4.28%`, `mlp` `4.36%` to `4.08%`, `gp` `4.39%` to `4.15%`, `random forest` `4.27%` to `4.12%`, `svr` `4.47%` to `4.38%`, `boosted trees` `4.37%` to `4.28%`).
- **World Bank Robusta coffee.** Brazilian roast-and-ground coffee blends Arabica and Conilon (Robusta). Adding World Bank `Coffee, Robusta` cut São Paulo coffee error from `3.72%` to `3.38%` over `2015–Nov 2025`, and from `5.44%` to `3.25%` in the held-out year (beating today's price at `4.92%`).

Overall on São Paulo, v2 lowered average miss from `4.10%` to `3.84%` (`+0.26` percentage points, 90% CI `+0.16` to `+0.40`, White's Reality Check across all tested variants `p = 0.009`), and from `3.66%` to `3.13%` in the held-out year (`5.04%` for today's price).

**What did not help.** Four ideas failed on São Paulo and were left out of the frozen v2 model: IPCA inflation deflation (`4.00%` vs. `3.93%`), exponential recency decay with a 60-month half-life (`3.94%` vs. `3.93%`), a 10-year rolling training cutoff (`3.92%` vs. `3.93%` on `2015–Nov 2025`, hurting the held-out year `3.53%` vs. `3.22%`), and tree-based jump classification (`HistGradientBoostingClassifier`, `PR-AUC = 0.4184`), which overfit on roughly 70 jump events and dragged down the probability ensemble.

## Blind results across 15 unseen capitals

Evaluated untouched across all 15 unseen pre-2005 DIEESE capitals (`10,705` food-months from `2015-01` to `2026-11`), frozen v2 beat today's price in **15 of 15 capitals** and on **5 of 5 foods**, both across the full 12-year span and in the latest year (`2025-12` to `2026-11`). Confidence intervals use moving-block bootstrap (`L = 6`, `B = 5000`) clustered by calendar month so national price shocks are not treated as independent across cities. Corrected on 30 December 2026: the first version drew the middle months of a short period too often, which mainly affected the latest year (it said +0.82 to +1.68).

| Period (15 blind capitals) | Frozen v2 | Today's price | Year-ago price | Gain vs. today (90% CI) | Capitals won |
| --- | ---: | ---: | ---: | ---: | ---: |
| All (`2015-01` to `2026-11`, `n=10,705`) | **4.42%** | 5.65% | 14.97% | +1.24 pts (+0.93 to +1.54) | 15 / 15 |
| `2015-01` to `2025-11` | 4.50% | 5.71% | — | +1.21 pts (+0.89 to +1.55) | 15 / 15 |
| Latest year (`2025-12` to `2026-11`) | **3.50%** | 4.99% | — | +1.49 pts (+0.90 to +2.08) | 15 / 15 |

In the `2025-09` to `2026-11` Vitória comparison window (`n = 75` forecasts), frozen v2 scored **4.29%** average miss against **6.36%** for unchanged prices (`-2.07` percentage points, a 33% relative error reduction).

### By food

| Food | Today's price (all) | Frozen v2 (all) | Gain (all) | Today's price (latest year) | Frozen v2 (latest year) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coffee | 5.67% | **4.32%** | +1.35 | 5.14% | **3.29%** |
| Soybean oil | 7.35% | **5.76%** | +1.60 | 4.53% | **4.33%** |
| Beef | 3.83% | **3.18%** | +0.65 | 3.17% | **2.25%** |
| Rice | 5.79% | **4.44%** | +1.34 | 7.02% | **4.13%** |
| Sugar | 5.62% | **4.39%** | +1.24 | 5.12% | **3.51%** |

### By capital

| Capital | Today (all) | Frozen v2 (all) | Gain | Today (latest yr) | Frozen v2 (latest yr) | Jumps (2017–26) | BSS | PR-AUC | 80% interval cov |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| João Pessoa | 5.35% | 3.88% | +1.47 | 4.88% | 3.38% | 78 | +32.2% | 0.61 | 75.8% |
| Natal | 5.28% | 3.89% | +1.39 | 4.11% | 2.95% | 61 | +27.0% | 0.52 | 78.7% |
| Vitória | 6.37% | 4.99% | +1.38 | 6.49% | 4.40% | 94 | +19.6% | 0.50 | 79.3% |
| Fortaleza | 5.13% | 3.78% | +1.35 | 4.30% | 2.84% | 72 | +23.6% | 0.50 | 76.6% |
| Belém | 5.93% | 4.62% | +1.31 | 5.36% | 3.81% | 84 | +24.3% | 0.53 | 74.3% |
| Salvador | 5.63% | 4.33% | +1.30 | 4.48% | 2.98% | 70 | +32.1% | 0.60 | 82.4% |
| Goiânia | 6.22% | 4.92% | +1.30 | 4.75% | 3.71% | 92 | +18.3% | 0.47 | 77.0% |
| Porto Alegre | 5.31% | 4.05% | +1.26 | 4.80% | 3.27% | 74 | +33.4% | 0.65 | 76.0% |
| Recife | 5.12% | 3.88% | +1.24 | 4.46% | 3.19% | 71 | +29.0% | 0.56 | 77.6% |
| Florianópolis | 5.65% | 4.46% | +1.19 | 4.69% | 3.64% | 79 | +22.3% | 0.48 | 80.7% |
| Rio de Janeiro | 5.58% | 4.42% | +1.16 | 5.83% | 3.70% | 69 | +21.4% | 0.48 | 75.0% |
| Curitiba | 5.51% | 4.36% | +1.14 | 5.37% | 3.37% | 81 | +23.4% | 0.49 | 78.3% |
| Aracaju | 5.69% | 4.66% | +1.03 | 4.41% | 2.92% | 80 | +24.3% | 0.52 | 81.0% |
| Brasília | 6.26% | 5.25% | +1.01 | 5.23% | 4.15% | 74 | +28.8% | 0.58 | 71.6% |
| Belo Horizonte | 5.77% | 4.78% | +0.99 | 5.75% | 4.22% | 76 | +17.1% | 0.42 | 79.8% |

## Calibrated jump warnings (exact Decimal >= 10%)

From `2017-01` to `2026-11`, the 15 blind capitals contain `8,905` food-months with **`1,155` jumps (`13.0%`)**, **`358` separate episodes** (consecutive jump months of one product), and **`256` clean onsets** (episodes whose opening month had prior 3-month shelf inflation under `5%`).

`prob_v2` averages two linear/quantile probability models 50/50: regularized `LogisticRegression` and a normal tail above `log(1.10)` built from `QuantileRegressor` (`q50` and `q80 - q50`).

- **Calibration and skill:** Brier score **`0.0855`** vs. **`0.1139`** for the expanding base rate (`+24.9%` Brier Skill Score; `+0.0284`, 90% CI `+0.0162` to `+0.0439`), LogLoss **`0.2844`** vs. `0.3912`, PR-AUC **`0.5177`** (vs. `0.2851` for 3-month shelf rise and `0.4648` for 3-month Paraná farm rise), and ECE **`0.0299`**. BSS is positive in **15 of 15 capitals**.
- **Interval coverage:** The out-of-sample 80% interval `[q10, q90]` covered **`77.6%`** of actual prices across `8,905` unseen food-months.

| Rule | Warnings | Hits | Precision | Recall | Episodes (any) | Episodes (onset) | Clean onsets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Shelf price rose (top 20%) | 1,781 | 566 | 31.8% | 49.0% | 200/358 (56%) | 111/358 (31%) | 28/256 (11%) |
| Farm price rose (top 20%) | 2,124 | 698 | 32.9% | 60.4% | 208/358 (58%) | 168/358 (47%) | 104/256 (41%) |
| `prob_v2` causal top 20% | 2,141 | 799 | 37.3% | **69.2%** | **262/358 (73%)** | **199/358 (56%)** | **117/256 (46%)** |
| Watch (`P >= 25%`) | 1,026 | 544 | **53.0%** | 47.1% | 193/358 (54%) | 97/358 (27%) | 43/256 (17%) |
| Warning (`P >= 40%`) | 499 | 329 | **65.9%** | 28.5% | 135/358 (38%) | 42/358 (12%) | 17/256 (7%) |

## Repeat or score a forecast

Offline unit tests run with the Python standard library only. Running the full ML pipeline requires [`requirements-v2.txt`](../requirements-v2.txt) and downloading the World Bank Pink Sheet monthly `.xlsx` (`worldbank-pink-sheet-*.xlsx`) into your local `prices/dieese-v2/` folder:

```sh
python -m unittest discover -s tests
pip install -r requirements-v2.txt
python tools/dieese_forecast.py capitals
python tools/dieese_forecast.py fetch vitoria --data-dir prices/dieese-v2 --through 2026-11
# Save the World Bank Pink Sheet monthly file as prices/dieese-v2/worldbank-pink-sheet-*.xlsx
python tools/dieese_forecast.py forecast prices/dieese-v2/vitoria.html --data-dir prices/dieese-v2 --made 2026-12-29 --out forecasts/brazil-2027-02/vitoria.csv
```

These commands repeat the February 2027 forecast. For a new one, leave out `--through` and `--made`, and write to a new file. The tool then downloads every month DIEESE has published, forecasts three months after the last one and records today's date (UTC). The World Bank file and the exchange rates must reach that last month too. If one of them is late, stop earlier with `--through`.

To repeat the past forecasts of one downloaded city, run the backtest. It takes under a minute on a 10-core laptop. The [São Paulo page](sao-paulo-v2.md) shows an example.

```sh
python tools/dieese_forecast.py backtest prices/dieese-v2/vitoria.html
```

When official prices for `2027-02` are released, score any capital with [`tools/score_forecasts.py`](../tools/score_forecasts.py) (see [the scoring guide](score-forecasts.md)):

```sh
python tools/score_forecasts.py prices.csv forecasts/brazil-2027-02/vitoria.csv
```

## Prospective February 2027 ledger (made `2026-12-29`)

All 15 dated CSVs are recorded in [`forecasts/brazil-2027-02/`](../forecasts/brazil-2027-02) with `warning = yes` whenever `prob_jump_10pct >= 0.25`.

- **Red warnings (`P >= 40%`):** Rice in Florianópolis (`49.4%`), Curitiba (`44.0%`), and Belém (`41.3%`); Sugar in Belém (`46.7%`).
- **Watches (`25% <= P < 40%`):** Rice in João Pessoa (`36.2%`), Fortaleza (`35.7%`), Recife (`30.9%`), Porto Alegre (`30.8%`), Natal (`29.8%`), Vitória (`29.2%`), and Salvador (`27.3%`); Soybean oil in Florianópolis (`28.7%`).
- **Calm:** Coffee has `P < 2%` across all 15 capitals.

| Capital | Forecast CSV | Highest jump probability (Feb 2027) | Watch / Warning (`P >= 25%`) |
| --- | --- | --- | --- |
| Aracaju | [`aracaju.csv`](../forecasts/brazil-2027-02/aracaju.csv) | Rice (`23.6%`) | None |
| Belém | [`belem.csv`](../forecasts/brazil-2027-02/belem.csv) | Sugar (`46.7%`) | Sugar (`46.7%`), Rice (`41.3%`) |
| Belo Horizonte | [`belo-horizonte.csv`](../forecasts/brazil-2027-02/belo-horizonte.csv) | Rice (`21.2%`) | None |
| Brasília | [`brasilia.csv`](../forecasts/brazil-2027-02/brasilia.csv) | Rice (`23.0%`) | None |
| Curitiba | [`curitiba.csv`](../forecasts/brazil-2027-02/curitiba.csv) | Rice (`44.0%`) | Rice (`44.0%`) |
| Florianópolis | [`florianopolis.csv`](../forecasts/brazil-2027-02/florianopolis.csv) | Rice (`49.4%`) | Rice (`49.4%`), Soybean oil (`28.7%`) |
| Fortaleza | [`fortaleza.csv`](../forecasts/brazil-2027-02/fortaleza.csv) | Rice (`35.7%`) | Rice (`35.7%`) |
| Goiânia | [`goiania.csv`](../forecasts/brazil-2027-02/goiania.csv) | Sugar (`24.1%`) | None |
| João Pessoa | [`joao-pessoa.csv`](../forecasts/brazil-2027-02/joao-pessoa.csv) | Rice (`36.2%`) | Rice (`36.2%`) |
| Natal | [`natal.csv`](../forecasts/brazil-2027-02/natal.csv) | Rice (`29.8%`) | Rice (`29.8%`) |
| Porto Alegre | [`porto-alegre.csv`](../forecasts/brazil-2027-02/porto-alegre.csv) | Rice (`30.8%`) | Rice (`30.8%`) |
| Recife | [`recife.csv`](../forecasts/brazil-2027-02/recife.csv) | Rice (`30.9%`) | Rice (`30.9%`) |
| Rio de Janeiro | [`rio-de-janeiro.csv`](../forecasts/brazil-2027-02/rio-de-janeiro.csv) | Rice (`19.1%`) | None |
| Salvador | [`salvador.csv`](../forecasts/brazil-2027-02/salvador.csv) | Rice (`27.3%`) | Rice (`27.3%`) |
| Vitória | [`vitoria.csv`](../forecasts/brazil-2027-02/vitoria.csv) | Rice (`29.2%`) | Rice (`29.2%`) |

## Limits and terms

- **Regional basket differences.** DIEESE omits items not surveyed in a region (`-` in the HTML table, such as potatoes in several North and Northeast capitals). `parse_dieese_html` turns `-` into `None`; the five staples modeled here (`Rice`, `Beef`, `Soybean oil`, `Sugar`, `Coffee`) are surveyed in all 16 pre-2005 capitals.
- **Single upstream farm proxy.** Upstream farm and wholesale prices come from Paraná (Deral), converted or paired with World Bank Pink Sheet commodities and Banco Central USD/BRL (`SGS 3698`). Local transport or tax shocks far from southern Brazil can cause regional misses.
- **Overlapping 90-day windows.** Monthly 3-month-ahead forecasts overlap in time, so separate jump episodes (`358` across 15 capitals) are fewer than individual monthly hits (`1,155`).
- **No redistributed third-party prices.** Raw DIEESE, Deral, World Bank, and Banco Central files stay in `prices/` (gitignored) and are not redistributed in this repository.

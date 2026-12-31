"""Write dated 90-day forecasts for every live market, and score the ones on record.

make    write forecasts/world-YYYY-MM/<country>.csv for the month three months from now
fit     only train the models, to spread the work
score   compare every forecast on record with the prices published since

A place where the test found no skill gets the plain guess: today's price and the usual rate.
Run world_prices.py and world_inputs.py first. See docs/world-warnings.md.
"""

import argparse
import csv
import json
import re
import sys
import warnings
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_warnings as w  # noqa: E402
from world_inputs import JUMPS  # noqa: E402
from world_prices import FOLDER  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FORECASTS = ROOT / "forecasts"
SCORES = ROOT / "docs" / "world-warnings-score.md"
WARN = 0.5  # a warning means the chance of a jump is at least 50%
COLUMNS = ["made", "month", "product", "price", "warning", "prob_jump_10pct", "prob_jump_25pct",
           "usual_10pct", "usual_25pct", "q05", "q25", "q50", "q75", "q95", "price_from", "chance_from",
           "model_price", "model_prob_10pct", "latest_month", "latest_price", "currency"]


def later(month, steps):
    index = int(month[:4]) * 12 + int(month[5:]) - 1 + steps
    return f"{index // 12:04}-{index % 12 + 1:02}"


def products(series):
    """A readable name for each series, unique inside its country."""
    text = (series["commodity"] + ", " + series["unit"] + ", " + series["market"]).str.replace(r"\s+", " ", regex=True)
    twice = (series["iso3"] + text).duplicated(keep=False)
    return text.where(~twice, text + " (" + series["market_id"].astype(str) + ", " + series["currency"] + ")")


def trusted(folder=w.RESULTS):
    """Foods in countries that passed the test: {target: set of (country, food)}."""
    foods = pd.read_csv(folder / "foods.csv")
    return {target: set(zip(*[foods.loc[foods[f"trust_{target}"], c] for c in ("iso3", "commodity_id")]))
            for target in (*JUMPS, "middle")}


def forecast(folder):
    """Return one row per live series, with the model and the plain guess side by side."""
    picked = json.loads((w.RESULTS / "choices.json").read_text())
    data = w.Data(folder)
    month = data.months[-1]
    new = np.flatnonzero((data.end == len(data.months) + 2) & data.countries["live"].to_numpy()[data.c])
    series = data.series.iloc[data.rows["i"][new]].reset_index(drop=True)
    out = series[["iso3", "commodity_id", "commodity", "unit", "market", "market_id", "currency"]].copy()
    out["product"] = products(data.series).iloc[data.rows["i"][new]].to_numpy()
    out["latest_month"] = [data.months[t] for t in data.t[new]]
    def model(name, target, method, **options):
        return w.cached(folder, f"new {month} {name}", lambda: w.rolling(data, target, method, "new", **options))[new]
    latest = np.exp(data.x[data.rows["i"][new], data.t[new]])
    out["latest_price"] = latest
    for key in JUMPS:
        recent = "_recent" if picked[key]["against"].endswith("recent") else ""
        out[f"usual_{key}"] = data.rows[f"usual_{key}{recent}"][new]
        out[f"model_{key}"] = model(key, key, picked[key]["method"])
    out["model_25"] = np.minimum(out["model_25"], out["model_10"])
    out["model_change"] = model("middle", "middle", picked["middle"]["method"])
    kind = picked["ranges"]["method"]
    if kind == "past changes":
        ranges = [w.simple_ranges(data, q, "new")[new] for q in w.QUANTILES]
    else:
        ranges = [model(f"range {q}", "middle", kind, quantile=q) for q in w.QUANTILES]
    ranges = np.sort(np.column_stack(ranges), axis=1)
    trust = trusted()
    pair = list(zip(out["iso3"], out["commodity_id"]))
    for key in trust:
        out[f"trust_{key}"] = [p in trust[key] for p in pair]
    middle = np.where(out["trust_middle"], out["model_change"], 0.0)
    ranges[:, 0], ranges[:, 1] = np.minimum(ranges[:, 0], middle), np.minimum(ranges[:, 1], middle)
    ranges[:, 2], ranges[:, 3] = np.maximum(ranges[:, 2], middle), np.maximum(ranges[:, 3], middle)
    out["price"] = latest * np.exp(middle)
    for k, name in enumerate(("q05", "q25", "q75", "q95")):
        out[name] = latest * np.exp(ranges[:, k])
    for key in JUMPS:
        out[f"chance_{key}"] = np.where(out[f"trust_{key}"], out[f"model_{key}"], out[f"usual_{key}"])
    out["chance_25"] = np.minimum(out["chance_25"], out["chance_10"])
    return out, month


def digits(value):
    """Four significant digits, without an exponent."""
    text = f"{value:.4g}"
    return f"{float(text):.0f}" if "e" in text else text


def probability(value):
    """Keep enough digits for a reader to reproduce the warning decision."""
    rounded = f"{value:.3f}"
    if (float(rounded) >= WARN) != (value >= WARN):
        return str(float(value))
    return rounded


def make(folder, today):
    place = FORECASTS / f"world-{later(today.isoformat()[:7], 3)}"
    if place.exists():
        print(f"{place} is already on record and is never overwritten. Nothing was written")
        return
    rows, month = forecast(folder)
    if today.isoformat()[:7] != month:
        raise SystemExit(f"rows were built for {month}, today is {today}. Run world_inputs.py build again")
    target = later(month, 3)
    place.mkdir(parents=True)
    for iso3, group in rows.sort_values("product").groupby("iso3"):
        with open(place / f"{iso3.lower()}.csv", "w", encoding="utf-8", newline="") as file:
            out = csv.writer(file, lineterminator="\n")
            out.writerow(COLUMNS)
            for r in group.itertuples():
                out.writerow([today, target, r.product, digits(r.price), "yes" if r.chance_10 >= WARN else "no",
                              *(probability(v) for v in (r.chance_10, r.chance_25, r.usual_10, r.usual_25)),
                              digits(r.q05), digits(r.q25), digits(r.price), digits(r.q75), digits(r.q95),
                              "model" if r.trust_middle else "no change", "model" if r.trust_10 else "usual rate",
                              digits(r.latest_price * np.exp(r.model_change)), probability(r.model_10),
                              r.latest_month, digits(r.latest_price), r.currency])
    rows.to_pickle(folder / "new.pkl")
    print(f"{len(rows)} forecasts for {rows['iso3'].nunique()} countries in {place}")


# --- Score the record ---------------------------------------------------------


def on_record(repo=ROOT):
    """First committed version of every forecast, with the changes made since."""
    import forecast_history
    found, changed = [], []
    for path, file in forecast_history.history(repo).items():
        if not re.match(r"forecasts/world-\d{4}-\d\d/[a-z]{3}\.csv$", path):
            continue
        for row in file.rows.values():
            found.append({**row.values, "iso3": Path(path).stem.upper(), "committed": row.committed})
            if row.status in ("changed", "removed"):
                changed.append(f"{path}: {row.key[0]} was {row.status}")
    return pd.DataFrame(found), changed


def closes(month):
    """First day on which a month can be closed: the start of the fourth month after it."""
    return f"{later(month, 4)}-01"


def new_unit(ratio):
    """The power of ten behind a change of currency unit, or 1.

    `ratio` holds, for the forecasts of one country and currency, the price now published for the
    latest known month divided by the price on record for it. A correction moves a few of them. A new
    unit moves all of them by the same power of ten.
    """
    ratio = ratio[np.isfinite(ratio) & (ratio > 0)]
    if not len(ratio):
        return 1.0
    step = np.log10(np.median(ratio))
    return 10.0 ** round(step) if abs(step - round(step)) < 0.1 else 1.0


def outcomes(record, series, months, x):
    """The published price of every forecast, in the currency unit of the forecast. NaN if there is none."""
    price = pd.DataFrame(np.exp(x), columns=months)
    price.index = pd.MultiIndex.from_arrays([series["iso3"], products(series)])
    price = price[~price.index.duplicated()]
    found = np.full(len(record), np.nan)
    then = np.full(len(record), np.nan)
    keys = pd.MultiIndex.from_arrays([record["iso3"], record["product"]])
    for column, out in (("month", found), ("latest_month", then)):
        for month in set(record[column]) & set(months):
            rows = (record[column] == month).to_numpy()
            out[rows] = price[month].reindex(keys[rows]).to_numpy()
    ratio = pd.Series(then / record["latest_price"].astype(float).to_numpy())
    unit = ratio.groupby([record["iso3"].to_numpy(), record["currency"].to_numpy()]).transform(lambda r: new_unit(r.to_numpy()))
    return found / unit.to_numpy()


def settle(group, month, actual, today, folder):
    """Fix the prices of a month on the first score after it closes. Return (prices, day it was closed)."""
    path = folder / f"outcomes-{month}.csv"
    if path.exists():
        kept = pd.read_csv(path, keep_default_na=False, na_values=[""], dtype={"closed": str})
        table = kept.set_index(["iso3", "product"])["price"]
        return table.reindex(pd.MultiIndex.from_arrays([group["iso3"], group["product"]])).to_numpy(float), kept["closed"][0]
    if today.isoformat() < closes(month) or not np.isfinite(actual).any():
        return actual, None
    kept = pd.DataFrame({"iso3": group["iso3"].to_numpy(), "product": group["product"].to_numpy(),
                         "price": [f"{v:.6g}" if np.isfinite(v) else "" for v in actual], "closed": today.isoformat()})
    kept.to_csv(path, index=False, lineterminator="\n")
    return actual, today.isoformat()


def gain(iso3, food, usual, model, draws=2000):
    """Share of the error of the usual rate that disappears, in percent, with a 90% interval over countries.

    Foods weigh the same inside a country and countries weigh the same.
    """
    cells = pd.DataFrame({"iso3": iso3, "food": food, "a": usual, "b": model}).groupby(["iso3", "food"]).mean()
    each = cells.groupby("iso3").mean().to_numpy()
    if len(each) < 5:
        return None
    pick = np.random.default_rng(w.SEED).integers(0, len(each), (draws, len(each)))
    a, b = each[pick, 0].sum(1), each[pick, 1].sum(1)
    return tuple(100 * (1 - v) for v in (each[:, 1].sum() / each[:, 0].sum(), *np.percentile(b / a, [95, 5])))


RULE = """## The rule, written before any price of March 2027 existed

- **What is scored.** The first committed version of each forecast, if it was committed before its month began. A later change is listed above and does not count.
- **When a month closes.** On the first run on or after the first day of the fourth month after it. For March 2027 that is 1 July 2027, because the slowest countries publish three months late. Until then the result is marked "so far".
- **Which price counts.** The one in the first `docs/world-warnings-results/outcomes-2027-03.csv` merged into the main branch after the month closes. Everyone scores with that file. It holds the prices that the World Food Programme had published on the day written in it. Later corrections, and later files, do not change the score. A forecast with no price in it is not scored.
- **What a jump is.** The price of the month is at least 10% above `latest_price` in the forecast file. If a country has changed its currency unit since, the new price is converted back first.
- **What counts as success.** The main number is the gain on the rows whose chance comes from the model: how much lower its error is than that of the usual rate. We average each error over the markets of a food, then over the foods of a country, then over countries. The gain is 1 minus the model's average error divided by that of the usual rate. In the test this figure was 11.7%. The interval comes from 2,000 redraws of the countries. With fewer than five countries there is no verdict. The warnings **held** if the whole 90% interval is above zero, **failed** if all of it is below zero, and otherwise the month **cannot tell**. The interval is too narrow, because prices in many countries can move together in one month, so one good or bad month settles little.
- **The other rows.** Where nothing passed the test, the forecast on record is the usual rate itself. It can neither win nor lose. For those rows the table shows the model's own answer, `model_prob_10pct`, which we did not trust. It does not count for success.
"""


def line(cells):
    return "| " + " | ".join(map(str, cells)) + " |"


def score_month(month, group, actual, closed):
    """Rows of the two tables of the score for one month."""
    good = np.isfinite(actual)
    state = "no price yet" if not good.any() else f"closed on {closed}" if closed else "so far"
    number = lambda name: group[name].astype(float).to_numpy()
    base, food = number("latest_price"), group["product"].str.split(", ").str[0].to_numpy()
    jump = actual >= 1.10 * base - 1e-9
    chances, prices = [], []
    for kind in ("model", "usual rate"):
        rows = (group["chance_from"] == kind).to_numpy()
        n, ok = int(rows.sum()), rows & good
        if not ok.any():
            chances.append(line([month, state, kind, n, 0, *[""] * 7]))
            continue
        said = (group["warning"] == "yes").to_numpy() & ok
        a, b = (number("usual_10pct") - jump)[ok] ** 2, (number("model_prob_10pct") - jump)[ok] ** 2
        found = gain(group["iso3"].to_numpy()[ok], food[ok], a, b)
        verdict = "" if kind != "model" or found is None else "held" if found[1] > 0 else "failed" if found[2] < 0 else "cannot tell"
        chances.append(line([month, state, kind, n, int(ok.sum()), int(jump[ok].sum()), int(said.sum()), int((said & jump).sum()),
                             f"{b.mean():.3f}", f"{a.mean():.3f}", "too few countries" if found is None else
                             f"{found[0]:.1f}% ({found[1]:.1f} to {found[2]:.1f})", verdict]))
    for kind in ("model", "no change"):
        rows = (group["price_from"] == kind).to_numpy()
        n, ok = int(rows.sum()), rows & good
        if not ok.any():
            prices.append(line([month, state, kind, n, 0, "", "", ""]))
            continue
        a = actual[ok]
        prices.append(line([month, state, kind, n, int(ok.sum()), f"{100 * np.mean(np.abs(number('model_price')[ok] / a - 1)):.1f}%",
                            f"{100 * np.mean(np.abs(base[ok] / a - 1)):.1f}%",
                            f"{100 * np.mean((a >= number('q05')[ok]) & (a <= number('q95')[ok])):.0f}%"]))
    return chances, prices


def score(folder, today, repo=ROOT, results=w.RESULTS, out=None):
    series, months, x, _, _ = pd.read_pickle(folder / "panel.pkl")
    record, changed = on_record(repo)
    lines = ["# Score of the 90-day warnings on record", "",
             f"Written by `tools/world_forecast.py score` on {today}. Do not edit by hand.", ""]
    lines += [f"**{len(changed)} forecasts were changed or removed after they were first committed.** "
              "The first version is the one scored.", ""]
    lines += [f"- {text}" for text in changed[:50]] + ([""] if changed else [])
    if record.empty:
        lines += ["No forecast is on record yet.", ""]
    else:
        early = np.array([c is None or c.isoformat()[:7] < m for c, m in zip(record["committed"], record["month"])])
        record = record[early].reset_index(drop=True)
        actual = outcomes(record, series, months, x)
        chances, prices = [], []
        for month, group in record.groupby("month"):
            fixed, closed = settle(group, month, actual[group.index], today, results)
            more = score_month(month, group, fixed, closed)
            chances += more[0]
            prices += more[1]
        lines += ["## Chance of a rise of 10% or more", "",
                  "| Target month | State | Chance on record from | Forecasts | Scored | Jumps | Warnings | Right | "
                  "Error of the model | Error of the usual rate | Gain (90% interval) | Verdict |",
                  "| --- | --- | --- | " + " | ".join(["---:"] * 8) + " | --- |", *chances, "",
                  "The error is the Brier score: 0 is perfect. The two error columns weigh every forecast the same. The gain weighs countries the same.", "",
                  "## Expected price", "",
                  "| Target month | State | Price on record from | Forecasts | Scored | Average miss of the model | "
                  "Miss of the latest price | Inside the 90% range |",
                  "| --- | --- | --- | " + " | ".join(["---:"] * 5) + " |", *prices, ""]
    lines += RULE.splitlines()
    (out or SCORES).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main(argv=None):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fit", "make", "score"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    args = parser.parse_args(argv)
    if args.command == "fit":
        forecast(args.folder)
    elif args.command == "make":
        make(args.folder, date.today())
    else:
        score(args.folder, date.today())


if __name__ == "__main__":
    main()

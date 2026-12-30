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
WARN = 0.5  # a warning means that the jump is more likely than not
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


def make(folder, today):
    rows, month = forecast(folder)
    if today.isoformat()[:7] != month:
        raise SystemExit(f"rows were built for {month}, today is {today}. Run world_inputs.py build again")
    target = later(month, 3)
    place = FORECASTS / f"world-{target}"
    if place.exists():
        raise SystemExit(f"{place} is already on record and is never overwritten")
    place.mkdir(parents=True)
    for iso3, group in rows.sort_values("product").groupby("iso3"):
        with open(place / f"{iso3.lower()}.csv", "w", encoding="utf-8", newline="") as file:
            out = csv.writer(file, lineterminator="\n")
            out.writerow(COLUMNS)
            for r in group.itertuples():
                out.writerow([today, target, r.product, digits(r.price), "yes" if r.chance_10 >= WARN else "no",
                              *(f"{v:.3f}" for v in (r.chance_10, r.chance_25, r.usual_10, r.usual_25)),
                              digits(r.q05), digits(r.q25), digits(r.price), digits(r.q75), digits(r.q95),
                              "model" if r.trust_middle else "no change", "model" if r.trust_10 else "usual rate",
                              digits(r.latest_price * np.exp(r.model_change)), f"{r.model_10:.3f}",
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


def score(folder, today, repo=ROOT):
    series, months, x, _, _ = pd.read_pickle(folder / "panel.pkl")
    record, changed = on_record(repo)
    lines = ["# Score of the 90-day warnings on record", "",
             f"Written by `tools/world_forecast.py score` on {today}. Do not edit by hand.", ""]
    lines += [f"**{len(changed)} forecasts were changed or removed after they were first committed.** "
              "The first version is the one scored.", ""]
    lines += [f"- {text}" for text in changed[:50]] + ([""] if changed else [])
    if record.empty:
        lines.append("No forecast is on record yet.")
    else:
        price = pd.DataFrame(np.exp(x), columns=months)
        price.index = pd.MultiIndex.from_arrays([series["iso3"], products(series)])
        price = price[~price.index.duplicated()]
        lines += ["| Target month | Forecasts | Price published | Jumps of 10% | Warnings | Right | Error of the chance | "
                  "Error of the usual rate | Average miss | Miss of today's price | Inside the 90% range |",
                  "| --- | " + " | ".join(["---:"] * 10) + " |"]
        for month, group in record.groupby("month"):
            late = [c is not None and c.isoformat()[:7] >= month for c in group["committed"]]
            group = group[~np.array(late)]
            if month not in price.columns:
                lines.append(f"| {month} | {len(group)} | 0 |" + " |" * 8)
                continue
            keys = pd.MultiIndex.from_arrays([group["iso3"], group["product"]])
            actual = price[month].reindex(keys).to_numpy()
            good = np.isfinite(actual)
            g, a = group[good], actual[good]
            if not len(g):
                lines.append(f"| {month} | {len(group)} | 0 |" + " |" * 8)
                continue
            number = lambda name: g[name].astype(float).to_numpy()
            base = number("latest_price")
            jump = a >= 1.10 * base - 1e-9
            said = (g["warning"] == "yes").to_numpy()
            cells = [len(group), len(g), int(jump.sum()), int(said.sum()), int((said & jump).sum()),
                     f"{np.mean((number('prob_jump_10pct') - jump) ** 2):.3f}", f"{np.mean((number('usual_10pct') - jump) ** 2):.3f}",
                     f"{100 * np.mean(np.abs(number('price') / a - 1)):.1f}%", f"{100 * np.mean(np.abs(base / a - 1)):.1f}%",
                     f"{100 * np.mean((a >= number('q05')) & (a <= number('q95'))):.0f}%"]
            lines.append(f"| {month} | " + " | ".join(map(str, cells)) + " |")
        lines += ["", "Every forecast weighs the same here. The error of a chance is the Brier score: 0 is perfect, "
                  "and lower than the usual rate is useful. One month proves little, because prices move together."]
    SCORES.write_text("\n".join(lines) + "\n")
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

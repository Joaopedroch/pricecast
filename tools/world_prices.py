"""Turn the World Food Programme price files into one monthly table per country.

fetch   save the yearly CSV files published on the Humanitarian Data Exchange (about 600 MB)
build   keep staple foods, choose one price type per country and save prices/world/panel.pkl

Needs numpy and pandas. See docs/world-staples.md.
"""

import argparse
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

API = "https://data.humdata.org/api/3/action/package_show?id=global-wfp-food-prices"
FOLDER = Path("prices/world")
START = "2005-01"
KEYS = ["iso3", "market_id", "commodity_id", "unit", "currency", "pricetype"]
CATEGORIES = ["cereals and tubers", "pulses and nuts", "oil and fats"]
MIN_MONTHS = 60  # a series needs this many monthly prices
MIN_SERIES = 5  # a country needs this many such series
REBASE = np.log(5)  # a country-wide one-month move above this is read as a new currency unit


def fetch(folder=FOLDER, first=2005):
    folder.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(API, timeout=120) as reply:
        resources = json.load(reply)["result"]["resources"]
    for item in resources:
        year = item["name"].split()[-1]
        if not year.isdigit() or int(year) < first:
            continue
        path = folder / f"{year}.csv"
        if path.exists():
            continue
        print("saving", path, file=sys.stderr)
        partial = path.with_suffix(".part")
        with urllib.request.urlopen(item.get("download_url") or item["url"], timeout=600) as reply:
            with open(partial, "wb") as file:
                shutil.copyfileobj(reply, file)
        partial.rename(path)
        time.sleep(1)


def read(folder=FOLDER, first=2005):
    """Return one row per price: actual or aggregate prices of staple foods, no forecasts."""
    parts = []
    for path in sorted(folder.glob("[0-9][0-9][0-9][0-9].csv")):
        if int(path.stem) < first:
            continue
        rows = pd.read_csv(path, low_memory=False, keep_default_na=False, na_values=[""])
        rows = rows.rename(columns={"countryiso3": "iso3"})
        rows = rows[rows["category"].isin(CATEGORIES) & (rows["priceflag"] != "forecast")]
        rows = rows[(rows["price"] > 0) & ~rows["commodity"].str.contains("food aid", case=False)]
        rows["month"] = rows["date"].str[:7]
        names = [*KEYS, "month", "market", "commodity", "category", "price", "usdprice"]
        parts.append(rows[names])
    return pd.concat(parts, ignore_index=True)


def choose(rows, kinds=("Retail", "Wholesale")):
    """Keep long series, the first of `kinds` a country has, and drop national averages of listed markets."""
    size = rows.groupby(KEYS)["month"].transform("nunique")
    rows = rows[size >= MIN_MONTHS]
    national = rows["market"].str.contains("national average", case=False)
    local = (~national).groupby([rows["iso3"], rows["pricetype"]]).transform("any")
    rows = rows[~(national & local)]
    count = rows.drop_duplicates(KEYS).groupby(["iso3", "pricetype"]).size()
    kept = []
    for iso3 in sorted(rows["iso3"].unique()):
        for kind in kinds:
            if count.get((iso3, kind), 0) >= MIN_SERIES:
                kept.append(rows[(rows["iso3"] == iso3) & (rows["pricetype"] == kind)])
                break
    return pd.concat(kept, ignore_index=True)


def median_rows(values):
    """Column medians that ignore gaps, without warnings for empty columns."""
    out = np.full(values.shape[1], np.nan)
    some = np.isfinite(values).any(axis=0)
    if some.any():
        out[some] = np.nanmedian(values[:, some], axis=0)
    return out


def steps(x, longest=12):
    """Change since the previous known price of each series, at most `longest` months back."""
    out = np.full_like(x, np.nan)
    last, age = np.full(len(x), np.nan), np.zeros(len(x), int)
    for t in range(x.shape[1]):
        age += 1
        out[:, t] = np.where(age <= longest, x[:, t] - last, np.nan)
        known = np.isfinite(x[:, t])
        last[known], age[known] = x[known, t], 0
    return out


def rebase(x):
    """Undo changes of currency unit in a table of log prices of one country and currency.

    Returns the table in the newest unit and the list of (column, log change) that were undone.
    """
    x, moves = x.copy(), []
    change = steps(x)
    step, count = median_rows(change), np.isfinite(change).sum(axis=0)
    for t in np.flatnonzero((np.abs(step) > REBASE) & (count >= 3)):
        x[:, :t] += step[t]
        moves.append((int(t), float(step[t])))
    return x, moves


def table(rows):
    """Return (series, months, log prices in local currency, log exchange rate, unit changes)."""
    months = [str(m) for m in pd.period_range(START, rows["month"].max(), freq="M")]
    rows = rows[rows["month"] >= START]
    series = rows.drop_duplicates(KEYS)[[*KEYS, "market", "commodity", "category"]]
    series = series.sort_values(KEYS).reset_index(drop=True)
    place = pd.MultiIndex.from_frame(series[KEYS])
    i = place.get_indexer(pd.MultiIndex.from_frame(rows[KEYS]))
    j = pd.Index(months).get_indexer(rows["month"])
    x = np.full((len(series), len(months)), np.nan)
    x[i, j] = np.log(rows["price"].to_numpy(float))
    rate = np.full_like(x, np.nan)
    good = (rows["usdprice"] > 0).to_numpy()
    rate[i[good], j[good]] = np.log((rows["price"] / rows["usdprice"]).to_numpy(float)[good])
    changes = []
    for (iso3, currency), group in series.groupby(["iso3", "currency"]):
        at = group.index.to_numpy()
        x[at], moves = rebase(x[at])
        for t, move in moves:
            rate[at, :t] += move
            changes.append((iso3, currency, months[t], round(float(np.exp(move)), 4)))
    return series, months, x, rate, changes


def build(folder=FOLDER):
    data = table(choose(read(folder)))
    pd.to_pickle(data, folder / "panel.pkl")
    return data


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch", "build"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--first", type=int, default=2005, help="first year to save")
    args = parser.parse_args(argv)
    if args.command == "fetch":
        fetch(args.folder, args.first)
        return
    series, months, x, _, changes = build(args.folder)
    print(f"{series['iso3'].nunique()} countries, {len(series)} series, {months[0]} to {months[-1]}")
    print(f"{int(np.isfinite(x).sum())} prices. Changes of currency unit undone:")
    for change in changes:
        print(*change)


if __name__ == "__main__":
    main()

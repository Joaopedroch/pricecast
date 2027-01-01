"""Compare our estimate of today's price with the World Bank's, using only versions dated before each forecast.

fetch     save one dated version of the World Bank file for each month since June 2023 (about 3.3 GB)
match     find the same market and food in both, and read the World Bank's move since our latest price
report    write docs/current-price-results/world-bank.json

The World Bank file rewrites past months in every version, so today's file is never used for the past.
Source: Andrée, B. P. J. (2021), Monthly food price estimates by product and market, World Bank
Microdata Library, https://doi.org/10.48529/2ZH0-JF55. Run world_current.py first.
"""

import argparse
import json
import re
import shutil
import sys
import time
import urllib.request
import warnings
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_current as wc  # noqa: E402
import world_current_test as wct  # noqa: E402
import world_warnings as w  # noqa: E402
from world_prices import FOLDER  # noqa: E402

LIST = "https://microdata.worldbank.org/index.php/api/catalog/resources/WLD_2021_RTFP_v02_M"
FIRST = "2023-06"
EARLY = 4  # days between the date of a version and the end of the forecast month
SHARED = 12  # months in common before two series count as the same
CLOSE = 0.01  # typical distance, in logs, between two series that are the same up to a constant
NEAR = 0.02  # degrees between the two positions of a market
ITEMS = re.compile(r"bean|bread|bulgur|cassava|gari|chickpea|couscous|cowpea|groundnut|lentil|maize|millet|oil|pasta|pea|"
                   r"plantain|potato|pulse|rice|sesame|sorghum|wheat|yam|teff|fonio|barley|oat|nut|tortilla|noodle|flour|gram|dal")


def version_for(month, dates):
    """The last version dated at least EARLY days before the end of the month."""
    limit = (pd.Period(month, "M").end_time - pd.Timedelta(days=EARLY)).strftime("%Y-%m-%d")
    before = [d for d in sorted(dates) if d <= limit]
    return before[-1] if before else None


def fetch(folder, last):
    place = folder / "worldbank"
    place.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(LIST, timeout=120) as reply:
        text = reply.read().decode()
    links = {}
    for url in re.findall(r'https?:[^"]*?WLD_RTFP_mkt_\d{4}-\d\d-\d\d\.zip', text.replace("\\/", "/")):
        links[re.search(r"\d{4}-\d\d-\d\d", url)[0]] = url
    if not links:
        raise SystemExit("The list of versions has changed its form")
    wanted = {version_for(str(m), links) for m in pd.period_range(FIRST, last, freq="M")} - {None}
    for day in sorted(wanted):
        path = place / f"{day}.zip"
        if not path.exists():
            print("saving", path, file=sys.stderr)
            with urllib.request.urlopen(links[day], timeout=600) as reply, open(path.with_suffix(".part"), "wb") as file:
                shutil.copyfileobj(reply, file)
            path.with_suffix(".part").rename(path)
            time.sleep(1)


def places(folder):
    """Position of every market in the price files."""
    rows = pd.concat([pd.read_csv(p, usecols=["countryiso3", "market_id", "latitude", "longitude"], keep_default_na=False, na_values=[""])
                      .drop_duplicates("market_id") for p in sorted(folder.glob("[0-9][0-9][0-9][0-9].csv"))])
    return rows.dropna().drop_duplicates("market_id", keep="last").set_index("market_id")[["latitude", "longitude"]]


def read_version(path, months):
    """Positions, countries, items, and tables of (market, item, month) with surveyed prices and estimates, in logs."""
    with zipfile.ZipFile(path) as box:
        name = next(n for n in box.namelist() if n.endswith(".csv"))
        with box.open(name) as file:
            head = pd.read_csv(file, nrows=0).columns
        items = [c[2:] for c in head if c.startswith("c_") and c[2:] in head and ITEMS.search(c) and not c.endswith("_fao")]
        keys = ["ISO3", "geo_id", "lat", "lon", "year", "month"]
        with box.open(name) as file:
            rows = pd.read_csv(file, usecols=[*keys, *items, *(f"c_{i}" for i in items)],
                               dtype={c: np.float32 for i in items for c in (i, f"c_{i}")}, keep_default_na=False, na_values=["", "NA"])
    rows = rows[rows["lat"].notna()]
    column = pd.Index(months).get_indexer(rows["year"].astype(str) + "-" + rows["month"].map("{:02d}".format))
    rows, column = rows[column >= 0], column[column >= 0]
    place, first = np.unique(rows["geo_id"].to_numpy(str), return_index=True)
    at = np.searchsorted(place, rows["geo_id"].to_numpy(str))
    out = []
    for prefix in ("", "c_"):
        table = np.full((len(place), len(items), len(months)), np.nan, np.float32)
        values = rows[[prefix + i for i in items]].to_numpy(np.float32)
        with np.errstate(all="ignore"):
            table[at, :, column] = np.where(values > 0, np.log(values), np.nan)
        out.append(table)
    info = rows.iloc[first]
    return info["ISO3"].to_numpy(str), info[["lat", "lon"]].to_numpy(float), items, *out


def same_food(commodity, item):
    """Do the names share a word? Two foods can follow each other by chance, such as millet and potatoes."""
    return any(word.rstrip("s") in commodity.lower() for word in item.split("_") if len(word) >= 3)


def same_item(ours, theirs):
    """The item whose surveyed prices follow ours up to a constant, or -1. Both hold only published months."""
    gap = theirs - ours
    count = np.isfinite(gap).sum(1)
    with np.errstate(all="ignore"):
        distance = np.nanmedian(np.abs(gap - np.nanmedian(gap, axis=1, keepdims=True)), axis=1)
    distance = np.where((count >= SHARED) & np.isfinite(distance), distance, np.inf)
    best = int(np.argmin(distance)) if len(distance) else -1
    return best if best >= 0 and distance[best] < CLOSE else -1


def match_month(job):
    path, months, x, spots, countries, foods, ask = job
    now, rows = ask
    iso3, where, items, survey, estimate = read_version(path, months)
    out = []
    for row, i, t in rows:
        near = np.flatnonzero((iso3 == countries[i]) & (np.abs(where - spots[i]).max(1) < NEAR))
        if not len(near):
            continue
        ours = x[i, : t + 1].astype(float)
        if np.nanstd(np.diff(ours[np.isfinite(ours)])) < 1e-9:
            continue  # a price that never moved matches anything
        for k in near[np.argsort(np.abs(where[near] - spots[i]).max(1))]:
            named = np.array([same_food(foods[i], item) for item in items])
            item = same_item(ours, np.where(named[:, None], survey[k][:, : t + 1], np.nan))
            if item >= 0:
                line = estimate[k, item]
                shift = np.nanmedian(survey[k, item, : t + 1] - ours)
                out.append((row, float(line[now] - line[t]), bool(np.isfinite(survey[k, item, now])),
                            bool(np.isfinite(survey[k, item, t + 1: now + 1]).any()), float(abs(survey[k, item, t] - shift - ours[t]))))
                break
    return out


def match(folder, workers=3):
    data = wc.Current(folder)
    spots = places(folder).reindex(data.series["market_id"]).to_numpy(float)
    dates = [p.stem for p in (folder / "worldbank").glob("*.zip")]
    jobs = []
    for now in range(data.position(FIRST), len(data.months)):
        day = version_for(data.months[now], dates)
        rows = np.flatnonzero((data.now == now) & (data.wait > 0) & (np.isfinite(data.gap) | data.new()))
        if day and len(rows):
            asks = list(zip(rows.tolist(), data.rows["i"][rows].tolist(), data.t[rows].tolist()))
            jobs.append((folder / "worldbank" / f"{day}.zip", data.months, data.x, spots, data.series["iso3"].to_numpy(str),
                         data.series["commodity"].to_numpy(str), (now, asks)))
    move, surveyed, newer, apart = (np.full(len(data.t), np.nan) for _ in range(4))
    with ProcessPoolExecutor(workers) as pool:
        for job, found in zip(jobs, pool.map(match_month, jobs)):
            print(data.months[job[-1][0]], job[0].stem, f"{len(found)} of {len(job[-1][1])} prices matched", flush=True)
            for row, value, seen, later, off in found:
                move[row], surveyed[row], newer[row], apart[row] = value, seen, later, off
    pd.to_pickle({"move": move, "surveyed": surveyed, "newer": newer, "apart": apart}, folder / "worldbank.pkl")


def report(folder):
    picked = json.loads((wc.RESULTS / "choices.json").read_text())
    data = wc.Current(folder)
    theirs = pd.read_pickle(folder / "worldbank.pkl")
    move, newer, base = theirs["move"], theirs["newer"] == 1, np.isfinite(theirs["apart"])
    same = theirs["apart"] < CLOSE
    ours = data.load(f"{picked['estimate']} middle")
    keep = np.isfinite(move) & np.isfinite(data.gap) & np.isfinite(ours)
    usual, w.LEAST_MONTHS = w.LEAST_MONTHS, 12  # the versions cover fewer months
    try:
        out = {"months": [data.months[int(f(data.now[keep]))] for f in (np.min, np.max)], "prices": int(keep.sum()),
               "prices with a newer survey in their file": float(newer[keep].mean()),
               "prices whose latest month was surveyed in their file": float(base[keep].mean()),
               "of these, survey within 1% of ours": float(same[keep & base].mean())}
        # The last two were added after the first look: their file often lacked, or had another value for,
        # the price that our replay takes as known.
        for label, rows in (("all", keep), ("same information: their file has our latest price and nothing newer", keep & same & ~newer),
                            ("their file has our latest price, and may have a newer one", keep & same)):
            if rows.sum() < 1000:
                continue
            a, b = wc.error_tables(data, ours, rows)
            _, c = wc.error_tables(data, np.clip(move, -w.CAP, w.CAP), rows)
            out[label] = {"countries": int(w.scored(a).sum()), "ours over the unchanged price": w.world(a, b),
                          "theirs over the unchanged price": w.world(a, c), "ours over theirs": w.world(c, b)}
        # Their move in the place of ours, in the model that learned from real prices.
        chosen = data.span("final", data.end) & np.isfinite(data.later) & np.isfinite(move)
        view = data.view(picked["usual rate"])
        there = w.cached(folder, "now check world bank", lambda: wc.refit(
            wc.in_place(data, data.gap), data.risen, data.end, chosen, wc.AT_NOW, "trees",
            given=wc.in_place(data, np.clip(move, -w.CAP, w.CAP))))  # prices without a match stay unknown
        rows = chosen & np.isfinite(there)
        here = data.load("estimate in place")
        rate = data.rows[picked["usual rate"]].astype(float)
        out["warnings"] = {"forecasts": int(rows.sum()),
                           "theirs in place over the usual rate": w.world(*wct.against(view, rate, there, rows)),
                           "ours in place over the usual rate": w.world(*wct.against(view, rate, here, rows)),
                           "theirs in place over ours in place": w.world(*wct.against(view, here, there, rows)),
                           "theirs in place over the retrained model": w.world(*wct.against(view, data.load(picked["retrained"]), there, rows))}
    finally:
        w.LEAST_MONTHS = usual
    (wc.RESULTS / "world-bank.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    return out


def main(argv=None):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch", "match", "report"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--last", default=pd.Timestamp.today().strftime("%Y-%m"), help="last forecast month")
    args = parser.parse_args(argv)
    if args.command == "fetch":
        fetch(args.folder, args.last)
    elif args.command == "match":
        match(args.folder)
    else:
        print(json.dumps(report(args.folder), indent=1, default=float))


if __name__ == "__main__":
    main()

"""Build the table that the worldwide 90-day warnings learn from. See docs/world-warnings.md.

fetch   save world commodity prices, rain, vegetation health and consumer prices (about 250 MB)
build   join them with the staple prices of world_prices.py and save prices/world/rows.pkl

Needs numpy, pandas and openpyxl. Run `world_prices.py fetch` and `world_prices.py build` first.
"""

import argparse
import io
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from world_prices import FOLDER, median_rows, steps  # noqa: E402

PINK = "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx"
CPI = "https://bulks-faostat.fao.org/production/ConsumerPriceIndices_E_All_Data_(Normalized).zip"
ASIS = "https://www.fao.org/giews/earthobservation/asis/data/country/{}/"
RAIN = ASIS + "GRAPH_RAIN_AGRI/rain_adm1_data.csv"
GREEN = ASIS + "MAP_NDVI_ANOMALY/DATA/vhi_adm1_dekad_data.csv"

AHEAD = 3  # months from the forecast to the target
LATEST_WAIT = 3  # a country whose prices are older than this many months gets no new forecast
SHARE = 0.30  # share of active series that makes a month usable
PRIOR = 12  # months of evidence given to the wider rate when a record is short
JUMPS = {"10": np.log(1.10) - 1e-9, "25": np.log(1.25) - 1e-9}
WORLD = [  # The first match decides which world price goes with a food.
    (r"oil|fat|ghee|margarine|butter", ["Palm oil", "Soybean oil"]),
    (r"rice", ["Rice, Thai 5%"]),
    (r"wheat|bread|pasta|noodle|semolina|couscous|bulgur|flour, w|macaroni|spaghetti|vermicelli", ["Wheat, US HRW"]),
    (r"maize|sorghum|millet|cassava|gari|corn|tortilla|teff|fonio|yam|plantain", ["Maize"]),
    (r"soy|bean|pea|lentil|nut|sesame|pulse|gram|dal", ["Soybeans"]),
    (r"", ["Maize", "Wheat, US HRW", "Rice, Thai 5%"]),
]
PRICE_FEATURES = [
    "usual_10", "usual_25", "usual_10_recent", "usual_25_recent", "same_10", "same_25", "own_1", "own_3", "own_6", "own_12",
    "food_1", "food_3", "food_12", "all_3", "all_12", "gap", "level", "alps", "last_year",
    "season", "trend", "years", "still", "size", "own_size", "ahead", "markets",
    "cereal", "oils", "rate_3", "rate_12",
]
DRIVERS = [
    "world_3", "world_12", "world_behind", "crude_3", "crude_12",
    "rain_3", "rain_6", "rain_12", "green_1", "green_3", "green_12",
]


# --- Sources ----------------------------------------------------------------


def save(url, path):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=300) as reply, open(partial, "wb") as file:
        shutil.copyfileobj(reply, file)
    partial.rename(path)
    time.sleep(0.3)


def fetch(folder, countries):
    save(PINK, folder / "pink-sheet.xlsx")
    save(CPI, folder / "faostat-cpi.zip")
    for iso3 in countries:
        for kind, url in (("rain", RAIN), ("green", GREEN)):
            try:
                save(url.format(iso3), folder / kind / f"{iso3}.csv")
            except urllib.error.HTTPError as error:
                print(f"no {kind} for {iso3}: {error}", file=sys.stderr)


def read_pink(path, months):
    """Log world prices, one row per commodity."""
    table = pd.read_excel(path, sheet_name="Monthly Prices", header=None, skiprows=4)
    names = [str(n).strip(" *") for n in table.iloc[0]]
    table = table[table[0].astype(str).str.fullmatch(r"\d{4}M\d\d")]
    when = table[0].str.replace("M", "-")
    found = {}
    for column, name in enumerate(names[1:], 1):
        if name != "nan":
            value = pd.to_numeric(table[column], errors="coerce")
            value = pd.Series(value.where(value > 0).to_numpy(float), index=when)
            found[name] = np.log(value.reindex(months).to_numpy())
    return found


def read_dekads(path, months):
    """Country mean of a file with one row per province and ten days: (value, long-term value)."""
    empty = np.full(len(months), np.nan)
    if not path.exists():
        return empty, empty
    rows = pd.read_csv(path, encoding="latin-1")
    if "Land_Type" in rows:
        rows = rows[rows["Land_Type"] == "Crop Area"]
    month = rows["Date"].str[:7]
    out = []
    for name in ("Data", "Data_long_term_Average"):
        if name in rows:
            per = pd.to_numeric(rows[name], errors="coerce").groupby(month)
            full = rows.groupby(month)["Dekad"].nunique() == 3  # leave out the month still running
            out.append(per.mean().where(full).reindex(months).to_numpy(float))
        else:
            out.append(empty)
    return tuple(out)


def read_cpi(path, months):
    """Log consumer price index by ISO3 code. FAOSTAT's own estimates (flag I) are left out."""
    with zipfile.ZipFile(path) as box:
        name = next(n for n in box.namelist() if "Normalized" in n)
        rows = pd.read_csv(io.BytesIO(box.read(name)), encoding="latin-1", low_memory=False)
    rows = rows[(rows["Item Code"] == 23012) & rows["Value"].gt(0) & (rows["Flag"] != "I")]
    number = pd.to_datetime(rows["Months"], format="%B").dt.month
    rows = rows.assign(month=rows["Year"].astype(str) + "-" + number.map("{:02d}".format),
                       code=rows["Area Code (M49)"].str.strip("'").astype(int))
    rows = rows.drop_duplicates(["code", "month"], keep="last")
    return {code: np.log(g.set_index("month")["Value"].reindex(months).to_numpy(float))
            for code, g in rows.groupby("code")}


M49 = {  # ISO 3166 numbers of the countries in the price file
    "AFG": 4, "AGO": 24, "ARM": 51, "BDI": 108, "BEN": 204, "BFA": 854, "BGD": 50, "BOL": 68,
    "BTN": 64, "CAF": 140, "CHN": 156, "CIV": 384, "CMR": 120, "COD": 180, "COG": 178, "COL": 170,
    "CPV": 132, "DJI": 262, "DOM": 214, "ECU": 218, "EGY": 818, "ETH": 231, "GHA": 288, "GIN": 324,
    "GMB": 270, "GNB": 624, "GTM": 320, "HND": 340, "HTI": 332, "IDN": 360, "IND": 356, "IRQ": 368,
    "JOR": 400, "JPN": 392, "KAZ": 398, "KEN": 404, "KGZ": 417, "KHM": 116, "LAO": 418, "LBN": 422,
    "LBR": 430, "LBY": 434, "LKA": 144, "LSO": 426, "MDA": 498, "MDG": 450, "MEX": 484, "MLI": 466,
    "MMR": 104, "MNG": 496, "MOZ": 508, "MRT": 478, "MWI": 454, "NAM": 516, "NER": 562, "NGA": 566,
    "NIC": 558, "NPL": 524, "PAK": 586, "PAN": 591, "PER": 604, "PHL": 608, "PRY": 600, "PSE": 275,
    "RUS": 643, "RWA": 646, "SDN": 729, "SEN": 686, "SLE": 694, "SLV": 222, "SOM": 706, "SSD": 728,
    "SWZ": 748, "SYR": 760, "TCD": 148, "TGO": 768, "TJK": 762, "TLS": 626, "TUR": 792, "TZA": 834,
    "UGA": 800, "UKR": 804, "YEM": 887, "ZMB": 894, "ZWE": 716,
}


# --- Arithmetic on tables of (series, months) --------------------------------


def lag(x, k):
    """The table k months earlier. Unknown months are gaps. A negative k looks ahead."""
    out = np.full_like(x, np.nan)
    size = x.shape[-1]
    if 0 <= k < size:
        out[..., k:] = x[..., : size - k]
    elif -size < k < 0:
        out[..., :k] = x[..., -k:]
    return out


def past(x, window=None):
    """Sum and count of known values over the latest `window` months, or over all of them."""
    ok = np.isfinite(x)
    total, count = np.cumsum(np.where(ok, x, 0.0), -1), np.cumsum(ok, -1)
    if window:
        total, count = (a - np.nan_to_num(lag(a.astype(float), window)) for a in (total, count))
    return total, count


def past_mean(x, window, least):
    total, count = past(x, window)
    return np.where(count >= least, total / np.maximum(count, 1), np.nan)


def same_months(x, ahead, spread=1):
    """Sum and count over earlier years of x[t], for outcomes that started in the same season.

    x[t] belongs to the change that started at t and ended at t + ahead. Only changes that had
    ended by month t are used. `spread` also takes the months just before and after.
    """
    total, count = np.zeros_like(x), np.zeros_like(x)
    for year in range(1, x.shape[-1] // 12 + 2):
        for near in range(-spread, spread + 1):
            back = 12 * year - near
            if back >= ahead:
                value = lag(x, back)
                total += np.nan_to_num(value)
                count += np.isfinite(value)
    return total, count


def trend_gap(x, first=36):
    """Distance from a straight trend with month effects, in standard deviations.

    The trend uses only prices up to the month itself. This is the idea of the World Food
    Programme's ALPS alert, computed on log prices.
    """
    n, size = x.shape
    out = np.full_like(x, np.nan)
    a, b = np.zeros((n, 13, 13)), np.zeros((n, 13))
    square, count = np.zeros(n), np.zeros(n)
    for t in range(size):
        row = np.zeros(13)
        row[t % 12], row[12] = 1.0, t / size
        ok = np.isfinite(x[:, t])
        value = np.where(ok, x[:, t], 0.0)
        a[ok] += np.outer(row, row)
        b += value[:, None] * row
        square += value**2
        count += ok
        use = np.flatnonzero(ok & (count >= first))
        if len(use):
            beta = np.linalg.solve(a[use] + 1e-6 * np.eye(13), b[use][:, :, None])[:, :, 0]
            rest = np.maximum(square[use] - (beta * b[use]).sum(1), 0) / np.maximum(count[use] - 13, 1)
            out[use, t] = (x[use, t] - beta @ row) / np.sqrt(rest + 1e-6)
    return np.clip(out, -6, 6)


def shrink(total, count, wider):
    return (total + PRIOR * wider) / (count + PRIOR)


# --- One country --------------------------------------------------------------


def delay(x, months):
    """Months between the latest usable prices and today, and whether the country is live."""
    ok = np.isfinite(x)
    active = ok[:, -13:].any(axis=1)
    if active.any():
        share = ok[active].mean(axis=0)
        good = np.flatnonzero(share >= SHARE)
        if len(good) and len(months) - 1 - good[-1] <= LATEST_WAIT:
            return len(months) - 1 - int(good[-1]), True
    return 1, False


def rates(change, foods, ahead, window=None):
    """Monthly share of markets with a jump, by food: {limit: table}, known only after `ahead`."""
    out = {}
    for name, limit in JUMPS.items():
        jump = np.where(np.isfinite(change), change >= limit, np.nan)
        out[name] = np.array([mean_rows(jump[foods == f]) for f in np.unique(foods)])
    return out


def mean_rows(x):
    count = np.isfinite(x).sum(axis=0)
    return np.where(count > 0, np.nansum(x, axis=0) / np.maximum(count, 1), np.nan)


def country(x, rate, info, months, world, rain, green, cpi, wait):
    """All features and outcomes of one country, as tables of (series, months)."""
    foods, h = info["commodity_id"].to_numpy(), AHEAD + wait
    kinds, place = np.unique(foods, return_inverse=True)
    ones = np.ones_like(x)
    change = lag(x, -h) - x  # from each month to h months later
    f = {"y": change, "real": change - (lag(cpi, -h) - cpi)}
    f["later"] = lag(x, -h) - lag(x, -wait)  # from the shelf price at the forecast to the target
    f["later_real"] = f["later"] - (lag(cpi, -h) - lag(cpi, -wait))
    step = steps(x)
    index = np.cumsum(np.nan_to_num(median_rows(np.array([median_rows(step[foods == k]) for k in kinds]))))
    for k in (1, 3, 6, 12):
        f[f"own_{k}"] = x - lag(x, k)
    for k in (1, 3, 12):
        f[f"food_{k}"] = np.array([median_rows(f[f"own_{k}"][foods == q]) for q in kinds])[place]
    for k in (3, 12):
        f[f"all_{k}"] = ones * (index - lag(index, k))
        f[f"rate_{k}"] = ones * median_rows(rate - lag(rate, k))
    middle = np.array([median_rows(x[foods == q]) for q in kinds])[place]
    f["gap"] = (x - middle) - past_mean(x - middle, 12, 6)
    f["markets"] = np.array([np.isfinite(x[foods == q]).sum(axis=0) for q in kinds], float)[place]
    f["level"] = x - past_mean(x, 12, 6)
    f["alps"] = trend_gap(x)
    f["last_year"] = lag(change, 12)
    f["still"] = past_mean(np.where(np.isfinite(step), np.abs(step) < 1e-9, np.nan), 12, 6)
    by_food = np.array([median_rows(change[foods == q]) for q in kinds])
    known = lag(by_food, h)  # the change that ended this month
    total, count = past(known)
    f["trend"] = (total / np.maximum(count, 1))[place]
    total, count = same_months(by_food, h, spread=0)
    f["years"] = count[place]
    f["season"] = np.where(count >= 3, total / np.maximum(count, 1), np.nan)[place] - f["trend"]
    total, count = past(np.abs(known))
    f["size"] = np.where(count >= 6, total / np.maximum(count, 1), np.nan)[place]
    total, count = past(np.abs(lag(change, h)))
    f["own_size"] = np.where(count >= 6, total / np.maximum(count, 1), np.nan)
    f["cereal"] = ones * (info["category"] == "cereals and tubers").to_numpy()[:, None]
    f["oils"] = ones * (info["category"] == "oil and fats").to_numpy()[:, None]
    f["ahead"] = ones * h

    # Outside drivers, up to the month before the forecast.
    late = wait - 1
    def known_at(series, k):
        return ones * lag(series - lag(series, k), -late)
    names = info["commodity"].str.lower()
    own = np.array([np.mean([world[w] for w in next(w for p, w in WORLD if re.search(p, n))], axis=0) for n in names])
    for k in (3, 12):
        f[f"world_{k}"] = known_at(own, k)
        f[f"crude_{k}"] = known_at(world["Crude oil, average"], k)
    f["world_behind"] = f["world_12"] + np.nan_to_num(f["rate_12"]) - f["food_12"]
    for k in (3, 6, 12):
        wet = [past(v, k)[0] / np.maximum(past(v, k)[1], 1) for v in rain]
        f[f"rain_{k}"] = ones * lag(np.log((wet[0] + 1) / (wet[1] + 1)), -late)
    usual = same_months(green[None], 1, spread=0)
    odd = green - np.where(usual[1][0] >= 3, usual[0][0] / np.maximum(usual[1][0], 1), np.nan)
    for k in (1, 3, 12):
        f[f"green_{k}"] = ones * lag(past_mean(odd, k, 1), -late)

    # Usual rates, for prices as they are and after general inflation.
    parts = {}
    for label, value in (("", change), ("real_", f["real"])):
        for name, by in rates(value, foods, h).items():
            ended = lag(by, h)
            parts[label + name] = (ended, by, place)
    return f, parts, h


def unconfirmed(x, series, months, changes):
    """Drop the months after a change of currency unit that is under three months old.

    Such a change may be a typing error: in November 2026 Mauritania's prices came in the
    old currency, ten times too high. It counts once later months confirm it.
    """
    x = x.copy()
    for iso3, currency, month, factor in changes:
        t = months.index(month)
        if t >= len(months) - 3:
            at = np.flatnonzero((series["iso3"] == iso3) & (series["currency"] == currency))
            x[at, :t] -= np.log(factor)
            x[at, t:] = np.nan
            print(f"left out: {iso3} from {month}, prices {factor} times higher", file=sys.stderr)
    return x


def build(folder=FOLDER, today=None):
    series, months, x, rate, changes = pd.read_pickle(folder / "panel.pkl")
    x = unconfirmed(x, series, months, changes)
    today = today or date.today().isoformat()[:7]
    late = [str(m) for m in pd.period_range(months[-1], today, freq="M")][1:]
    months = months + late  # months that have begun but have no price yet
    x, rate = (np.pad(a, ((0, 0), (0, len(late))), constant_values=np.nan) for a in (x, rate))
    world = read_pink(folder / "pink-sheet.xlsx", months)
    prices = read_cpi(folder / "faostat-cpi.zip", months)
    names = sorted(series["iso3"].unique())
    tables, facts = [], []
    for iso3 in names:
        at = np.flatnonzero(series["iso3"] == iso3)
        wait, live = delay(x[at], months)
        rain = read_dekads(folder / "rain" / f"{iso3}.csv", months)
        green = read_dekads(folder / "green" / f"{iso3}.csv", months)[0]
        cpi = prices.get(M49[iso3], np.full(len(months), np.nan))
        f, parts, h = country(x[at], rate[at], series.iloc[at], months, world, rain, green, cpi, wait)
        tables.append((at, f, parts))
        facts.append({"iso3": iso3, "wait": wait, "ahead": h, "live": live,
                      "base": months[len(months) - 1 - wait] if live else ""})
        print(facts[-1], file=sys.stderr)

    # A rate for the world, then for the country, then for the food, each pulled toward the wider one.
    out = []
    first = months.index("2007-01")
    for window in (None, 36):
        for key in ("10", "25", "real_10", "real_25"):
            each = np.array([mean_rows(parts[key][0]) for _, _, parts in tables])
            total, count = past(mean_rows(each), window)
            everywhere = np.where(count >= 1, total / np.maximum(count, 1), 0.2)
            for number, (_, f, parts) in enumerate(tables):
                ended, by, place = parts[key]
                here = shrink(*past(each[number], window), everywhere)
                usual = shrink(*past(ended, window), here)
                name = key if window is None else f"{key}_recent"
                f[f"usual_{name}"] = usual[place]
                if window is None:
                    total, count = same_months(by, facts[number]["ahead"])
                    f[f"same_{key}"] = shrink(total / 3, count / 3, usual)[place]
    for number, (at, f, _) in enumerate(tables):
        ok = np.isfinite(x[at]) & np.isfinite(f["level"])
        ok[:, :first] = False
        i, t = np.nonzero(ok)
        part = {name: value[i, t].astype(np.float32) for name, value in f.items()}
        part.update(i=at[i].astype(np.int32), t=t.astype(np.int16), c=np.full(len(i), number, np.int16))
        out.append(part)
    rows = {name: np.concatenate([p[name] for p in out]) for name in out[0]}
    rows["food"] = series["commodity_id"].to_numpy()[rows["i"]].astype(np.int32)
    pd.to_pickle({"rows": rows, "countries": pd.DataFrame(facts), "months": months, "series": series,
                  "x": x}, folder / "rows.pkl")
    return rows, pd.DataFrame(facts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch", "build"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--today", help="month of the forecast, such as 2026-12 (this month if omitted)")
    args = parser.parse_args(argv)
    if args.command == "fetch":
        fetch(args.folder, sorted(M49))
        return
    rows, facts = build(args.folder, args.today)
    print(f"{len(rows['t'])} rows, {len(facts)} countries, {int(facts['live'].sum())} with new prices")


if __name__ == "__main__":
    main()

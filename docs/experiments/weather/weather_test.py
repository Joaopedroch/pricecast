"""Repeat the weather and satellite experiment in llm-thought-process.md.

Writes results.csv, yearly-fresh-foods.csv and crop-calendar-signs.csv. Both models
are always scored on the same forecasts. It does not repeat the jump warnings.
Run from the repository root, after `pip install -r requirements-v2.txt`:

    python docs/experiments/weather/weather_test.py fetch   # weather, vegetation, El Nino
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python docs/experiments/weather/weather_test.py

Price files come from `tools/dieese_forecast.py`. See "How to repeat it" in the record.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen
import warnings

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import basket_forecast as basket  # noqa: E402
import dieese_forecast as v2  # noqa: E402

FRESH = ["Feijão", "Tomate", "Batata", "Leite", "Banana"]
FAST = FRESH[:3]
STAPLES = v2.MAIN
NAMES = {"Feijão": "beans", "Tomate": "tomato", "Batata": "potato", "Leite": "milk", "Banana": "banana",
         "Café": "coffee", "Óleo": "soy", "Carne": "cattle", "Arroz": "rice", "Açúcar": "sugar"}
LATEST = pd.Period("2025-12", "M")  # first month reported apart from 2015 to November 2025

HUBS = {
    "mg_sul": (-21.55, -45.43), "mg_cerrado": (-18.94, -46.99), "es_conilon": (-19.39, -40.07),
    "sp_ribeirao": (-21.18, -47.81), "sp_itapeva": (-23.98, -48.88), "sp_ribeira": (-24.49, -47.84),
    "pr_campos": (-24.79, -50.01), "pr_oeste": (-24.96, -53.46), "sc_norte": (-26.43, -49.24),
    "rs_uruguaiana": (-29.75, -57.09), "rs_central": (-30.04, -52.89), "rs_norte": (-28.26, -52.41),
    "mt_sorriso": (-12.55, -55.72), "ms_cgrande": (-20.45, -54.62), "go_sul": (-17.80, -50.92),
    "mg_norte": (-15.80, -43.31), "ba_oeste": (-12.09, -45.79), "pa_sul": (-8.03, -50.03),
}
# Vegetation points: kilometres averaged around the point, and first date.
NDVI = {
    "mg_sul": (3, "2005-01-01"), "mt_sorriso": (3, "2005-01-01"), "ms_cgrande": (3, "2005-01-01"),
    "rs_uruguaiana": (3, "2005-01-01"), "sp_ribeirao": (3, "2005-01-01"),
    "mg_cerrado": (0, "2004-01-01"), "es_conilon": (0, "2004-01-01"),
}
WEIGHTS = {
    "Feijão": {"pr_campos": 0.30, "go_sul": 0.20, "sp_itapeva": 0.20, "mg_cerrado": 0.15, "ba_oeste": 0.15},
    "Tomate": {"go_sul": 0.35, "sp_itapeva": 0.25, "mg_norte": 0.25, "pr_campos": 0.15},
    "Batata": {"mg_sul": 0.30, "mg_cerrado": 0.20, "sp_itapeva": 0.20, "pr_campos": 0.20, "rs_norte": 0.10},
    "Leite": {"mg_sul": 0.25, "pr_campos": 0.25, "mg_cerrado": 0.20, "rs_central": 0.15, "rs_norte": 0.15},
    "Banana": {"sp_ribeira": 0.30, "sc_norte": 0.25, "mg_norte": 0.20, "es_conilon": 0.15, "ba_oeste": 0.10},
    "Café": {"mg_sul": 0.45, "es_conilon": 0.25, "mg_cerrado": 0.20, "sp_ribeirao": 0.10},
    "Óleo": {"mt_sorriso": 0.40, "pr_oeste": 0.25, "go_sul": 0.20, "rs_central": 0.15},
    "Carne": {"mt_sorriso": 0.30, "ms_cgrande": 0.25, "go_sul": 0.20, "pa_sul": 0.15, "pr_oeste": 0.10},
    "Arroz": {"rs_uruguaiana": 0.55, "rs_central": 0.30, "rs_norte": 0.15},
    "Açúcar": {"sp_ribeirao": 0.50, "go_sul": 0.20, "pr_oeste": 0.15, "ms_cgrande": 0.15},
}


def download(url, parse=bytes):
    for wait in (2, 5, 10, None):
        try:
            request = Request(url, headers={"User-Agent": "pricecast"})
            with urlopen(request, timeout=90) as response:
                return parse(response.read())
        except Exception as error:
            if wait is None:
                raise SystemExit(f"error: no data from {url}: {error}")
            time.sleep(wait)


def get_json(url):
    return download(url, json.loads)


def save(path, data):
    """Write through a temporary file, so an interrupted fetch leaves nothing that looks complete."""
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    part.replace(path)


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for hub, (lat, lon) in HUBS.items():
        path = folder / f"power_{hub}.json"
        if not path.exists():
            answer = get_json(
                "https://power.larc.nasa.gov/api/temporal/daily/point?community=AG&format=JSON"
                "&parameters=PRECTOTCORR,T2M,T2M_MIN,T2M_MAX,GWETROOT,ALLSKY_SFC_SW_DWN"
                f"&latitude={lat}&longitude={lon}&start=20040101&end=20261130"
            )
            save(path, json.dumps({"parameter": answer["properties"]["parameter"]}).encode())
        print("ok", path.name, flush=True)
    base = "https://modis.ornl.gov/rst/api/v1/MOD13Q1/"
    for hub, (km, start) in NDVI.items():
        path = folder / f"ndvi_{hub}.json"
        if not path.exists():
            point = f"latitude={HUBS[hub][0]}&longitude={HUBS[hub][1]}"
            dates = [d["modis_date"] for d in get_json(f"{base}dates?{point}")["dates"]
                     if start <= d["calendar_date"] <= "2026-11-30"]

            def pull(ten):
                answer = get_json(f"{base}subset?{point}&band=250m_16_days_NDVI&startDate={ten[0]}"
                                  f"&endDate={ten[-1]}&kmAboveBelow={km}&kmLeftRight={km}")
                scale = float(answer.get("scale", 0.0001))
                rows = []
                for s in answer["subset"]:
                    good = [v * scale for v in s["data"] if v > -2000]
                    rows.append([s["calendar_date"], sum(good) / len(good) if good else None])
                return rows

            with ThreadPoolExecutor(8) as pool:
                parts = pool.map(pull, [dates[i : i + 10] for i in range(0, len(dates), 10)])
                save(path, json.dumps(sorted(row for part in parts for row in part)).encode())
        print("ok", path.name, flush=True)
    path = folder / "oni.txt"
    if not path.exists():
        save(path, download("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"))
    print("ok", path.name)


def month_z(s):
    """Distance from the same calendar month in earlier years only (at least three)."""
    months = s.groupby(s.index.month)
    mean = months.transform(lambda g: g.expanding(3).mean().shift(1))
    sd = months.transform(lambda g: g.expanding(3).std().shift(1)).replace(0, np.nan)
    return ((s - mean) / sd).clip(-5.0, 5.0)


def load_weather(folder):
    """Monthly weather and vegetation for each point, and El Nino two months late."""
    full = pd.period_range("2004-01", "2026-11", freq="M")
    weather, green = {}, {}
    for hub in HUBS:
        d = pd.DataFrame(json.loads((folder / f"power_{hub}.json").read_text())["parameter"]).replace(-999, np.nan)
        d.index = pd.to_datetime(d.index).to_period("M")
        g = d.groupby(level=0)

        def days(column, test):
            return g[column].apply(lambda x: float(test(x).sum()) if x.notna().sum() >= 25 else np.nan)

        weather[hub] = pd.DataFrame({
            "rain": g.PRECTOTCORR.sum(min_count=25),
            "temp": g.T2M.mean(),
            "dry_days": days("PRECTOTCORR", lambda x: x < 1.0),
            "heavy_rain": days("PRECTOTCORR", lambda x: x >= 30.0),
            "heat_days": days("T2M_MAX", lambda x: x >= 33.0),
            "frost_days": days("T2M_MIN", lambda x: x <= 3.0),
            "soil": g.GWETROOT.mean(),
            "solar": g.ALLSKY_SFC_SW_DWN.mean(),
        }).reindex(full)
        if weather[hub].temp.isna().any():
            raise SystemExit(f"error: power_{hub}.json does not cover every month. Delete it and fetch again.")
        if hub in NDVI:
            n = pd.DataFrame(json.loads((folder / f"ndvi_{hub}.json").read_text()), columns=["d", "v"]).dropna()
            if n.empty or n.d.max() < "2026-11":
                raise SystemExit(f"error: ndvi_{hub}.json ends early. Delete it and fetch again.")
            green[hub] = n.v.groupby(pd.to_datetime(n.d).dt.to_period("M")).mean().reindex(full).ffill(limit=2)
    oni = pd.read_csv(folder / "oni.txt", sep=r"\s+")
    middle = dict(zip("DJF JFM FMA MAM AMJ MJJ JJA JAS ASO SON OND NDJ".split(), range(1, 13)))
    months = pd.PeriodIndex([f"{y}-{middle[s]:02}" for s, y in zip(oni.SEAS, oni.YR)], freq="M")
    nino = pd.Series(oni.ANOM.values, index=months).shift(2, freq="M").reindex(full)
    if nino.isna().any():
        raise SystemExit("error: oni.txt does not cover every month. Delete it and fetch again.")
    return weather, green, nino


def broad_features(idx, weather, green, nino):
    """The 19 broad weather features and 5 vegetation features of each food."""
    full = nino.index
    angle = 2 * np.pi * full.month.values / 12
    sin, cos = pd.Series(np.sin(angle), index=full), pd.Series(np.cos(angle), index=full)
    wx, veg = {}, {}
    for food, weights in WEIGHTS.items():
        w = sum(share * weather[h] for h, share in weights.items())
        rain = month_z(w.rain.rolling(3).sum())
        drought, flood = (-rain).clip(lower=0.0), rain.clip(lower=0.0)
        temp = month_z(w.temp.rolling(3).mean())
        soil = month_z(w.soil.rolling(3).mean())
        wx[food] = pd.DataFrame({
            "rain3_z": rain, "drought3": drought, "flood3": flood,
            "dry_days3": month_z(w.dry_days.rolling(3).sum()),
            "heavy_rain3": month_z(w.heavy_rain.rolling(3).sum()),
            "temp3_z": temp,
            "heat_days3": month_z(w.heat_days.rolling(3).sum()),
            "frost_days3": w.frost_days.rolling(3).sum(),
            "soil3_z": soil, "soil_dry3": (-soil).clip(lower=0.0),
            "solar3_z": month_z(w.solar.rolling(3).mean()),
            "drought3_sin": drought * sin, "drought3_cos": drought * cos,
            "flood3_sin": flood * sin, "flood3_cos": flood * cos,
            "temp3_sin": temp * sin, "temp3_cos": temp * cos,
            "el_nino": nino.clip(lower=0.0), "la_nina": (-nino).clip(lower=0.0),
        }, index=full).reindex(idx)

        seen = {h: share for h, share in weights.items() if h in green}
        columns = ["ndvi1_z", "ndvi3_z", "ndvi_drop", "ndvi3_sin", "ndvi3_cos"]
        if not seen:
            veg[food] = pd.DataFrame(0.0, index=idx, columns=columns)
            continue
        n = sum(share / sum(seen.values()) * green[h] for h, share in seen.items())
        three = month_z(n.rolling(3).mean())
        veg[food] = pd.DataFrame(
            dict(zip(columns, [month_z(n), three, (-three).clip(lower=0.0), three * sin, three * cos])), index=full
        ).reindex(idx)
    return wx, veg


def window_carry(series, months, agg="mean"):
    """Sum or average the months of a crop window as they arrive, then keep it until the next one."""
    out, window, last, inside = [], [], np.nan, False
    for date, value in series.items():
        if date.month in months:
            if not inside:
                window, inside = [], True
            if pd.notna(value):
                window.append(float(value))
            if window:
                last = sum(window) if agg == "sum" else float(np.mean(window))
        else:
            inside = False
        out.append(last)
    return pd.Series(out, index=series.index)


def crop_features(idx, weather):
    """Two crop calendar features for each fast crop and each staple."""
    full = next(iter(weather.values())).index
    hubs = {
        h: pd.DataFrame({
            "rain": month_z(d.rain),
            "rain2": month_z(d.rain.rolling(2).sum()),
            "heavy2": month_z(d.heavy_rain.rolling(2).sum()),
            "temp2": month_z(d.temp.rolling(2).mean()),
            "soil": month_z(d.soil),
            "soil2": month_z(d.soil.rolling(2).mean()),
            "soil3": month_z(d.soil.rolling(3).mean()),
            "soil6": month_z(d.soil.rolling(6).mean()),
            "frost": d.frost_days,
        }, index=full)
        for h, d in weather.items()
    }

    def mix(weights, column):
        return sum(share * hubs[h][column] for h, share in weights.items())

    def seasons(schedule, column):
        out = pd.Series(np.nan, index=full)
        for months, weights in schedule:
            mask = full.month.isin(months)
            out[mask] = mix(weights, column)[mask]
        return out

    def dry(values):
        return (-values).clip(lower=0.0)

    def wet(values):
        return values.clip(lower=0.0)

    beans = [
        ([8, 9, 10, 11, 12], {"pr_campos": 0.55, "sp_itapeva": 0.45}),
        ([1, 2, 3, 4], {"pr_campos": 0.40, "mg_cerrado": 0.30, "ba_oeste": 0.30}),
        ([5, 6, 7], {"go_sul": 0.55, "mg_cerrado": 0.45}),
    ]
    tomato = [
        ([10, 11, 12, 1, 2, 3], {"sp_itapeva": 0.55, "pr_campos": 0.45}),
        ([4, 5, 6, 7, 8, 9], {"go_sul": 0.60, "mg_norte": 0.40}),
    ]
    potato = [
        ([9, 10, 11, 12, 1, 2], {"pr_campos": 0.50, "mg_sul": 0.35, "rs_norte": 0.15}),
        ([3, 4, 5, 6, 7, 8], {"sp_itapeva": 0.45, "mg_cerrado": 0.35, "mg_sul": 0.20}),
    ]
    coffee = {"mg_sul": 0.55, "mg_cerrado": 0.25, "es_conilon": 0.20}
    cattle = {"mt_sorriso": 0.35, "ms_cgrande": 0.35, "go_sul": 0.30}
    rice = {"rs_uruguaiana": 0.60, "rs_central": 0.40}
    soy = {"mt_sorriso": 0.45, "pr_oeste": 0.30, "go_sul": 0.25}
    sugar = {"sp_ribeirao": 0.60, "go_sul": 0.20, "pr_oeste": 0.20}
    features = {
        "Feijão": (seasons(beans, "rain2").abs(), dry(seasons(beans, "soil2"))),
        "Tomate": (0.5 * wet(seasons(tomato, "rain2")) + 0.5 * wet(seasons(tomato, "heavy2")),
                   seasons(tomato, "temp2").abs()),
        "Batata": (seasons(potato, "rain2").abs(), dry(seasons(potato, "soil2"))),
        "Café": (window_carry(mix(coffee, "frost"), {6, 7, 8}, "sum"),
                 window_carry(dry(mix(coffee, "soil")), {9, 10, 11, 12})),
        "Óleo": (window_carry(dry(mix(soy, "soil")), {12, 1, 2}),
                 window_carry(wet(mix(soy, "rain")), {1, 2, 3})),
        "Carne": (dry(mix(cattle, "soil6")).shift(12), dry(mix(cattle, "soil3"))),
        "Arroz": (window_carry(wet(mix(rice, "rain")), {10, 11, 12}),
                  window_carry(wet(mix(rice, "rain")), {2, 3, 4, 5})),
        "Açúcar": (window_carry(dry(mix(sugar, "soil")), {10, 11, 12, 1, 2, 3}),
                   window_carry(wet(mix(sugar, "rain")), {4, 5, 6, 7, 8, 9, 10, 11})),
    }
    return {f: pd.DataFrame({"bio1": a, "bio2": b}, index=full).reindex(idx) for f, (a, b) in features.items()}


def forecast_month(i, prices, inputs, target, ahead, penalty, match=None):
    """Average a ridge per food, a pooled forest and pooled boosted trees, using only known outcomes."""
    warnings.filterwarnings("ignore")
    rows, train, now = [], [], []
    for food, x in inputs.items():
        t = x.assign(y=target[food]).iloc[: i - ahead + 1].dropna()
        if match is not None:  # train only on months where the other model's inputs are complete too
            t = t[match[food].loc[t.index].notna().all(axis=1)]
        keep = [c for c in x if t[c].std() > 1e-9]
        price = prices[food]
        rows.append({
            "made": price.index[i], "month": price.index[i + ahead], "food": food,
            "today": float(price.iloc[i]), "actual": float(price.iloc[i + ahead]),
            "ridge": basket._ridge(t[keep].values, t.y.values, x[keep].iloc[i].values, penalty, np),
        })
        train.append(t)
        now.append(x.iloc[i].values)
    pooled = pd.concat(train)
    x, y, now = pooled.drop(columns="y").values, pooled.y.values, np.array(now)
    forest = RandomForestRegressor(200, min_samples_leaf=5, max_features=1 / 3, random_state=0)
    boosted = HistGradientBoostingRegressor(
        max_iter=100, learning_rate=0.05, max_leaf_nodes=8, min_samples_leaf=30, random_state=0
    )
    for row, a, b in zip(rows, forest.fit(x, y).predict(now), boosted.fit(x, y).predict(now)):
        row["forecast"] = row["today"] * float(np.exp(np.mean([row.pop("ridge"), a, b])))
    return rows


def backtest(prices, inputs, ahead, penalty, match=None):
    target = {f: np.log(prices[f]).shift(-ahead) - np.log(prices[f]) for f in inputs}
    idx = next(iter(prices.values())).index
    months = [i for i in range(len(idx) - ahead) if idx[i + ahead].year >= 2015]
    nested = Parallel(n_jobs=-1)(delayed(forecast_month)(i, prices, inputs, target, ahead, penalty, match) for i in months)
    return pd.DataFrame([row for month in nested for row in month])


def compare(price_model, with_weather):
    """Keep only the forecasts that both models made."""
    both = price_model.merge(with_weather[["made", "food", "forecast"]], on=["made", "food"], suffixes=("", "_wx"))
    both = both.dropna(subset=["forecast", "forecast_wx"])
    for name, column in (("miss_today", "today"), ("miss_price", "forecast"), ("miss_wx", "forecast_wx")):
        both[name] = (both[column] - both.actual).abs() / both.actual * 100
    both["gain"] = both.miss_price - both.miss_wx
    return both


def summary(part, block=None):
    """Average misses and the monthly gain, with a 90% range when `block` is given."""
    gain = part.groupby("month").gain.mean().sort_index().to_numpy()
    n = len(gain)
    out = {
        "forecasts": len(part),
        "todays_price_miss_pct": f"{part.miss_today.mean():.2f}",
        "price_model_miss_pct": f"{part.miss_price.mean():.2f}",
        "with_weather_miss_pct": f"{part.miss_wx.mean():.2f}",
        "gain_points": f"{gain.mean():+.2f}",
    }
    if block:
        # Blocks wrap from the last month to the first, so every month is drawn equally often.
        starts = np.random.default_rng(0).integers(0, n, (20000, -(-n // block)))
        draws = gain[(starts[..., None] + np.arange(block)).reshape(20000, -1)[:, :n] % n].mean(1)
        out["ci90_low"], out["ci90_high"] = (f"{np.quantile(draws, q):+.2f}" for q in (0.05, 0.95))
    out["months"], out["months_weather_better"] = n, int((gain > 0).sum())
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("cmd", nargs="?", choices=["run", "fetch"], default="run")
    parser.add_argument("--data-dir", type=Path, default=Path("prices/dieese-v2"), help="Price files")
    parser.add_argument("--weather-dir", type=Path, default=Path("prices/weather"), help="Weather files")
    parser.add_argument("--out", type=Path, default=HERE, help="Folder for the three CSV files")
    parser.add_argument("--match-rows", action="store_true",
                        help="Train the price model on the same months as the weather model. Needs --out")
    args = parser.parse_args(argv)
    if args.match_rows and args.out.resolve() == HERE:
        parser.error("--match-rows needs --out, so the published tables are not overwritten")
    if args.cmd == "fetch":
        return fetch(args.weather_dir)

    ml = v2._require_ml()
    parsed = v2.parse_dieese_html((args.data_dir / "sao-paulo.html").read_text(encoding="utf-8", errors="replace"))
    shelf = pd.DataFrame.from_dict(parsed, orient="index").astype(float).loc[:"2026-11"]
    shelf.index = pd.PeriodIndex(shelf.index, freq="M")
    idx = shelf.index
    world, farm, _, robusta = v2._load_upstream_ml(args.data_dir, idx, ml, basket.WORLD_BANK, basket.CHAIN)

    # Price models. The shop inputs are the ones tools/basket_forecast.py uses.
    shop, _ = basket._features(shelf, FRESH + STAPLES, args.data_dir, ml)
    angle = 2 * np.pi * idx.month.values / 12
    at_farm = {}
    for food in STAPLES:
        f, c = np.log(farm[food]), np.log(world[food])
        if food == "Café":
            c = 0.5 * c + 0.5 * np.log(robusta)
        at_farm[food] = pd.DataFrame({
            "farm1": f.diff(), "farm3": f.diff(3), "farm6": f.diff(6), "farm_z": v2._rolling_z_series(f),
            "com3": c.diff(3), "com6": c.diff(6), "farm_com_z": v2._rolling_z_series(f - c),
            "sin": np.sin(angle), "cos": np.cos(angle),
        }, index=idx)

    weather, green, nino = load_weather(args.weather_dir)
    wx, veg = broad_features(idx, weather, green, nino)
    crop = crop_features(idx, weather)
    shop_prices = {f: shelf[f] for f in FRESH + STAPLES}

    rows, yearly = [], []

    def add(test, target, ahead, label, both):
        block = {3: 6, 6: 9, 12: 12}[ahead]
        for period, part, size in (("2015-01 to 2025-11", both[both.month < LATEST], block),
                                   ("2025-12 to 2026-11", both[both.month >= LATEST], 1)):
            rows.append({"test": test, "target": target, "months_ahead": ahead, "features_added": label,
                         "period": period, **summary(part, size)})

    # Broad weather and vegetation
    for target, foods, prices, base, ahead in (
        ("Sao Paulo shop price: beans tomato potato milk banana", FRESH, shop_prices, shop, 3),
        ("Parana farm price: coffee soy cattle rice sugar", STAPLES, farm, at_farm, 6),
    ):
        inputs = {f: base[f] for f in foods}
        plain = None if args.match_rows else backtest(prices, inputs, ahead, 25.0)
        pairs = {}
        for label, extra in (("vegetation", [veg]), ("weather", [wx]), ("weather and vegetation", [wx, veg])):
            added = {f: inputs[f].join([e[f] for e in extra]) for f in foods}
            alone = backtest(prices, inputs, ahead, 25.0, added) if args.match_rows else plain
            pairs[label] = compare(alone, backtest(prices, added, ahead, 25.0))
            print("done:", label, "-", target, flush=True)
        results = {label: [] for label in pairs}
        for label, both in pairs.items():
            add("broad", target, ahead, label, both)
            results[label] = rows[-2:]
        del rows[-6:]
        rows += [results[label][period] for period in (0, 1) for label in pairs]
        if foods == FRESH:
            for label, both in pairs.items():
                # A year runs from December to November, so 2015 has 11 months.
                year = both.month.map(lambda m: m.year + (m.month == 12))
                for y, part in both.groupby(year):
                    yearly.append({"features_added": label, "year_ending_november": y, **summary(part)})

    # Crop calendar
    for target, foods, prices, base, ahead, penalty in (
        ("Sao Paulo shop price: beans tomato potato", FAST, shop_prices, shop, 3, 15.0),
        ("Sao Paulo shop price: coffee soybean oil beef rice sugar", STAPLES, shop_prices, shop, 3, 10.0),
        ("Parana farm price: coffee soy cattle rice sugar", STAPLES, farm, at_farm, 6, 10.0),
        ("Parana farm price: coffee soy cattle rice sugar", STAPLES, farm, at_farm, 12, 10.0),
    ):
        inputs = {f: base[f] for f in foods}
        added = {f: inputs[f].join(crop[f]) for f in foods}
        alone = backtest(prices, inputs, ahead, penalty, added if args.match_rows else None)
        both = compare(alone, backtest(prices, added, ahead, penalty))
        add("crop calendar", target, ahead, "two crop calendar features", both)
        print("done: crop calendar -", target, ahead, flush=True)

    # Did each staple's link with the farm price 6 months later keep its direction?
    signs = []
    for food in STAPLES:
        later = np.log(farm[food]).shift(-6) - np.log(farm[food])
        for column in ("bio1", "bio2"):
            d = pd.DataFrame({"x": crop[food][column], "y": later}).dropna()
            month = d.index + 6
            first, second = d[month.year < 2015], d[(month.year >= 2015) & (month < LATEST)]
            a, b = first.x.corr(first.y), second.x.corr(second.y)
            known = bool(np.isfinite(a) and np.isfinite(b))
            signs.append({"food": NAMES[food], "feature": column,
                          "correlation_2007_2014": f"{a:+.2f}" if np.isfinite(a) else "",
                          "correlation_2015_2025": f"{b:+.2f}" if np.isfinite(b) else "",
                          "changed_direction": ("yes" if a * b < 0 else "no") if known else "not measurable"})

    args.out.mkdir(parents=True, exist_ok=True)
    for name, table in (("results.csv", rows), ("yearly-fresh-foods.csv", yearly), ("crop-calendar-signs.csv", signs)):
        pd.DataFrame(table).to_csv(args.out / name, index=False, lineterminator="\n")

    earlier = [r for r in yearly if r["features_added"] == "weather" and r["year_ending_november"] <= 2025]
    lost = sum(float(r["gain_points"]) < 0 for r in earlier)
    measured = [r for r in signs if r["changed_direction"] != "not measurable"]
    changed = sum(r["changed_direction"] == "yes" for r in measured)
    print(f"Broad weather lost to prices alone in {lost} of {len(earlier)} earlier years.")
    print(f"{changed} of {len(measured)} crop calendar features changed direction.")


if __name__ == "__main__":
    main()

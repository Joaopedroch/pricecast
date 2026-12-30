"""Test simple three-month forecasts of staple food prices in many countries.

split     list the development and test countries
develop   choose the method on the development half and save it
test      score the saved method on the test half
explore   extra looks chosen after the test
forecast  write the dated forecasts and the prices they start from
known     turn newer price files into the prices file that score_forecasts.py reads

Run world_prices.py first. Needs numpy and pandas. See docs/world-staples.md.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from world_prices import FOLDER, choose, median_rows, read, steps  # noqa: E402
from world_prices import table as table_of  # noqa: E402

SEED = 20261230
AHEAD = 3
FIRST = "2012-01"  # first scored origin
TRAIN = "2008-01"  # first origin the pooled model learns from
YEARS = 3  # earlier years a seasonal change needs
CAP = 1.0
HIGH = np.log(1.30)
MIN_VERDICT = 36
SEASONAL = [(trend, k) for trend in (False, True) for k in (0, 3, 10)]
FEATURES = [
    "season", "trend", "own_1", "own_3", "own_12", "food_1", "food_3", "all_3", "all_12",
    "gap", "level", "rate_3", "last_year", "still", "season_still", "own_3_still",
]
IMPORTED = re.compile(r"import|flour|meal|bread|pasta|noodle|canned|tinned|oil|semolina|couscous", re.I)
LOCAL = re.compile(
    r"millet|sorghum|maize|cassava|gari|yam|potato|taro|cocoyam|teff|fonio|bean|cowpea|pea|"
    r"groundnut|peanut|sesame|lentil|soy|\(.*local|paddy", re.I)


def is_local(name):
    return bool(LOCAL.search(name)) and not IMPORTED.search(name)


def lag(x, k):
    """The table k months earlier. Unknown months are gaps."""
    out = np.full_like(x, np.nan)
    if k < x.shape[1]:
        out[:, k:] = x[:, : x.shape[1] - k]
    return out


def past_mean(x, window, least):
    """Mean over the latest `window` months, this one included, with at least `least` prices."""
    ok = np.isfinite(x)
    total = np.cumsum(np.where(ok, x, 0), axis=1)
    count = np.cumsum(ok, axis=1)
    total = total - np.pad(total, ((0, 0), (window, 0)))[:, : x.shape[1]]
    count = count - np.pad(count, ((0, 0), (window, 0)))[:, : x.shape[1]]
    return np.where(count >= least, total / np.maximum(count, 1), np.nan)


def swing(season):
    """Highest minus lowest usual seasonal change over the latest 12 origins."""
    past = np.stack([lag(season, k) for k in range(12)])
    full = np.isfinite(past).all(axis=0)
    return np.where(full, past.max(axis=0) - past.min(axis=0), np.nan)


def food_index(x, foods):
    """Log price index of one country: chained median one-month change over foods."""
    step = steps(x)
    by_food = np.array([median_rows(step[foods == f]) for f in np.unique(foods)])
    return np.cumsum(np.nan_to_num(median_rows(by_food)))


def seasonal(change, ahead, shift=0):
    """Usual change over the next `ahead` months, from earlier years only.

    change[t] is the median change of one food from t-ahead to t, so it is known at t.
    Returns (mean over earlier years, mean over all past months, number of years).
    """
    size = len(change)
    same = np.full((size // 12 + 2, size), np.nan)
    for k in range(1, same.shape[0]):
        back = 12 * k - ahead - shift  # the window that started `shift` months later in the year
        if not 0 <= back < size:
            continue
        same[k, back:] = change[: size - back]
    ok = np.isfinite(same)
    years = ok.sum(axis=0)
    mean = np.where(years >= YEARS, np.nansum(same, axis=0) / np.maximum(years, 1), np.nan)
    known = np.isfinite(change)
    trend = np.cumsum(np.nan_to_num(change)) / np.maximum(np.cumsum(known), 1)
    return mean, trend, years


def country_rows(x, rate, foods, ahead=AHEAD, relative=False, shift=0, live=None):
    """One row per series and origin month that can be scored.

    With `live`, a column number: rows to forecast from that month on, scored or not.
    """
    index = food_index(x, foods)
    if relative:
        x = x - index
    size = x.shape[1]
    future = lag(x[:, ::-1], ahead)[:, ::-1] - x
    before = x - lag(x, ahead)
    step = x - lag(x, 1)
    ones = np.ones_like(x)
    f = {name: np.full_like(x, np.nan) for name in ("season_raw", "trend", "years", "food_1", "food_3", "gap", "markets")}
    for food in np.unique(foods):
        at = np.flatnonzero(foods == food)
        mean, trend, years = seasonal(median_rows(before[at]), ahead, shift)
        f["season_raw"][at], f["trend"][at], f["years"][at] = mean, trend, years
        f["food_1"][at] = median_rows(step[at])
        f["food_3"][at] = median_rows(x[at] - lag(x[at], 3))
        distance = x[at] - median_rows(x[at])
        f["gap"][at] = distance - past_mean(distance, 12, 6)
        f["markets"][at] = np.isfinite(x[at]).sum(axis=0)
    f["season"] = f["season_raw"] - f["trend"]
    f["swing"] = swing(f["season"])
    f["own_1"], f["own_3"], f["own_12"] = step, x - lag(x, 3), x - lag(x, 12)
    i3 = index - lag(index[None], 3)[0]
    i12 = index - lag(index[None], 12)[0]
    f["inflation"] = ones * i12
    f["all_3"], f["all_12"] = (ones * 0, ones * 0) if relative else (ones * i3, ones * i12)
    f["level"] = x - past_mean(x, 12, 6)
    f["rate_3"] = ones * median_rows(rate - lag(rate, 3))
    f["last_year"] = lag(x, 12 - ahead) - lag(x, 12)
    f["still"] = past_mean(np.where(np.isfinite(step), np.abs(step) < 1e-9, np.nan).astype(float), 12, 6)
    f["season_still"] = f["season"] * f["still"]
    f["own_3_still"] = f["own_3"] * f["still"]
    year_ago = lag(x, 12 - ahead) - x
    ok = np.isfinite(x) & np.isfinite(f["season"])
    if live is None:
        ok &= np.isfinite(future) & np.isfinite(year_ago)
    else:
        ok[:, :live] = False
    i, t = np.nonzero(ok)
    rows = {name: value[i, t].astype(np.float32) for name, value in f.items()}
    rows.update(i=i, t=t, y=future[i, t], year_ago=year_ago[i, t], food=foods[i], size=size)
    return rows


def matrix(rows):
    values = np.column_stack([rows[name] for name in FEATURES]).astype(float)
    return np.clip(np.nan_to_num(values), -0.7, 0.7)


def weights(country, t, food):
    """Foods weigh the same within a country and month. Each country and month adds up to one."""
    keys = pd.DataFrame({"c": country, "t": t, "f": food})
    markets = keys.groupby(["c", "t", "f"])["f"].transform("size").to_numpy()
    foods = keys.groupby(["c", "t"])["f"].transform("nunique").to_numpy()
    return 1.0 / (markets * foods)


def fit(z, y, w, absolute):
    """Weighted ridge regression, or least absolute error by reweighting. Returns coefficients."""
    y = np.clip(y, -0.5, 0.5)
    scale = np.sqrt(np.average(z**2, axis=0, weights=w)) + 1e-9
    z = np.column_stack([np.ones(len(z)), z / scale])
    penalty = np.eye(z.shape[1]) * 0.001 * w.sum()
    penalty[0, 0] = 0
    now, beta = w, None
    for _ in range(12 if absolute else 1):
        left = z.T * now
        beta = np.linalg.solve(left @ z + penalty * now.sum() / w.sum(), left @ y)
        now = w / np.maximum(np.abs(y - z @ beta), 0.01)
    return np.concatenate([beta[:1], beta[1:] / scale])


def predict(beta, z):
    return beta[0] + z @ beta[1:]


def collect(data, countries, months=None, **options):
    """Stack the rows of several countries."""
    series, _, x, rate, _ = data
    parts = []
    for number, iso3 in enumerate(countries):
        at = np.flatnonzero(series["iso3"] == iso3)
        rows = country_rows(x[at], rate[at], series["commodity_id"].to_numpy()[at], **options)
        size = rows.pop("size")
        assert size == x.shape[1]
        rows["i"] = at[rows["i"]]
        rows["c"] = np.full(len(rows["i"]), number)
        parts.append(rows)
    return {name: np.concatenate([p[name] for p in parts]) for name in parts[0]}


def season_guess(rows, trend, k):
    shrink = rows["years"] / (rows["years"] + k)
    return shrink * (rows["season_raw"] if trend else rows["season"])


def scramble(rows, rng):
    """Give each series the outcome of another month of the same country."""
    size = int(rows["t"].max()) + 1
    y = np.full(len(rows["y"]), np.nan)
    for c in np.unique(rows["c"]):
        at = np.flatnonzero(rows["c"] == c)
        months = np.unique(rows["t"][at])
        other = np.zeros(size, int)
        other[months] = rng.permutation(months)
        table = pd.Series(rows["y"][at], index=pd.MultiIndex.from_arrays([rows["i"][at], rows["t"][at]]))
        y[at] = table.reindex(pd.MultiIndex.from_arrays([rows["i"][at], other[rows["t"][at]]])).to_numpy()
    return y


def pooled(train, rows, months, absolute, ahead=AHEAD, y=None):
    """Yearly refits on targets known before each year. Returns predictions, one beta per year."""
    z, target = matrix(train), train["y"] if y is None else y
    w = weights(train["c"], train["t"], train["food"])
    good = np.isfinite(target) & (train["t"] >= months.index(TRAIN))
    out, betas, new = np.full(len(rows["t"]), np.nan), {}, matrix(rows)
    year = np.array([int(m[:4]) for m in months])[rows["t"]]
    for when in np.unique(year):
        if when < int(FIRST[:4]):
            continue
        known = good & (train["t"] + ahead < months.index(f"{when}-01"))
        betas[int(when)] = fit(z[known], target[known], w[known], absolute)
        out[year == when] = predict(betas[int(when)], new[year == when])
    return out, betas


def losses(rows, guesses, cap=CAP, percent=False):
    """Miss of every guess on every row."""
    out = {}
    for name, guess in guesses.items():
        miss = np.abs(np.exp(guess - rows["y"]) - 1) if percent else np.abs(guess - rows["y"])
        out[name] = np.minimum(miss, cap) if cap else miss
    return out


def monthly(rows, loss, keep=None, size=None):
    """Weighted mean miss as a table of countries by months."""
    keep = np.ones(len(rows["t"]), bool) if keep is None else keep
    c, t = rows["c"][keep], rows["t"][keep]
    w = weights(c, t, rows["food"][keep])
    shape = int(rows["c"].max()) + 1, size or int(rows["t"].max()) + 1
    base = np.bincount(c * shape[1] + t, minlength=shape[0] * shape[1]).reshape(shape)
    tables = {}
    for name, value in loss.items():
        total = np.bincount(c * shape[1] + t, w * value[keep], shape[0] * shape[1]).reshape(shape)
        tables[name] = np.where(base >= 3, total, np.nan)
    return tables


def gain(today, other):
    """Percentage of today's miss that disappears, for each country."""
    ok = np.isfinite(today) & np.isfinite(other)
    a, b = np.where(ok, today, 0).sum(-1), np.where(ok, other, 0).sum(-1)
    return 100 * (1 - b / np.where(a > 0, a, np.nan))


def blocks(size, length, draws, rng):
    """Circular block bootstrap: positions of `draws` resampled calendars."""
    count = int(np.ceil(size / length))
    start = rng.integers(0, size, (draws, count, 1))
    return ((start + np.arange(length)) % size).reshape(draws, -1)[:, :size]


def world(today, other, length=12, draws=2000, seed=SEED):
    """Mean gain over countries and its 90% interval over countries and calendar blocks."""
    used = np.flatnonzero(np.isfinite(today).any(axis=0))
    today, other = today[:, used[0] : used[-1] + 1], other[:, used[0] : used[-1] + 1]
    rng = np.random.default_rng(seed)
    result = []
    for when in blocks(today.shape[1], length, draws, rng):
        who = rng.integers(0, len(today), len(today))
        result.append(np.nanmean(gain(today[who][:, when], other[who][:, when])))
    low, high = np.percentile(result, [5, 95])
    point = np.nanmean(gain(today, other))
    return {"gain": float(point), "low": float(low), "high": float(high), "se": float(np.std(result))}


def verdicts(today, other, names, length=12, draws=2000, seed=SEED, rate=0.10):
    """Gain, interval and verdict for each country, with a false discovery rate over all."""
    rng = np.random.default_rng(seed)
    table = []
    for name, a, b in zip(names, today, other):
        ok = np.isfinite(a) & np.isfinite(b)
        a, b = a[ok], b[ok]
        row = {"iso3": name, "months": len(a), "today": 100 * a.mean(), "method": 100 * b.mean(),
               "gain": float(gain(a, b)), "low": np.nan, "high": np.nan, "p": np.nan}
        if len(a) >= MIN_VERDICT:
            at = blocks(len(a), length, draws, rng)
            se = np.std(gain(a[at], b[at]))
            df = max(1, int(np.ceil(len(a) / length)) - 1)
            t = np.random.default_rng(seed).standard_t(df, 200_000)
            edge = np.quantile(t, 0.95) * se
            row.update(low=row["gain"] - edge, high=row["gain"] + edge,
                       p=float(np.mean(np.abs(t) >= abs(row["gain"]) / se)))
        table.append(row)
    table = pd.DataFrame(table)
    tested = table["p"].dropna().sort_values()
    limit = tested[tested <= rate * np.arange(1, len(tested) + 1) / max(len(tested), 1)]
    passed = table["p"] <= (limit.max() if len(limit) else -1)
    table["verdict"] = np.where(table["p"].isna(), "too short", np.where(
        ~passed, "cannot tell", np.where(table["gain"] > 0, "beats", "loses")))
    return table


def qualify(data):
    """Countries with 24 months from 2012 that have three or more prices to score."""
    series, months, x, _, _ = data
    good = []
    for iso3 in sorted(series["iso3"].unique()):
        at = np.flatnonzero(series["iso3"] == iso3)
        rows = country_rows(x[at], x[at] * np.nan, series["commodity_id"].to_numpy()[at])
        t = rows["t"][rows["t"] >= months.index(FIRST)]
        if (np.bincount(t, minlength=1) >= 3).sum() >= 24:
            good.append(iso3)
    return good


def split(countries):
    order = np.random.default_rng(SEED).permutation(sorted(countries))
    half = (len(order) + 1) // 2
    return sorted(order[:half].tolist()), sorted(order[half:].tolist())


def scored(rows, months):
    return rows["t"] >= months.index(FIRST)


def only(rows, keep):
    return {name: value[keep] for name, value in rows.items()}


def season_name(trend, k):
    return f"seasonal, {'with' if trend else 'no'} trend, k={k}"


def cross_fit(rows, months, absolute, folds=5):
    """Predict each country with models that never saw it."""
    out = np.full(len(rows["t"]), np.nan)
    for fold in range(folds):
        mine = rows["c"] % folds == fold
        out[mine] = pooled(only(rows, ~mine), only(rows, mine), months, absolute)[0]
    return out


def develop(data, countries):
    """Try every version on the development half. Return the frozen choices and all scores."""
    months = data[1]
    rows = collect(data, countries)
    guesses = {"today": np.zeros(len(rows["t"])), "year ago": rows["year_ago"]}
    for trend, k in SEASONAL:
        guesses[season_name(trend, k)] = season_guess(rows, trend, k)
    for absolute in (False, True):
        guesses["pooled, absolute" if absolute else "pooled, squares"] = cross_fit(rows, months, absolute)
    keep = scored(rows, months)
    tables = monthly(rows, losses(rows, guesses), keep)
    scores = {n: world(tables["today"], t) for n, t in tables.items() if n != "today"}
    season = max(SEASONAL, key=lambda v: scores[season_name(*v)]["gain"])
    absolute = scores["pooled, absolute"]["gain"] > scores["pooled, squares"]["gain"]
    pool = "pooled, absolute" if absolute else "pooled, squares"
    method = "pooled" if scores[pool]["gain"] > scores[season_name(*season)]["gain"] else "seasonal"
    best = tables[pool if method == "pooled" else season_name(*season)]
    single = verdicts(tables["today"], best, countries)
    spread = (single["high"] - single["gain"]) / 1.8
    cuts = {name: float(np.nanmedian(np.abs(rows[name][keep]))) for name in ("swing", "still", "own_3")}
    return {
        "seed": SEED, "ahead": AHEAD, "develop": countries, "season_trend": season[0],
        "season_k": season[1], "absolute": bool(absolute), "method": method, "cuts": cuts,
        "scores": scores, "smallest_world_gain": 2.49 * scores[pool if method == "pooled" else season_name(*season)]["se"],
        "smallest_country_gain": float(2.6 * spread.median()),
    }


def frozen_guesses(choice, train, rows, months, ahead=AHEAD, y=None):
    pool, betas = pooled(train, rows, months, choice["absolute"], ahead, y)
    season = season_guess(rows, choice["season_trend"], choice["season_k"])
    return {
        "today": np.zeros(len(rows["t"])), "year ago": rows["year_ago"],
        "seasonal": season, "pooled": pool,
    }, betas


def traits(rows, cuts, local):
    return {
        "large seasonal swing": (rows["swing"] > cuts["swing"], np.isfinite(rows["swing"])),
        "many months without a change": (rows["still"] > cuts["still"], np.isfinite(rows["still"])),
        "food inflation above 30%": (rows["inflation"] > HIGH, np.isfinite(rows["inflation"])),
        "large recent move": (np.abs(rows["own_3"]) > cuts["own_3"], np.isfinite(rows["own_3"])),
        "local crop, not imported or processed": (local[rows["i"]], np.ones(len(rows["i"]), bool)),
        "five or more markets": (rows["markets"] >= 5, np.ones(len(rows["i"]), bool)),
    }


def trait_effects(rows, loss, method, keep, cuts, local, seed=SEED):
    """Gain with the trait minus gain without it, inside each country, then the mean over countries."""
    rng = np.random.default_rng(seed)
    out = {}
    for name, (yes, known) in traits(rows, cuts, local).items():
        parts, enough = [], np.ones(int(rows["c"].max()) + 1, bool)
        for side in (yes, ~yes):
            t = monthly(rows, loss, keep & known & side)
            parts.append(gain(t["today"], t[method]))
            enough &= np.isfinite(t["today"]).sum(axis=1) >= 24
        change = (parts[0] - parts[1])[enough]
        if len(change) < 3:
            continue
        draws = np.array([rng.choice(change, len(change)).mean() for _ in range(4000)])
        out[name] = {
            "countries": int(len(change)), "with": float(parts[0][enough].mean()),
            "without": float(parts[1][enough].mean()), "difference": float(change.mean()),
            "low": float(np.percentile(draws, 5)), "high": float(np.percentile(draws, 95)),
        }
    return out


def test(data, choice, countries, train_countries, cross=False):
    """Score the frozen method on the test half and try to break it."""
    series, months = data[0], data[1]
    method = choice["method"]
    train = collect(data, train_countries)
    rows = collect(data, countries)
    guesses, betas = frozen_guesses(choice, train, rows, months)
    keep = scored(rows, months)
    loss = losses(rows, guesses)
    tables = monthly(rows, loss, keep)
    today, mine = tables["today"], tables[method]
    out = {"countries": countries, "forecasts": int(keep.sum()), "method": method}
    out["world"] = {n: world(today, t) for n, t in tables.items() if n != "today"}
    out["miss"] = {n: float(100 * np.nanmean(np.nanmean(t, axis=1))) for n, t in tables.items()}
    by_country = verdicts(today, mine, countries)
    for name, t in tables.items():
        if name not in ("today", method):
            by_country[name.replace(" ", "_")] = gain(today, t)
    out["counts"] = {n: verdicts(today, t, countries)["verdict"].value_counts().to_dict()
                     for n, t in tables.items() if n != "today"}

    checks = {}
    # Tests meant to fail
    wrong = collect(data, countries, shift=6)
    same = pd.MultiIndex.from_arrays([wrong["i"], wrong["t"]]).get_indexer(
        pd.MultiIndex.from_arrays([rows["i"], rows["t"]]))
    shifted = season_guess(wrong, choice["season_trend"], choice["season_k"])
    placebo = np.where(same >= 0, shifted[same], np.nan)
    both = keep & np.isfinite(placebo)
    t = monthly(rows, losses(rows, {"today": guesses["today"], "wrong": placebo, "right": guesses["seasonal"]}), both)
    checks["seasonal guess, right season, same rows"] = world(t["today"], t["right"])
    checks["seasonal guess, wrong season"] = world(t["today"], t["wrong"])
    noise = scramble(train, np.random.default_rng(SEED))
    fake, _ = pooled(train, rows, months, choice["absolute"], y=noise)
    t = monthly(rows, losses(rows, {"today": guesses["today"], "fake": fake}), keep)
    checks["pooled model, scrambled past"] = world(t["today"], t["fake"])
    # Other definitions
    pair = {"today": guesses["today"], "method": guesses[method]}
    for name, options in {"no cap": {"cap": None}, "percentage error": {"cap": CAP, "percent": True}}.items():
        t = monthly(rows, losses(rows, pair, **options), keep)
        checks[name] = world(t["today"], t["method"])
    moving = keep & (np.nan_to_num(rows["still"]) < 0.5)
    pick = {
        "food inflation under 30%": keep & (rows["inflation"] <= HIGH),
        "food inflation above 30%": keep & (rows["inflation"] > HIGH),
        "without markets that rarely change": moving,
        "origins 2012 to 2019": keep & (rows["t"] < months.index("2020-01")),
        "origins 2020 to 2026": keep & (rows["t"] >= months.index("2020-01")),
    }
    for name, chosen in pick.items():
        t = monthly(rows, loss, chosen)
        ok = (np.isfinite(t["today"]).sum(axis=1) >= 12)
        if ok.sum() >= 3:
            checks[name] = {**world(t["today"][ok], t[method][ok]), "countries": int(ok.sum())}
    checks["6-month blocks"] = world(today, mine, length=6)
    each = gain(today, mine)
    alone = [np.nanmean(np.delete(each, k)) for k in range(len(each))]
    checks["leave one country out"] = {"low": float(min(alone)), "high": float(max(alone))}
    year = np.array([m[:4] for m in months])[: today.shape[1]]
    alone = [np.nanmean(gain(today[:, year != y], mine[:, year != y])) for y in np.unique(year[np.isfinite(today).any(axis=0)])]
    checks["leave one year out"] = {"low": float(min(alone)), "high": float(max(alone))}
    whole = np.nansum(np.where(np.isfinite(mine), today, 0)), np.nansum(mine)
    checks["total miss, not mean of countries"] = {"gain": float(100 * (1 - whole[1] / whole[0]))}
    out["checks"] = checks
    local = series["commodity"].map(is_local).to_numpy()
    out["traits"] = trait_effects(rows, loss, method, keep, choice["cuts"], local)
    fitted = cross_fit(train, months, choice["absolute"]) if method == "pooled" else season_guess(
        train, choice["season_trend"], choice["season_k"])
    known = scored(train, months)
    out["traits_develop"] = trait_effects(
        train, losses(train, {"today": np.zeros(len(fitted)), method: fitted}), method, known, choice["cuts"], local)
    out["coefficients"] = dict(zip(["constant", *FEATURES], betas[max(betas)].round(4).tolist()))
    del train, rows, wrong
    # Relative prices
    train = collect(data, train_countries, relative=True)
    rows = collect(data, countries, relative=True)
    guesses, _ = frozen_guesses({**choice, "season_trend": False}, train, rows, months)
    tables = monthly(rows, losses(rows, guesses), scored(rows, months))
    out["relative"] = {n: world(tables["today"], t) for n, t in tables.items() if n != "today"}
    out["relative_counts"] = verdicts(tables["today"], tables[method], countries)["verdict"].value_counts().to_dict()
    by_country["relative_gain"] = gain(tables["today"], tables[method])
    del train, rows
    out["ahead"] = {}
    for ahead in range(1, 7):
        train, rows = collect(data, train_countries, ahead=ahead), collect(data, countries, ahead=ahead)
        guesses, _ = frozen_guesses(choice, train, rows, months, ahead)
        tables = monthly(rows, losses(rows, guesses), scored(rows, months))
        out["ahead"][ahead] = {n: world(tables["today"], tables[n], draws=500) for n in ("seasonal", "pooled")}
    return out, by_country


GROUPS = {
    "usual season": ["season", "season_still"],
    "recent moves of the food and of all foods": ["food_1", "food_3", "all_3", "all_12"],
    "recent moves of the market itself": ["own_1", "own_3", "own_12", "own_3_still"],
    "distance from other markets and from the past year": ["gap", "level"],
    "exchange rate": ["rate_3"],
}


def explore(data, choice, countries, wholesale):
    """Extra looks at the test half, chosen after its result was known."""
    series, months = data[0], data[1]
    train, rows = collect(data, choice["develop"]), collect(data, countries)
    guesses, _ = frozen_guesses(choice, train, rows, months)
    keep = scored(rows, months)
    loss = losses(rows, guesses)
    out = {}
    move, guess = np.exp(rows["y"][keep]) - 1, np.exp(guesses["pooled"][keep]) - 1
    jump = move >= 0.0999999
    out["warnings"] = {
        str(cut): {"warnings": int((guess >= cut).sum()), "right": int((jump & (guess >= cut)).sum())}
        for cut in (0.10, 0.05)}
    out["warnings"].update(forecasts=int(len(jump)), jumps=int(jump.sum()))
    cuts, local = choice["cuts"], series["commodity"].map(is_local).to_numpy()[rows["i"]]
    count = (local.astype(int) + (rows["swing"] > cuts["swing"]) + (rows["still"] <= cuts["still"]))
    known = keep & np.isfinite(rows["swing"]) & np.isfinite(rows["still"])
    out["local, seasonal and moving"] = {}
    for n in range(4):
        t = monthly(rows, loss, known & (count == n))
        ok = np.isfinite(t["today"]).sum(axis=1) >= 24
        out["local, seasonal and moving"][str(n)] = {
            **world(t["today"][ok], t["pooled"][ok]), "countries": int(ok.sum()),
            "share of forecasts": float((count[known] == n).mean())}
    out["periods"] = {}
    for name, side in {"2012 to 2019": rows["t"] < months.index("2020-01"),
                       "2020 to 2026": rows["t"] >= months.index("2020-01")}.items():
        t = monthly(rows, loss, keep & side)
        ok = np.isfinite(t["today"]).sum(axis=1) >= 24
        each = gain(t["today"][ok], t["pooled"][ok])
        out["periods"][name] = {**world(t["today"][ok], t["pooled"][ok]), "countries": int(ok.sum()),
                                "median": float(np.median(each)), "above zero": int((each > 0).sum())}
    out["without"] = {}
    for name, names in GROUPS.items():
        a, b = ({**r, **{n: np.zeros(len(r["t"])) for n in names}} for r in (train, rows))
        guess, _ = pooled(a, b, months, choice["absolute"])
        t = monthly(rows, losses(rows, {"today": guesses["today"], "less": guess}), keep)
        out["without"][name] = world(t["today"], t["less"])
    names = [c for c in countries if (wholesale[0]["iso3"] == c).any()]
    rows = collect(wholesale, names)
    z = months.index(FIRST)
    names = [c for n, c in enumerate(names) if len(np.unique(rows["t"][(rows["c"] == n) & (rows["t"] >= z)])) >= 24]
    rows = collect(wholesale, names)
    guesses, _ = frozen_guesses(choice, train, rows, months)
    t = monthly(rows, losses(rows, guesses), scored(rows, months))
    out["wholesale"] = {**world(t["today"], t["pooled"]), "countries": names}
    return out


def label(row):
    return (f"{row.iso3} | {row.market} | {row.commodity} | {row.unit} | {row.currency}"
            f" | {row.pricetype} | {row.market_id}-{row.commodity_id}")


def forecast(data, choice, countries, targets, oldest, markets=5):
    """Forecast each target month from the latest price of each series.

    The model learns from all countries. At most `markets` markets per food and country are
    kept: those with the most monthly prices. Returns (forecasts, prices they start from).
    """
    series, months, x, _, _ = data
    ahead_of = pd.period_range(months[0], targets[-1], freq="M").astype(str).tolist()
    seen = np.isfinite(x)
    latest = np.where(seen.any(axis=1), x.shape[1] - 1 - np.argmax(seen[:, ::-1], axis=1), -1)
    first = months.index(oldest)
    size = pd.Series(seen.sum(axis=1), index=series.index)
    unclear = {iso3 for iso3, _, month, _ in data[4] if month >= months[-12]}  # new unit this year
    fresh = series[(latest >= first) & series["iso3"].isin(set(countries) - unclear)]
    rank = size[fresh.index].groupby([fresh["iso3"], fresh["commodity_id"]]).rank(ascending=False, method="first")
    chosen = set(fresh.index[rank <= markets])
    forecasts, known = [], {}
    names = {i: label(series.loc[i]) for i in chosen}
    for ahead in range(1, ahead_of.index(targets[-1]) - first + 1):
        train = collect(data, countries, ahead=ahead)
        rows = collect(data, countries, ahead=ahead, live=first)
        keep = np.array([i in chosen and latest[i] == t and t + ahead < len(ahead_of) and
                         ahead_of[t + ahead] in targets for i, t in zip(rows["i"], rows["t"])], bool)
        rows = only(rows, keep)
        if choice["method"] == "pooled":
            use = train["t"] >= months.index(TRAIN)
            train = only(train, use)
            beta = fit(matrix(train), train["y"], weights(train["c"], train["t"], train["food"]), choice["absolute"])
            change = predict(beta, matrix(rows))
        else:
            change = season_guess(rows, choice["season_trend"], choice["season_k"])
        for i, t, move in zip(rows["i"], rows["t"], change):
            month, today = ahead_of[t + ahead], float(np.exp(x[i, t]))
            forecasts.append((month, names[i], today * float(np.exp(move)), float(np.exp(move)) >= 1.1))
            known[names[i], months[t]] = today
            year_ago = t + ahead - 12
            if np.isfinite(x[i, year_ago]):
                known[names[i], months[year_ago]] = float(np.exp(x[i, year_ago]))
    return sorted(forecasts, key=lambda r: (r[1], r[0])), sorted((n, m, p) for (n, m), p in known.items())


def outcomes(rows, products, base, targets, published):
    """Known prices plus the target months found in newer price files, dated `published`."""
    rows = rows[rows["month"].isin(targets)]
    rows = rows.assign(product=[label(r) for r in rows.itertuples()])
    rows = rows[rows["product"].isin(products)].sort_values(["product", "month"])
    new = pd.DataFrame({"product": rows["product"], "month": rows["month"],
                        "published": published, "price": rows["price"].astype(str)})
    return pd.concat([base, new], ignore_index=True)


FORECAST = Path("forecasts/world-2027/forecasts.csv")
KNOWN = Path("forecasts/world-2027/known-prices.csv")
TARGETS = ["2027-01", "2027-02", "2027-03"]
CHOICE, RESULT = Path("docs/world-staples-method.json"), Path("docs/world-staples-results.json")
EXTRA = Path("docs/world-staples-extra.json")
TABLE = Path("docs/world-staples-countries.csv")


def save(path, value):
    def short(v):
        if isinstance(v, dict):
            return {str(k): short(w) for k, w in v.items()}
        return round(v, 4) if isinstance(v, float) else v

    path.write_text(json.dumps(short(value), indent=1) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["split", "develop", "test", "explore", "forecast", "known"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--day", help="date to write in the file, such as 2026-12-30")
    parser.add_argument("--output", type=Path, default=Path("prices/world-2027.csv"))
    args = parser.parse_args(argv)
    if args.command in ("forecast", "known") and not re.fullmatch(r"\d{4}-\d\d-\d\d", args.day or ""):
        parser.error("give the date with --day, such as 2026-12-30")
    if args.command == "known":
        base = pd.read_csv(KNOWN, dtype=str, keep_default_na=False)
        table = outcomes(read(args.folder, int(TARGETS[0][:4])), set(base["product"]), base, TARGETS, args.day)
        table.to_csv(args.output, index=False, lineterminator="\n")
        print(f"{args.output}: {len(table) - len(base)} new prices for {', '.join(TARGETS)}")
        return
    data = pd.read_pickle(args.folder / "panel.pkl")
    first, second = split(qualify(data))
    if args.command == "split":
        print("Development:", len(first), " ".join(first))
        print("Test:", len(second), " ".join(second))
    elif args.command == "develop":
        choice = develop(data, first)
        save(CHOICE, choice)
        print(CHOICE.read_text())
    elif args.command == "test":
        choice = json.loads(CHOICE.read_text())
        result, by_country = test(data, choice, second, choice["develop"])
        save(RESULT, result)
        by_country.round(2).to_csv(TABLE, index=False, lineterminator="\n")
        print(RESULT.read_text())
    elif args.command == "explore":
        rows = choose(read(args.folder), ("Wholesale",))
        save(EXTRA, explore(data, json.loads(CHOICE.read_text()), second, table_of(rows)))
        print(EXTRA.read_text())
    else:
        choice = json.loads(CHOICE.read_text())
        rows, known = forecast(data, choice, sorted(first + second), TARGETS, "2026-09")
        FORECAST.parent.mkdir(parents=True, exist_ok=True)
        table = pd.DataFrame(rows, columns=["month", "product", "price", "warning"])
        table.insert(0, "made", args.day)
        table["price"] = [f"{p:.5g}" if p < 99999 else f"{p:.0f}" for p in table["price"]]
        table["warning"] = np.where(table["warning"], "yes", "no")
        table.to_csv(FORECAST, index=False, lineterminator="\n")
        table = pd.DataFrame(known, columns=["product", "month", "price"])
        table.insert(2, "published", args.day)
        table["price"] = [f"{p:.6g}" if p < 999999 else f"{p:.0f}" for p in table["price"]]
        table.to_csv(KNOWN, index=False, lineterminator="\n")
        print(f"{len(rows)} forecasts for {len({r[1] for r in rows})} series")


if __name__ == "__main__":
    main()

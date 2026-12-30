"""Warn of food price jumps 90 days ahead in many countries, and keep score.

develop   try every candidate on the development years and save the scores
choose    pick the method from those scores
test      score the chosen method on the final years, once, with the tests meant to break it
forecast  write the dated forecasts for the places with new prices
score     compare forecasts on record with the prices published since

Run world_prices.py and world_inputs.py first. Needs numpy, pandas and scikit-learn.
The rules are in docs/world-warnings-plan.md and the results in docs/world-warnings.md.
"""

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from world_inputs import DRIVERS, JUMPS, PRICE_FEATURES  # noqa: E402
from world_prices import FOLDER  # noqa: E402

SEED = 20261230
DEV = ("2016-01", "2022-12")
FINAL = ("2023-01", "2099-12")
MOST = 4  # markets per food, country and month that a model learns from
CAP = np.log(2.7)
QUANTILES = (0.05, 0.25, 0.75, 0.95)
LEAST_MONTHS = 24
MOMENTUM = ["own_1", "own_3", "food_3", "all_3"]
RATES = [name for name in PRICE_FEATURES if name.startswith(("usual", "same"))]
CANDIDATES = {  # name: (kind, features)
    "season": ("rate", ["same"]),
    "momentum": ("line", ["usual_10", "usual_25", *MOMENTUM]),
    "trend gap": ("line", ["usual_10", "usual_25", "alps"]),
    "equation, prices": ("line", PRICE_FEATURES),
    "equation, all": ("line", PRICE_FEATURES + DRIVERS),
    "trees, prices": ("trees", PRICE_FEATURES),
    "trees, all": ("trees", PRICE_FEATURES + DRIVERS),
}
RESULTS = Path("docs/world-warnings-results")


# --- Rows -------------------------------------------------------------------


class Data:
    """The rows of world_inputs.py with the few extra columns every step needs."""

    def __init__(self, folder=FOLDER, real=False):
        saved = pd.read_pickle(folder / "rows.pkl")
        self.rows, self.countries = saved["rows"], saved["countries"]
        self.months, self.series, self.x = saved["months"], saved["series"], saved["x"]
        r = self.rows
        self.real = real
        if real:
            r = {**r, "y": r["real"], **{f"usual_{k}{end}": r[f"usual_real_{k}{end}"]
                 for k in JUMPS for end in ("", "_recent")}, **{f"same_{k}": r[f"same_real_{k}"] for k in JUMPS}}
            self.rows = r
        self.y = r["y"].astype(float)
        self.c, self.t = r["c"].astype(int), r["t"].astype(int)
        self.wait = self.countries["wait"].to_numpy()[self.c]
        self.end = self.t + self.wait + 3  # the target month
        year = np.array([int(m[:4]) for m in self.months] + [int(self.months[-1][:4]) + 1] * 12)
        self.year = year[self.t + self.wait]  # the year the forecast is made in
        self.known = np.isfinite(self.y)
        self.slow = 0  # extra months before an outcome is published
        self.weight = weights(self.c, self.t, r["food"])

    def position(self, month):
        return self.months.index(month) if month in self.months else len(self.months)

    def between(self, span):
        first, last = self.position(span[0]), self.position(span[1])
        return self.known & (self.end >= first) & (self.end <= last)


def group_ids(*keys):
    out = np.zeros(len(keys[0]), np.int64)
    for key in keys:
        out = out * (int(key.max()) + 1) + key
    return np.unique(out, return_inverse=True)[1]


def weights(c, t, food):
    """Foods weigh the same within a country and month. Each country and month adds up to one."""
    cell = group_ids(c, t, food)
    size = np.bincount(cell)
    first = np.unique(cell, return_index=True)[1]
    month = group_ids(c, t)
    foods = np.bincount(month[first])
    return 1.0 / (size[cell] * foods[month])


def sample(data, keep, rng):
    """At most MOST markets of a food in one country and month, with weights to match."""
    at = np.flatnonzero(keep)
    at = at[rng.permutation(len(at))]
    cell = pd.Series(group_ids(data.c[at], data.t[at], data.rows["food"][at]))
    at = np.sort(at[(cell.groupby(cell).cumcount() < MOST).to_numpy()])
    return at, weights(data.c[at], data.t[at], data.rows["food"][at])


# --- Models -----------------------------------------------------------------


def logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def table(data, at, features, line):
    values = np.column_stack([data.rows[name][at] for name in features]).astype(np.float32)
    if not line:
        return values
    for k, name in enumerate(features):
        if name in RATES:
            values[:, k] = logit(values[:, k])
    return values


class Line:
    """Logistic or least absolute error equation, with light shrinkage and clipped inputs."""

    def __init__(self, chance):
        self.chance = chance

    def ready(self, z):
        z = np.clip((z - self.mean) / self.scale, -4, 4)
        return np.column_stack([np.ones(len(z)), np.nan_to_num(z)])

    def fit(self, z, y, w):
        self.mean, self.scale = np.nanmean(z, axis=0), np.nanstd(z, axis=0) + 1e-6
        z, w = self.ready(z), w / w.sum()
        ridge = np.eye(z.shape[1]) * 1e-4
        ridge[0, 0] = 0
        beta = np.zeros(z.shape[1])
        if self.chance:
            for _ in range(15):
                p = 1 / (1 + np.exp(-(z @ beta)))
                step = np.linalg.solve((z.T * (w * p * (1 - p))) @ z + ridge, z.T @ (w * (y - p)) - ridge @ beta)
                beta += step
                if np.abs(step).max() < 1e-6:
                    break
        else:
            now = w
            y = np.clip(y, -CAP, CAP)
            for _ in range(15):
                beta = np.linalg.solve((z.T * now) @ z + ridge * now.sum(), (z.T * now) @ y)
                now = w / np.maximum(np.abs(y - z @ beta), 0.01)
        self.beta = beta
        return self

    def predict(self, z):
        out = self.ready(z) @ self.beta
        return 1 / (1 + np.exp(-out)) if self.chance else out


class Trees:
    """Boosted trees with settings fixed in advance."""

    def __init__(self, chance, quantile=0.5):
        from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
        same = dict(max_iter=120, learning_rate=0.06, max_leaf_nodes=15, min_samples_leaf=200,
                    l2_regularization=1.0, early_stopping=False, random_state=SEED)
        self.chance = chance
        self.model = (HistGradientBoostingClassifier(**same) if chance else
                      HistGradientBoostingRegressor(loss="quantile", quantile=quantile, **same))

    def fit(self, z, y, w):
        self.model.fit(z, y if self.chance else np.clip(y, -CAP, CAP), w / w.mean())
        return self

    def predict(self, z):
        return self.model.predict_proba(z)[:, 1] if self.chance else self.model.predict(z)


def rolling(data, target, name, span, learn=None, leave_out=None, quantile=0.5):
    """Forecast every row of a span, refitting at the start of each year on known outcomes.

    `target` is "10" or "25" for the chance of that jump, or "middle" for the price change.
    `learn` replaces the outcomes a model learns from. `leave_out` gives each row a fold, and
    no model sees the rows of the fold it forecasts.
    """
    kind, features = CANDIDATES[name]
    if span == "new":
        rows = data.end == len(data.months) + 2
        years = [int(data.months[-1][:4]) + 1]  # learn from everything known today
    else:
        rows = data.between(span)
        years = np.unique(data.year[rows])
    out = np.full(len(data.y), np.nan)
    chance = target in JUMPS
    if kind == "rate":
        out[rows] = data.rows[f"same_{target}"][rows] if chance else season(data)[rows]
        return out
    y = data.y if learn is None else learn
    goal = (y >= JUMPS[target]).astype(float) if chance else y
    folds = np.zeros(len(y), int) if leave_out is None else leave_out
    for year in years:
        today = data.position(f"{year}-01")
        seen = np.isfinite(y) & (data.end + data.wait + data.slow <= today)  # published by that January
        for fold in np.unique(folds[rows]):
            new = rows & (data.year == year if span != "new" else True) & (folds == fold)
            if not new.any():
                continue
            rng = np.random.default_rng([SEED, int(year), int(fold)])
            at, w = sample(data, seen & (folds != fold) if leave_out is not None else seen, rng)
            model = Line(chance) if kind == "line" else Trees(chance, quantile)
            line = kind == "line"
            model.fit(table(data, at, features, line), goal[at], w)
            out[new] = model.predict(table(data, np.flatnonzero(new), features, line))
    return out


def season(data):
    r = data.rows
    years = np.nan_to_num(r["years"])
    return np.nan_to_num((r["season"] + r["trend"]) * years / (years + 3)).astype(float)


# --- Scores -----------------------------------------------------------------


def monthly(data, keep, *losses):
    """Weighted mean loss as tables of (country, target month). Under 3 prices there is no score."""
    keep = keep & np.logical_and.reduce([np.isfinite(v) for v in losses])
    c, end = data.c[keep], data.end[keep]
    w = weights(c, end, data.rows["food"][keep])
    shape = len(data.countries), len(data.months)
    cell = c * shape[1] + end
    count = np.bincount(cell, minlength=shape[0] * shape[1])
    out = []
    for value in losses:
        total = np.bincount(cell, w * value[keep], len(count))
        out.append(np.where(count >= 3, total, np.nan).reshape(shape))
    return out


def gain(base, other, axis=-1):
    """Share of the base loss that disappears, in percent."""
    ok = np.isfinite(base) & np.isfinite(other)
    a, b = np.where(ok, base, 0).sum(axis), np.where(ok, other, 0).sum(axis)
    return 100 * (1 - b / np.where(a > 0, a, np.nan))


def scored(base):
    """Countries with enough months for a verdict."""
    return np.isfinite(base).sum(axis=1) >= LEAST_MONTHS


def circle(size, length, draws, rng):
    count = int(np.ceil(size / length))
    start = rng.integers(0, size, (draws, count, 1))
    return ((start + np.arange(length)) % size).reshape(draws, -1)[:, :size]


def world(base, other, length=12, draws=2000):
    """Mean gain over countries, with a 90% interval over countries and calendar blocks."""
    who = scored(base)
    base, other = base[who], other[who]
    used = np.flatnonzero(np.isfinite(base).any(axis=0))
    base, other = base[:, used[0]:used[-1] + 1], other[:, used[0]:used[-1] + 1]
    rng = np.random.default_rng(SEED)
    results, pooled = [], []
    for when in circle(base.shape[1], length, draws, rng):
        pick = rng.integers(0, len(base), len(base))
        a, b = base[pick][:, when], other[pick][:, when]
        results.append(np.nanmean(gain(a, b)))
        pooled.append(together(a, b))
    low, high = np.nanpercentile(results, [5, 95])
    each = gain(base, other)
    return {"gain": float(np.nanmean(each)), "low": float(low), "high": float(high),
            "median": float(np.nanmedian(each)), "countries": int(len(each)), "above zero": int((each > 0).sum()),
            "together": float(together(base, other)), "together range": np.nanpercentile(pooled, [5, 95]).tolist()}


def together(base, other):
    """Gain on the average error of all countries. A country with almost no jumps cannot swing it."""
    ok = np.isfinite(base) & np.isfinite(other)
    count = np.maximum(ok.sum(1), 1)
    return 100 * (1 - (np.where(ok, other, 0).sum(1) / count).sum() / (np.where(ok, base, 0).sum(1) / count).sum())


def verdicts(names, base, other, before=None, length=6, draws=2000, rate=0.10):
    """Gain, 90% interval and verdict for each country."""
    rng = np.random.default_rng(SEED)
    table = []
    for k, name in enumerate(names):
        ok = np.isfinite(base[k]) & np.isfinite(other[k])
        a, b = base[k][ok], other[k][ok]
        row = {"iso3": name, "months": len(a), "gain": float(gain(a, b)) if len(a) else np.nan,
               "low": np.nan, "high": np.nan, "p": np.nan, "before": np.nan if before is None else before[k]}
        if len(a) >= LEAST_MONTHS:
            at = circle(len(a), length, draws, rng)
            error = np.std(gain(a[at], b[at])) + 1e-9
            free = int(np.ceil(len(a) / length)) - 1
            t = np.random.default_rng(SEED).standard_t(free, 200_000)
            edge = np.quantile(t, 0.95) * error
            row.update(low=row["gain"] - edge, high=row["gain"] + edge,
                       p=float(np.mean(np.abs(t) >= abs(row["gain"]) / error)))
        table.append(row)
    table = pd.DataFrame(table)
    tested = table["p"].dropna().sort_values().to_numpy()
    fine = tested[tested <= rate * np.arange(1, len(tested) + 1) / max(len(tested), 1)]
    passed = table["p"] <= (fine.max() if len(fine) else -1)
    good = passed & (table["gain"] > 0) & ((table["before"] > 0) if before is not None else True)
    table["verdict"] = np.select(
        [table["p"].isna(), good, passed & (table["gain"] < 0)], ["not tested", "works", "worse"], "not shown")
    return table


def brier(p, happened):
    return (p - happened) ** 2


def pinball(q, y, tau):
    miss = np.clip(y, -CAP, CAP) - q
    return np.maximum(tau * miss, (tau - 1) * miss)


def simple_ranges(data, tau, span):
    """Quantiles of past changes, in units of each food's usual change, refitted every year."""
    size = np.clip(np.nan_to_num(data.rows["size"], nan=0.1), 0.01, None).astype(float)
    ratio, out = data.y / size, np.full(len(data.y), np.nan)
    if span == "new":
        rows, years = data.end == len(data.months) + 2, [int(data.months[-1][:4]) + 1]
    else:
        rows = data.between(span)
        years = np.unique(data.year[rows])
    for year in years:
        seen = np.flatnonzero(data.known & (data.end + data.wait <= data.position(f"{year}-01")))
        order = seen[np.argsort(ratio[seen])]
        share = np.cumsum(data.weight[order]) / data.weight[order].sum()
        new = rows & ((data.year == year) | (span == "new"))
        out[new] = size[new] * ratio[order][np.searchsorted(share, tau)]
    return out


# --- Development ------------------------------------------------------------


def compare(data, span, target, name, forecast):
    """World gain of one forecast against each simple guess."""
    keep = data.between(span)
    if target == "middle":
        y = np.clip(data.y, -CAP, CAP)
        base, other = monthly(data, keep, np.abs(y), np.abs(y - np.clip(forecast, -CAP, CAP)))
        return {"no change": world(base, other)}
    happened = (data.y >= JUMPS[target]).astype(float)
    out = {}
    for end in ("", "_recent"):
        base, other = monthly(data, keep, brier(data.rows[f"usual_{target}{end}"], happened), brier(forecast, happened))
        out["usual rate" + end.replace("_", ", ")] = world(base, other)
    return out


def store(folder, key):
    return folder / "forecasts" / (key.replace(",", "").replace(" ", "-") + ".npy")


def cached(folder, key, make):
    path = store(folder, key)
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        np.save(path, make().astype(np.float32))
    return np.load(path).astype(float)


def develop(data, folder, only=None):
    path = folder / "development.json"
    scores = json.loads(path.read_text()) if path.exists() else {}
    for name in CANDIDATES:
        for target in ("10", "25", "middle"):
            key = f"dev {target} {name}"
            if key in scores or (only and only not in key):
                continue
            guess = cached(folder, key, lambda: rolling(data, target, name, DEV))
            scores[key] = compare(data, DEV, target, name, guess)
            path.write_text(json.dumps(scores, indent=1))
            show(key, scores[key])
    if not only:
        year_ago = (data.rows["last_year"] - data.rows["own_12"]).astype(float)
        scores["dev middle last year"] = compare(data, DEV, "middle", "", year_ago)
        for target in ("10", "25"):
            scores[f"dev {target} usual rate"] = compare(data, DEV, target, "", data.rows[f"usual_{target}"].astype(float))
        path.write_text(json.dumps(scores, indent=1))
        for key in ("dev middle last year", "dev 10 usual rate", "dev 25 usual rate"):
            show(key, scores[key])


def show(key, found):
    for against, s in found.items():
        print(f"{key:32} vs {against:20} {s['gain']:6.1f}% [{s['low']:.1f}, {s['high']:.1f}] "
              f"median {s['median']:.1f}, {s['above zero']} of {s['countries']} countries, "
              f"together {s['together']:.1f}% [{s['together range'][0]:.1f}, {s['together range'][1]:.1f}]", flush=True)


def main(argv=None):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["develop"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--only", help="part of a candidate's name")
    args = parser.parse_args(argv)
    if args.command == "develop":
        develop(Data(args.folder), args.folder, args.only)


if __name__ == "__main__":
    main()

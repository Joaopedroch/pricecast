"""Estimate today's food price first, then warn of rises that are still to come.

build     add the inputs of this study to prices/world/rows.pkl and save prices/world/current.pkl
fit       train one method, or all of them, on the years up to 2022 (`--span final` for the later years)
choose    pick the methods from the scores of 2016 to 2022 and save the choice

tools/world_current_test.py scores the chosen methods on the final years and tries to break them.
Run world_prices.py and world_inputs.py first. The rules are in docs/current-price-plan.md.
"""

import argparse
import copy
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_inputs as wi  # noqa: E402
import world_warnings as w  # noqa: E402
from world_inputs import DRIVERS, JUMPS, PRICE_FEATURES, lag, mean_rows, median_rows, past, shrink, steps  # noqa: E402
from world_prices import FOLDER  # noqa: E402

RESULTS = Path("docs/current-price-results")
RISE = JUMPS["10"]
AHEAD = 3
FIRST = "2010-01"  # first month forecast, so that later models can learn from honest estimates
FAR = 1000.0  # kilometres at which the weight of another country falls to a third
SAME = PRICE_FEATURES + DRIVERS  # the inputs of the current system
FRESH = ["usual3_10", "usual3_10_recent", "same3_10", "season_gap", "season_next", "world_since", "near_since", "near_3"]
ESTIMATE = ["now_middle", "now_up", "now_down"]
AT_NOW = ["own_3_now", "own_6_now", "own_12_now", "level_now", "food_3_now", "gap_now", "all_3", "all_12", "last_year",
          "still", "size", "own_size", "years", "markets", "cereal", "oils", "rate_3", "rate_12", *DRIVERS,
          "usual3_10", "usual3_10_recent", "same3_10", "season_next", "near_3"]
GUESSES = {  # estimates of the current price: (kind, inputs)
    "usual move": ("rate", ["season_gap"]),
    "equation": ("line", SAME),
    "trees": ("trees", SAME),
    "trees, extra inputs": ("trees", SAME + FRESH),
}
RETRAINED = {"retrained": SAME, "retrained, extra inputs": SAME + FRESH}
METHODS = ("estimate added", "estimate in place")


# --- Inputs -------------------------------------------------------------------


def from_season(x, start, length, spread=0):
    """Sum and count over earlier years of x, for moves that began `start` months after this one.

    x[t] is the move that begins at t and lasts `length` months. Only moves that had ended by
    this month are used.
    """
    total, count = np.zeros_like(x), np.zeros_like(x)
    for year in range(1, x.shape[-1] // 12 + 2):
        for near in range(-spread, spread + 1):
            back = 12 * year - near - start
            if back >= length:
                value = lag(x, back)
                total += np.nan_to_num(value)
                count += np.isfinite(value)
    return total, count


def by_food(values, foods, how=median_rows):
    return np.array([how(values[foods == f]) for f in np.unique(foods)])


def distances(names, places):
    """Kilometres between the middles of the markets of each pair of countries."""
    at = np.radians(np.array([places.get(name, [np.nan, np.nan]) for name in names], float))
    lon, lat = at[:, 0], at[:, 1]
    half = np.sin((lat[:, None] - lat) / 2) ** 2 + np.cos(lat[:, None]) * np.cos(lat) * np.sin((lon[:, None] - lon) / 2) ** 2
    return 2 * 6371 * np.arcsin(np.sqrt(np.clip(half, 0, 1)))


def neighbours(index, seen, waits, weight, c):
    """Moves of nearby countries that were public in the forecast month of country c.

    `index` and `seen` hold (country, food group, month): the price level and whether that month has
    prices. Returns the move since the latest month of c, from countries that publish sooner, and
    the latest three-month move of all of them.
    """
    groups, size = index.shape[1:]
    since, latest = [np.zeros((groups, size)), np.zeros((groups, size))], [np.zeros((groups, size)), np.zeros((groups, size))]
    for o in range(len(index)):
        if o == c or not weight[c, o] > 0:
            continue
        ahead = waits[c] - waits[o]  # months by which the other country is fresher
        now = lag(index[o], -ahead)
        there = lag(seen[o], -ahead) > 0
        moves = [(latest, now - lag(index[o], 3 - ahead))]
        if ahead > 0:
            moves.append((since, now - index[o]))
        for (total, count), move in moves:
            good = there & np.isfinite(move)
            total += np.where(good, move, 0) * weight[c, o]
            count += good * weight[c, o]
    return tuple(np.where(count > 0, total / np.where(count > 0, count, 1), np.nan) for total, count in (since, latest))


def extra(x, series, countries, months, world, places):
    """The extra inputs, as tables of (series, months) where the month is the latest published one."""
    names, waits = list(countries["iso3"]), countries["wait"].to_numpy()
    at = [np.flatnonzero(series["iso3"] == name) for name in names]
    size = x.shape[1]
    out = {name: np.full_like(x, np.nan) for name in FRESH}
    groups = sorted(series["category"].unique())
    index, seen = np.zeros((len(names), len(groups), size)), np.zeros((len(names), len(groups), size))
    ended, begun, each = [], [], []
    for c, rows in enumerate(at):
        foods = series["commodity_id"].to_numpy()[rows]
        step = steps(x[rows])
        for g, group in enumerate(groups):
            mine = (series["category"].to_numpy()[rows] == group)
            if mine.any():
                middle = median_rows(by_food(step[mine], foods[mine]))
                index[c, g], seen[c, g] = np.cumsum(np.nan_to_num(middle)), np.isfinite(middle)
        move = lag(x[rows], -AHEAD) - x[rows]
        begun.append(by_food(np.where(np.isfinite(move), move >= RISE, np.nan), foods, mean_rows))
        ended.append(lag(begun[c], AHEAD))
        each.append(mean_rows(ended[c]))
    # What other countries had published in the same month, whatever their own delay.
    public = mean_rows(np.array([lag(v, wait) for v, wait in zip(each, waits)]))
    far = distances(names, places)
    weight = np.nan_to_num(np.exp(-far / FAR))
    own = {}
    for c, rows in enumerate(at):
        wait = int(waits[c])
        info = series.iloc[rows]
        foods = info["commodity_id"].to_numpy()
        place = np.unique(foods, return_inverse=True)[1]
        for name, window in (("usual3_10", None), ("usual3_10_recent", 36)):
            total, count = past(public, window)
            everywhere = lag(np.where(count >= 1, total / np.maximum(count, 1), 0.2), -wait)
            here = shrink(*past(each[c], window), everywhere)
            own[name] = shrink(*past(ended[c], window), here)
            out[name][rows] = own[name][place]
        total, count = from_season(begun[c], wait, AHEAD, spread=1)
        out["same3_10"][rows] = shrink(total / 3, count / 3, own["usual3_10"])[place]
        for name, start, length in (("season_gap", 0, wait), ("season_next", wait, AHEAD)):
            move = by_food(lag(x[rows], -length) - x[rows], foods)
            total, count = from_season(move, start, length)
            out[name][rows] = (total / (count + 3))[place] if length else 0.0
        labels = info["commodity"].str.lower()
        goods = np.array([np.mean([world[k] for k in next(k for p, k in wi.WORLD if wi.re.search(p, n))], axis=0) for n in labels])
        out["world_since"][rows] = lag(goods, 1 - wait) - goods if wait else 0.0
        since, latest = neighbours(index, seen, waits, weight, c)
        group = np.array([groups.index(k) for k in info["category"]])
        out["near_since"][rows], out["near_3"][rows] = since[group], latest[group]
    return out


def build(folder=FOLDER):
    data = w.Data(folder)
    world = wi.read_pink(folder / "pink-sheet.xlsx", data.months)
    places = json.loads((w.RESULTS / "centres.json").read_text())
    found = extra(data.x, data.series, data.countries, data.months, world, places)
    i, t = data.rows["i"], data.t
    pd.to_pickle({name: value[i, t].astype(np.float32) for name, value in found.items()}, folder / "current.pkl")


# --- Rows ---------------------------------------------------------------------


class Current(w.Data):
    """The rows of the current system, with the new target and the move since the latest price."""

    def __init__(self, folder=FOLDER):
        super().__init__(folder)
        self.folder = folder
        self.rows = {**self.rows, **pd.read_pickle(folder / "current.pkl")}
        self.now = self.t + self.wait  # the forecast month
        self.gap = self.price(self.now) - self.price(self.t)  # move since the latest month, not known in time
        self.old = self.y  # rise counted from the latest published price
        self.later = self.price(self.end) - self.price(self.now)  # the target
        self.risen = np.where(np.isfinite(self.later), self.later >= RISE, np.nan)

    def price(self, month):
        out = np.full(len(self.t), np.nan)
        inside = month < len(self.months)
        out[inside] = self.x[self.rows["i"][inside], month[inside]]
        return out

    def view(self, base="usual3_10"):
        """The same rows for the scoring code of the current system, with the new target."""
        out = copy.copy(self)
        out.y, out.known = self.later, np.isfinite(self.later)
        out.rows = {**self.rows, "usual_10": self.rows[base]}
        return out

    def new(self):
        return (self.now == len(self.months) - 1) & self.countries["live"].to_numpy()[self.c]

    def span(self, name, month):
        """Rows whose `month` lies in the years up to 2022, in the final years, or that start today."""
        if name == "new":
            return self.new()
        first, last = (FIRST, w.DEV[1]) if name == "dev" else (w.FINAL[0], w.FINAL[1])
        return (month >= self.position(first)) & (month <= self.position(last)) & (month < len(self.months))

    def load(self, key):
        """A saved forecast for every row, from the earlier and the final years together."""
        out = np.full(len(self.t), np.nan)
        for part in ("dev", "final", "new"):
            path = w.store(self.folder, f"now {part} {key}")
            if path.exists():
                value = np.load(path).astype(float)
                out = np.where(np.isfinite(value), value, out)
        return out


# --- Models -------------------------------------------------------------------


def refit(data, y, month, rows, inputs, kind, chance=True, given=None, folds=None):
    """Forecast `rows`, refitting each January on the outcomes `y` published by then.

    `month` is the month each outcome belongs to. It is published after the delay of its country.
    `given` replaces some inputs when forecasting. `folds` keeps whole groups of rows apart.
    """
    out = np.full(len(y), np.nan)
    published = month + data.wait
    new = data.new() & rows
    folds = np.zeros(len(y), int) if folds is None else folds
    given = data if given is None else given
    for year in [*np.unique(data.year[rows & ~new]), *(["new"] if new.any() else [])]:
        today = len(data.months) if year == "new" else data.position(f"{year}-01")
        mine = new if year == "new" else rows & ~new & (data.year == year)
        seen = np.isfinite(y) & (published <= today)
        for fold in np.unique(folds[mine]):
            ask = np.flatnonzero(mine & (folds == fold))
            learn = seen & (folds != fold) if folds.any() else seen
            if not learn.any():
                continue  # nothing published yet
            seed = int(data.months[-1][:4]) + 1 if year == "new" else int(year)
            at, weight = w.sample(data, learn, np.random.default_rng([w.SEED, seed, int(fold)]))
            model = w.Line(chance) if kind == "line" else w.Trees(chance)
            line = kind == "line"
            model.fit(w.table(data, at, inputs, line), y[at], weight)
            out[ask] = model.predict(w.table(given, ask, inputs, line))
    return out


def fit_guess(data, name, span, what="middle", folds=None):
    """The move since the latest month: its middle, or the chance that it is 10% up or down."""
    kind, inputs = GUESSES[name]
    late = data.wait > 0
    rows = data.span(span, data.now) & late
    if kind == "rate":
        out = np.where(rows, data.rows[inputs[0]].astype(float), np.nan)
    else:
        y = {"middle": data.gap, "up": (data.gap >= RISE).astype(float), "down": (data.gap <= -RISE).astype(float)}[what]
        y = np.where(late & np.isfinite(data.gap), y, np.nan)
        out = refit(data, y, data.now, rows, inputs, kind, chance=what != "middle", folds=folds)
    return np.where(data.span(span, data.now) & ~late, 0.0, out)  # nothing to estimate without a delay


def with_estimate(data, estimate):
    """Add the estimate to the inputs."""
    out = copy.copy(data)
    out.rows = {**data.rows, **{name: value.astype(np.float32) for name, value in estimate.items()}}
    return out


def in_place(data, move):
    """The inputs as they look in the forecast month, when the price has moved by `move` since the latest one."""
    r, i = data.rows, data.rows["i"]
    out = copy.copy(data)
    level = data.price(data.t) + move
    def back(k):  # k months before the forecast month, never after the latest month
        month = data.now - k
        ok = (month >= 0) & (month <= data.t)
        value = np.full(len(i), np.nan)
        value[ok] = data.x[i[ok], month[ok]]
        return level - value
    frame = pd.DataFrame({"cell": w.group_ids(data.c, data.t, r["food"]), "move": move, "own": back(3)})
    middle = frame.groupby("cell")[["move", "own"]].transform("median")
    out.rows = {**r, "own_3_now": back(3), "own_6_now": back(6), "own_12_now": back(12), "level_now": r["level"] + move,
                "food_3_now": middle["own"].to_numpy(), "gap_now": r["gap"] + move - middle["move"].to_numpy()}
    return out


def fit_method(data, name, span, picked=None, y=None, folds=None, estimate=None):
    """The chance of a rise of 10% after the forecast month, or the old number for the current system."""
    rows = data.span(span, data.end if span != "new" else data.now)
    y = data.risen if y is None else y
    if span != "new":
        rows = rows & np.isfinite(data.later)  # only forecasts that can be scored
    if name == "current":
        rows = data.span(span, data.end if span != "new" else data.now) & (np.isfinite(data.old) | (span == "new"))
        old = np.where(np.isfinite(data.old), data.old >= RISE, np.nan)
        return refit(data, old, data.end, rows, SAME, "trees", folds=folds)
    if name == "current, rescaled":
        said = data.load("current")
        view = with_estimate(data, {"said": w.logit(said), **{f"wait_{k}": (data.wait == k).astype(float) for k in (1, 2, 3)}})
        y = np.where(np.isfinite(said), y, np.nan)
        return refit(view, y, data.end, rows & np.isfinite(said), ["said", "wait_1", "wait_2", "wait_3"], "line", folds=folds)
    if name in RETRAINED:
        return refit(data, y, data.end, rows, RETRAINED[name], "trees", folds=folds)
    estimate = estimate or {key: data.load(f"{picked['estimate']} {key[4:]}") for key in ESTIMATE}
    if name == "estimate added":
        return refit(with_estimate(data, estimate), y, data.end, rows, RETRAINED[picked["retrained"]] + ESTIMATE, "trees", folds=folds)
    if name == "estimate in place":
        return refit(in_place(data, data.gap), y, data.end, rows, AT_NOW, "trees",
                     given=in_place(data, estimate["now_middle"]), folds=folds)
    raise SystemExit(f"unknown method: {name}")


# --- Scores and choices -------------------------------------------------------


def error_tables(data, guess, keep):
    """Average absolute error of the unchanged price and of the estimate, by country and forecast month."""
    late = copy.copy(data)
    late.end = data.now
    gap = np.clip(data.gap, -w.CAP, w.CAP)
    return w.monthly(late, keep & (data.wait > 0) & np.isfinite(data.gap), np.abs(gap), np.abs(gap - guess))


def estimate_span(data, name):
    first, last = (w.DEV if name == "dev" else w.FINAL)
    return (data.now >= data.position(first)) & (data.now <= data.position(last))


def fit(data, span, name=None):
    """Train and save. The estimates come first, because the last two methods learn from them."""
    chosen = RESULTS / "choices.json"
    picked = json.loads(chosen.read_text()) if chosen.exists() else {}
    names = [f"{g} middle" for g in GUESSES if span == "dev" or g == picked["estimate"]]
    if "estimate" in picked:
        names += [f"{picked['estimate']} up", f"{picked['estimate']} down"]
    names += ["current", "current, rescaled", *RETRAINED]
    names += list(METHODS) if "retrained" in picked else []
    if name and name not in names:
        raise SystemExit(f"choose one of: {names}")
    for key in [name] if name else names:
        guess, _, what = key.rpartition(" ")
        make = (lambda: fit_guess(data, guess, span, what)) if guess in GUESSES else (lambda: fit_method(data, key, span, picked))
        w.cached(data.folder, f"now {span} {key}", make)
        print("done", key, flush=True)


def choose(data):
    """Pick the estimate, then the rate to beat and the retrained model, then the method."""
    path = RESULTS / "choices.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    scores = {"estimate": {}, "warning": {}}
    keep = estimate_span(data, "dev")
    for name in GUESSES:
        scores["estimate"][name] = w.world(*error_tables(data, data.load(f"{name} middle"), keep))
    best = lambda table: max(table, key=lambda name: table[name]["gain"])
    picked = {"estimate": best(scores["estimate"])}
    view = data.view()
    keep = view.between(w.DEV)
    whole, recent = (data.rows[k].astype(float) for k in ("usual3_10", "usual3_10_recent"))
    table = lambda guess: w.monthly(view, keep & np.isfinite(guess), w.brier(whole, view.y >= RISE), w.brier(guess, view.y >= RISE))
    scores["warning"]["usual rate, latest 36 months"] = w.world(*table(recent))
    picked["usual rate"] = "usual3_10_recent" if scores["warning"]["usual rate, latest 36 months"]["gain"] > 0 else "usual3_10"
    for group, names in (("retrained", RETRAINED), ("method", METHODS), ("", ("current", "current, rescaled"))):
        if all(w.store(data.folder, f"now dev {name}").exists() for name in names):
            for name in names:
                scores["warning"][name] = w.world(*table(data.load(name)))
            if group:
                picked[group] = best({name: scores["warning"][name] for name in names})
    path.write_text(json.dumps(picked, indent=1) + "\n")
    (RESULTS / "choice-scores.json").write_text(json.dumps(scores, indent=1) + "\n")
    return picked, scores


def main(argv=None):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["build", "fit", "choose"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--span", choices=["dev", "final"], default="dev")
    parser.add_argument("--only", help="name of one method")
    args = parser.parse_args(argv)
    if args.command == "build":
        build(args.folder)
    elif args.command == "fit":
        fit(Current(args.folder), args.span, args.only)
    else:
        picked, scores = choose(Current(args.folder))
        for part in scores.values():
            for name, s in part.items():
                print(f"{name:32} {s['gain']:6.2f}% [{s['low']:.2f}, {s['high']:.2f}], {s['above zero']} of {s['countries']} countries")
        print(json.dumps(picked, indent=1))


if __name__ == "__main__":
    main()

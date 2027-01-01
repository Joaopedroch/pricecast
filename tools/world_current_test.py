"""Score the estimate of today's price and the warnings built on it on the final years, and try to break them.

checks    train the models of the checks: scrambled outcomes and countries never seen
report    write docs/current-price-results/

Run `world_current.py choose` and `world_current.py fit --span final` first.
The rules are in docs/current-price-plan.md.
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
import world_current as wc  # noqa: E402
import world_test as wt  # noqa: E402
import world_warnings as w  # noqa: E402
from world_prices import FOLDER  # noqa: E402

LIMIT = 0.5  # the current system warns at this chance
LEAST_GAIN = 3.0  # points of right warnings that count as useful
FOLDS = 5


# --- Warnings at the same number ----------------------------------------------


def top(guess, weight, amount):
    """The highest chances, until their weight adds up to `amount`. Ties are broken at random."""
    order = np.lexsort((np.random.default_rng(w.SEED).random(len(guess)), -guess))
    out = np.zeros(len(guess), bool)
    out[order[: int(np.searchsorted(np.cumsum(weight[order]), amount * (1 - 1e-12))) + 1]] = amount > 0
    return out


def shares(weight, said, risen, before):
    part = lambda top_, of: float(weight[top_ & of].sum() / weight[of].sum()) if weight[of].sum() > 0 else np.nan
    every = np.ones(len(weight), bool)
    return {"warnings": int(said.sum()), "share warned": part(said, every), "right": part(risen, said), "caught": part(said, risen),
            "already up 10%": part(before, said), "usual share of rises": part(risen, every)}


def warnings_table(view, guesses, keep):
    """Each method at the number of warnings that the current system gives at 50%, on the same forecasts."""
    c, end = view.c[keep], view.end[keep]
    weight = w.weights(c, end, view.rows["food"][keep])
    risen, before = view.y[keep] >= wc.RISE, view.gap[keep] >= wc.RISE
    current = guesses["current"][keep] >= LIMIT
    said = {name: current if name == "current" else top(guess[keep], weight, weight[current].sum()) for name, guess in guesses.items()}
    return {name: shares(weight, s, risen, before) for name, s in said.items()}, said, weight


def difference(view, said, other, weight, keep, draws=2000, length=12):
    """Points of right and caught warnings of one method over another, redrawing countries and blocks of months."""
    c, end, risen = view.c[keep], view.end[keep], view.y[keep] >= wc.RISE
    first, size = end.min(), end.max() - end.min() + 1
    cell = c * size + end - first
    shape = (len(view.countries), size)
    sums = lambda mask: np.bincount(cell, weight * mask, shape[0] * size).reshape(shape)
    tables = np.array([sums(m) for m in (said & risen, said, other & risen, other, risen)])
    tables = tables[:, np.unique(c)]
    def points(t):
        a, b, a2, b2, r = t.sum((1, 2))
        return 100 * (a / b - a2 / b2), 100 * (a - a2) / r
    rng = np.random.default_rng(w.SEED)
    found = np.array([points(tables[:, rng.integers(0, tables.shape[1], tables.shape[1])][:, :, when])
                      for when in w.circle(size, length, draws, rng)])
    right, caught = points(tables)
    edge = lambda k: np.nanpercentile(found[:, k], [5, 95]).tolist()
    return {"right": right, "right range": edge(0), "caught": caught, "caught range": edge(1)}


# --- Errors -------------------------------------------------------------------


def against(view, base, guess, keep):
    """Brier tables of two forecasts on the same rows."""
    keep = keep & np.isfinite(base) & np.isfinite(guess)
    happened = (view.y >= wc.RISE).astype(float)
    return w.monthly(view, keep, w.brier(base, happened), w.brier(guess, happened))


def shared(view, base, guess, keep):
    """The same score for the share of markets that rose, where five or more markets sell the food."""
    out = copy.copy(view)
    out.rows = {**view.rows, "usual_10": base}
    return wt.common(out, "10", guess, keep & np.isfinite(base))


def shared_move(data, guess, keep):
    """Errors of the unchanged price and of the estimate on the middle move of five or more markets."""
    out = copy.copy(data)
    out.y, out.end = data.gap, data.now
    return wt.common(out, "middle", guess, keep & (data.wait > 0) & np.isfinite(data.gap))


def smooth(data):
    """The same rows with every price replaced by the middle of three months around it."""
    x = data.x
    with np.errstate(all="ignore"):
        middle = np.nanmedian(np.stack([np.pad(x, ((0, 0), (1, 0)), constant_values=np.nan)[:, :-1], x,
                                        np.pad(x, ((0, 0), (0, 1)), constant_values=np.nan)[:, 1:]]), axis=0)
    out = copy.copy(data)
    out.x = np.where(np.isfinite(x), middle, np.nan)
    out.gap = out.price(out.now) - out.price(out.t)
    out.later = out.price(out.end) - out.price(out.now)
    return out


def picked_guesses(data, picked):
    """Every method by its plain name."""
    load = data.load
    out = {"usual rate": data.rows[picked["usual rate"]].astype(float), "current": load("current"),
           "current, rescaled": load("current, rescaled")}
    out.update({name: load(name) for name in wc.RETRAINED})
    out.update({name: load(name) for name in wc.METHODS})
    return out


# --- Checks that need new models ----------------------------------------------


def folds(data):
    order = np.random.default_rng(w.SEED).permutation(len(data.countries))
    group = np.empty(len(order), int)
    group[order] = np.arange(len(order)) % FOLDS
    return group[data.c]


def unseen(data, picked, fold):
    """Forecast one fifth of the countries with estimates and warnings that never learned from them."""
    mine = folds(data) == fold
    part = copy.copy(data)
    part.gap = np.where(mine, np.nan, data.gap)
    guess = picked["estimate"]
    estimate = {}
    for key, what in (("now_middle", "middle"), ("now_up", "up"), ("now_down", "down")):
        a, b = (wc.fit_guess(part, guess, span, what) for span in ("dev", "final"))
        estimate[key] = np.where(np.isfinite(a), a, b)
    y = np.where(mine, np.nan, data.risen)
    method = wc.fit_method(data, picked["method"], "final", picked, y=y, estimate=estimate)
    plain = wc.fit_method(data, picked["retrained"], "final", picked, y=y)
    return np.where(mine, np.stack([method, plain, estimate["now_middle"]]), np.nan)


def scrambled(data, picked):
    """The method, taught with the outcomes of other months of the same country."""
    y = wt.scramble(data.view())
    return wc.fit_method(data, picked["method"], "final", picked, y=np.where(np.isfinite(y), y >= wc.RISE, np.nan))


def perfect(data):
    """The model that learned from real current prices, given the real current price. Nobody can have this in time."""
    rows = data.span("final", data.end) & np.isfinite(data.later)
    return wc.refit(wc.in_place(data, data.gap), data.risen, data.end, rows, wc.AT_NOW, "trees")


def unmoved(data):
    """The same model, told that the price has not moved since the latest month."""
    rows = data.span("final", data.end) & np.isfinite(data.later)
    return wc.refit(wc.in_place(data, data.gap), data.risen, data.end, rows, wc.AT_NOW, "trees", given=wc.in_place(data, np.zeros(len(data.t))))


def checks(data, picked, only=None):
    jobs = {"scrambled": lambda: scrambled(data, picked), "perfect": lambda: perfect(data), "unmoved": lambda: unmoved(data),
            **{f"unseen {k}": lambda k=k: unseen(data, picked, k) for k in range(FOLDS)}}
    for name, job in jobs.items():
        if only in (None, name):
            w.cached(data.folder, f"now check {name}", job)
            print("done", name, flush=True)


# --- Report -------------------------------------------------------------------


def estimate_report(data, picked, saved):
    guess, keep = data.load(f"{picked['estimate']} middle"), wc.estimate_span(data, "final")
    out = {"all": w.world(*wc.error_tables(data, guess, keep))}
    a, b = wc.error_tables(data, guess, keep)
    who = w.scored(a)
    out["average miss"] = {"unchanged price": float(np.nanmean(np.nanmean(a[who], 1))), "estimate": float(np.nanmean(np.nanmean(b[who], 1)))}
    out["by age"] = {str(k): w.world(*wc.error_tables(data, guess, keep & (data.wait == k))) for k in (1, 2, 3)}
    out["shared move of five or more markets"] = w.world(*shared_move(data, guess, keep))
    soft = smooth(data)
    out["prices smoothed over three months"] = w.world(*wc.error_tables(soft, guess, keep))
    out["other estimates"] = {name: w.world(*wc.error_tables(data, data.load(f"{name} middle"), keep)) for name in saved}
    before = w.gain(*wc.error_tables(data, guess, wc.estimate_span(data, "dev")))
    out["never seen countries"] = w.world(*wc.error_tables(data, unseen_table(data)[2], keep))
    # The placebo: the same estimates, moved in time inside their own series.
    late = copy.copy(data)
    late.end = data.now
    first, last = data.position(w.FINAL[0]), int(data.now[keep & np.isfinite(data.gap)].max())
    out["moved in time"] = [w.world(*wc.error_tables(data, wt.moved(late, guess, s, first, last), keep))["gain"] for s in wt.SHIFTS]
    return out, (a, b, before)


def unseen_table(data):
    out = np.full((3, len(data.t)), np.nan)
    for k in range(FOLDS):
        part = np.load(w.store(data.folder, f"now check unseen {k}")).astype(float)
        out = np.where(np.isfinite(part), part, out)
    return out


def stale(data, values, months):
    """For each forecast, the one made for the same price a number of months earlier. Unlike `moved`, never a later one."""
    table = wt.dense(data, values, data.end)
    before = data.end - months
    return np.where(before >= 0, table[data.rows["i"], np.maximum(before, 0)], np.nan)


def others(data, least=2):
    """Mean move since the latest month in the other markets of the same country and food, where there are two or more."""
    cells = pd.DataFrame({"cell": w.group_ids(data.c, data.t, data.rows["food"]), "gap": data.gap}).groupby("cell")["gap"]
    count = cells.transform("count").to_numpy() - np.isfinite(data.gap)
    total = cells.transform("sum").to_numpy() - np.nan_to_num(data.gap)
    return np.where((count >= least) & np.isfinite(data.gap), total / np.maximum(count, 1), np.nan)


def split(view, move, outcome, said, weight, keep):
    """Warnings that were right where the price had not yet risen 10%, and where it had."""
    known = np.isfinite(move[keep]) & np.isfinite(outcome[keep])
    part = copy.copy(view)
    part.y = outcome
    low, high = said & known & (move[keep] < wc.RISE), said & known & (move[keep] >= wc.RISE)
    right = lambda mine: float(weight[mine & (outcome[keep] >= wc.RISE)].sum() / weight[mine].sum())
    return {"warnings": int((low | high).sum()), "right, not yet up 10%": right(low), "right, already up 10%": right(high),
            "difference": difference(part, low, high, weight, keep)}


def looks(data, view, guesses, picked, keep, said, weight, softer):
    """Looks added after the main result. They change no verdict."""
    usual, method = guesses["usual rate"], guesses[picked["method"]]
    season = data.rows["same3_10"].astype(float)
    out = {"usual rate of the same season over the usual rate": w.world(*against(view, usual, season, keep)),
           "method over the usual rate of the same season": w.world(*against(view, season, method, keep))}
    for months in (12, 24, 18, 30):
        old = stale(view, method, months)
        rows = keep & np.isfinite(old)
        out[f"{months} months old"] = {"old forecast over the usual rate": w.world(*against(view, usual, old, rows)),
                                       "method over the usual rate": w.world(*against(view, usual, method, rows)),
                                       "method over the old forecast": w.world(*against(view, old, method, rows))}
    known = np.load(w.store(data.folder, "now check perfect")).astype(float)
    late = keep & np.isfinite(known)
    both = {"current": guesses["current"], "retrained": guesses[picked["retrained"]], "real price known": known}
    table, given, there = warnings_table(view, both, late)
    out["if today's price were known"] = {
        "over the usual rate": w.world(*against(view, usual, known, late)),
        "over the retrained model": w.world(*against(view, both["retrained"], known, late)), "warnings": table,
        "warnings against the current system": difference(view, given["real price known"], given["current"], there, late),
        "over the retrained model, prices smoothed over three months": w.world(*against(softer, both["retrained"], known, late & np.isfinite(softer.y)))}
    still = np.load(w.store(data.folder, "now check unmoved")).astype(float)
    out["estimate in place over the same model told of no move"] = w.world(*against(view, still, guesses["estimate in place"], keep & np.isfinite(still)))
    # Does the move already seen in the market say anything about a warning? The first split can be fooled by one bad reading,
    # because the same price ends the move already seen and starts the one still ahead. The others cannot, or much less.
    given, soft = said["current"], softer.gap
    out["warnings by the move already seen"] = {
        "own price": split(view, view.gap, view.y, given, weight, keep),
        "own price, outcome smoothed": split(view, view.gap, softer.y, given, weight, keep),
        "own price, both smoothed": split(view, soft, softer.y, given, weight, keep),
        "other markets for the same food": split(view, others(data), view.y, given, weight, keep)}
    return out


def report(folder):
    picked = json.loads((wc.RESULTS / "choices.json").read_text())
    data = wc.Current(folder)
    guesses = picked_guesses(data, picked)
    method, retrained = picked["method"], picked["retrained"]
    view = data.view(picked["usual rate"])
    every = np.logical_and.reduce([np.isfinite(g) for g in guesses.values()])
    keep, dev = view.between(w.FINAL) & every, view.between(w.DEV) & every
    names = list(data.countries["iso3"])
    out = {"choices": picked, "forecasts": int(keep.sum()), "final years": [w.FINAL[0], data.months[int(view.end[keep].max())]]}
    out["estimate"], (ea, eb, before) = estimate_report(data, picked, [picked["estimate"]])

    # The main score.
    out["error"] = {name: float(np.nanmean(np.nanmean(against(view, g, g, keep)[0][w.scored(against(view, g, g, keep)[0])], 1)))
                    for name, g in guesses.items()}
    pairs = lambda rows, score=against, v=view: {
        f"{name} over {base}": w.world(*score(v, guesses[base], guesses[name], rows))
        for name in (method, retrained) for base in ("usual rate", "current", "current, rescaled", retrained) if name != base}
    out["gain"] = pairs(keep)
    out["gain, every method over the usual rate"] = {n: w.world(*against(view, guesses["usual rate"], g, keep)) for n, g in guesses.items() if n != "usual rate"}

    # Warnings at the same number.
    table, said, weight = warnings_table(view, guesses, keep)
    out["warnings"] = table
    out["warnings against the current system"] = {n: difference(view, said[n], said["current"], weight, keep) for n in guesses if n != "current"}
    out["warnings against the retrained model"] = difference(view, said[method], said[retrained], weight, keep)
    out["by age"] = {}
    for k in range(4):
        rows = keep & (view.wait == k)
        out["by age"][str(k)] = {"forecasts": int(rows.sum()), "gain": pairs(rows), "warnings": warnings_table(view, guesses, rows)[0]}

    # Tests meant to break it.
    tests = {}
    first, last = data.position(w.FINAL[0]), int(view.end[keep].max())
    tests["moved in time"] = {str(s): w.world(*against(view, guesses["usual rate"], wt.moved(view, guesses[method], s, first, last), keep))
                              for s in wt.SHIFTS}
    tests["scrambled outcomes"] = w.world(*against(view, guesses["usual rate"], np.load(w.store(folder, "now check scrambled")).astype(float), keep))
    far = unseen_table(data)
    tests["countries never seen, over the usual rate"] = w.world(*against(view, guesses["usual rate"], far[0], keep))
    tests["countries never seen, over the retrained model"] = w.world(*against(view, far[1], far[0], keep))
    tests["shared move of five or more markets"] = pairs(keep, shared)
    soft = smooth(data)
    softer = soft.view(picked["usual rate"])
    softer.gap = soft.gap
    rows = keep & np.isfinite(softer.y)
    tests["prices smoothed over three months"] = pairs(rows, v=softer)
    tests["warnings on smoothed prices"] = warnings_table(softer, guesses, rows)[0]
    moving = keep & (np.nan_to_num(data.rows["still"]) < 0.5)
    tests["without markets where most months show no change"] = pairs(moving)
    for base in ("usual rate", "current, rescaled", retrained):
        a, b = against(view, guesses[base], guesses[method], keep)
        who = w.scored(a)
        each = w.gain(a, b)[who]
        left = [float(np.delete(each, k).mean()) for k in range(len(each))]
        years = {}
        for year in range(2023, 2027):
            drop = np.array([m.startswith(str(year)) for m in data.months])
            years[str(year)] = float(np.nanmean(w.gain(np.where(drop, np.nan, a), b)[who]))
        tests[f"one left out, over {base}"] = {"country": [min(left), max(left)], "year": years}
    out["tests"] = tests

    out["looks after the result"] = looks(data, view, guesses, picked, keep, said, weight, softer)

    # Countries.
    full = data.countries[["iso3", "wait"]].rename(columns={"wait": "delay"})
    for label, base, guess in (("estimate", None, None), ("usual", "usual rate", method), ("current", "current, rescaled", method),
                               ("retrained", retrained, method), ("retrained_usual", "usual rate", retrained)):
        if label == "estimate":
            a, b, was = ea, eb, before
        else:
            a, b = against(view, guesses[base], guesses[guess], keep)
            was = w.gain(*against(view, guesses[base], guesses[guess], dev))
        for length, end in ((6, ""), (12, "_12")):
            v = w.verdicts(names, a, b, was, length=length)
            out.setdefault("countries", {})[label + end] = v["verdict"].value_counts().to_dict()
            columns = ["months", "gain", "low", "high", "verdict"] if not end else ["verdict"]
            full = full.join(v[columns].add_suffix(f"_{label}{end}"))
    full.to_csv(wc.RESULTS / "countries.csv", index=False, float_format="%.2f")
    wt.calibration(view, guesses[method], (view.y >= wc.RISE).astype(float), keep).round(4).to_csv(wc.RESULTS / "calibration.csv", index=False)

    # The rule of the plan.
    low = lambda s: s["low"] > 0
    points = out["warnings against the current system"]
    meets = lambda name: (all(low(out["gain"][f"{name} over {b}"]) for b in ("usual rate", "current", "current, rescaled")),
                          bool(points[name]["right"] >= LEAST_GAIN and points[name]["right range"][0] > 0))
    out["rule"] = {"1 the estimate beats the unchanged price": low(out["estimate"]["all"]),
                   "2 the method beats the usual rate and the current system": meets(method)[0],
                   "3 the method beats the retrained model": low(out["gain"][f"{method} over {retrained}"]),
                   "4 more warnings are right": meets(method)[1], "the retrained model meets 2": meets(retrained)[0],
                   "the retrained model meets 4": meets(retrained)[1]}
    (wc.RESULTS / "final.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    return out


def main(argv=None):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["checks", "report"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--only")
    args = parser.parse_args(argv)
    if args.command == "checks":
        checks(wc.Current(args.folder), json.loads((wc.RESULTS / "choices.json").read_text()), args.only)
    else:
        print(json.dumps(report(args.folder), indent=1, default=float))


if __name__ == "__main__":
    main()

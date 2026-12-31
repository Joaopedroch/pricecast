"""Score the chosen 90-day warnings on the final years and try to break the result.

choose   pick the method from the development scores and save it, before the final years are opened
run      compute the final-year forecasts and every check (resumes where it stopped)
report   write the results files used by the page and by docs/world-warnings.md

Run `world_warnings.py develop` first. The rules are in docs/world-warnings-plan.md.
"""

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_warnings as w  # noqa: E402
from world_inputs import JUMPS  # noqa: E402
from world_prices import FOLDER  # noqa: E402

COSTS = (0.0, 0.05, 0.10)  # storage and money for buying three months ahead
CPI_DELAY = 6  # extra months before a price after inflation is known
SHIFTS = (12, 18, 24, 30)
FOLDS = 5
CHOICES = w.RESULTS / "choices.json"


def develop_ranges(folder, name):
    """Pinball gain of quantile trees over past changes, in development."""
    data = w.Data(folder)
    base, other = np.zeros(len(data.y)), np.zeros(len(data.y))
    for q in w.QUANTILES:
        guess = w.cached(folder, f"dev range {q}", lambda: w.rolling(data, "middle", name, w.DEV, quantile=q))
        base += w.pinball(w.simple_ranges(data, q, w.DEV), data.y, q)
        other += w.pinball(guess, data.y, q)
    return w.world(*w.monthly(data, data.between(w.DEV), base, other))


def choose(folder):
    """The candidate with the best world gain in development, against the harder usual rate."""
    scores = json.loads((folder / "development.json").read_text())
    picked = {}
    for target in (*JUMPS, "middle"):
        found = {k.split(" ", 2)[2]: v for k, v in scores.items() if k.startswith(f"dev {target} ")}
        against = "no change"
        measure = "together" if target == "25" else "gain"  # see "Changes before the final years" in the plan
        if target != "middle":
            recent = found["usual rate"]["usual rate, recent"][measure]  # gain of the whole past over the recent past
            against = "usual rate" if recent >= 0 else "usual rate, recent"
        best = max(w.CANDIDATES, key=lambda name: found[name][against][measure])
        picked[target] = {"method": best, "against": against, "development": found[best][against]}
    trees = ranges_method(picked)
    found = develop_ranges(folder, trees)
    picked["ranges"] = {"method": trees if found["gain"] > 0 else "past changes", "development": found}
    CHOICES.parent.mkdir(parents=True, exist_ok=True)
    CHOICES.write_text(json.dumps(picked, indent=1) + "\n")
    (w.RESULTS / "development.json").write_text(json.dumps(scores, indent=1) + "\n")
    return picked


# --- Tests meant to break the result -----------------------------------------


def dense(data, values, by):
    """Values as a table of (series, months), where `by` gives each row's column."""
    out = np.full((len(data.series), len(data.months) + 6), np.nan)
    out[data.rows["i"], by] = values
    return out


def scramble(data):
    """Give each row the outcome of another month of the same country."""
    rng = np.random.default_rng(w.SEED)
    y = dense(data, data.y, data.t)
    out = np.full(len(data.y), np.nan)
    for c in range(len(data.countries)):
        rows = np.flatnonzero((data.c == c) & data.known)
        if len(rows):
            used = np.unique(data.t[rows])
            other = np.arange(y.shape[1])
            other[used] = rng.permutation(used)
            out[rows] = y[data.rows["i"][rows], other[data.t[rows]]]
    return out


def moved(data, values, shift, first, last):
    """Move every forecast in time inside its own series, around the circle of the final years."""
    table, size = dense(data, values, data.end), last - first + 1
    out = np.full(len(values), np.nan)
    rows = np.flatnonzero((data.end >= first) & (data.end <= last))
    out[rows] = table[data.rows["i"][rows], first + (data.end[rows] - first + shift) % size]
    return out


def tables(data, target, guess, keep, end=""):
    if target == "middle":
        y = np.clip(data.y, -w.CAP, w.CAP)
        return w.monthly(data, keep, np.abs(y), np.abs(y - guess))
    happened = (data.y >= JUMPS[target]).astype(float)
    return w.monthly(data, keep, w.brier(data.rows[f"usual_{target}{end}"], happened), w.brier(guess, happened))


# --- Forecasts for the final years --------------------------------------------


def shelf_model(data):
    """Expected change after inflation from today's shelf price to the target month."""
    r = data.rows
    r["shelf"] = (r["y"] - r["later"]).astype(np.float32)  # move since the latest published price
    features = [*w.PRICE_FEATURES, *w.DRIVERS, "shelf"]
    w.CANDIDATES["buyer"] = ("trees", features)
    later = r["later_real"].astype(float)
    kept_end, kept_known, kept_y = data.end, data.known, data.y
    data.y, data.known = later, np.isfinite(later) & np.isfinite(r["shelf"])
    data.slow = CPI_DELAY
    out = w.rolling(data, "middle", "buyer", w.FINAL)
    data.y, data.known, data.end, data.slow = kept_y, kept_known, kept_end, 0
    return out


def jobs(picked):
    """Name and recipe of every forecast needed, in order of importance."""
    main = picked["10"]["method"]
    twin = main.replace("all", "prices") if main.endswith("all") else main.replace("prices", "all")
    list_ = {
        "final 10": lambda d: w.rolling(d(), "10", main, w.FINAL),
        "final 25": lambda d: w.rolling(d(), "25", picked["25"]["method"], w.FINAL),
        "final middle": lambda d: w.rolling(d(), "middle", picked["middle"]["method"], w.FINAL),
    }
    for q in w.QUANTILES:
        list_[f"final range {q}"] = lambda d, q=q: w.rolling(d(), "middle", ranges_method(picked), w.FINAL, quantile=q)
    list_["final 10 twin"] = lambda d: w.rolling(d(), "10", twin, w.FINAL)
    list_["final 10 momentum"] = lambda d: w.rolling(d(), "10", "momentum", w.FINAL)
    list_["final 10 trend gap"] = lambda d: w.rolling(d(), "10", "trend gap", w.FINAL)
    for name in ("equation, all", "equation, prices"):
        list_[f"final 10 {name}"] = lambda d, name=name: w.rolling(d(), "10", name, w.FINAL)
    list_["final 10 scrambled"] = lambda d: w.rolling(d(), "10", main, w.FINAL, learn=scramble(d()))
    list_["final buyer"] = lambda d: shelf_model(d())
    list_["real 10"] = lambda d: w.rolling(d(True), "10", main, w.FINAL)
    list_["real middle"] = lambda d: w.rolling(d(True), "middle", picked["middle"]["method"], w.FINAL)
    for fold in range(FOLDS):
        list_[f"final 10 unseen {fold}"] = lambda d, fold=fold: unseen(d(), main, fold)
    return list_


def ranges_method(picked):
    """Quantile trees with the inputs of the best middle price."""
    name = picked["middle"]["method"]
    return name if name.startswith("trees") else "trees, all"


def unseen(data, name, fold):
    """Forecast one fifth of the countries with a model that never saw them."""
    order = np.random.default_rng(w.SEED).permutation(len(data.countries))
    mine = np.isin(data.c, order[fold::FOLDS])
    learn = np.where(mine, np.nan, data.y)
    out = w.rolling(data, "10", name, w.FINAL, learn=learn)
    return np.where(mine, out, np.nan)


def run(folder, only=None):
    picked = json.loads(CHOICES.read_text())
    loaded = {}
    def data(real=False):
        if real not in loaded:
            loaded.clear()
            loaded[real] = w.Data(folder, real)
        return loaded[real]
    for name, recipe in jobs(picked).items():
        if (only and only not in name) or w.store(folder, name).exists():
            continue
        w.cached(folder, name, lambda: recipe(data))
        print("done", name, flush=True)


# --- Report -------------------------------------------------------------------


def common(data, target, guess, keep, end="", least=5):
    """The same score for the shared move of a food: all its markets in a country together.

    One market's price can be a bad reading that corrects itself. The middle of five or more
    markets cannot, so skill that is left here is skill on real moves.
    """
    keep = keep & np.isfinite(guess)
    y = data.y if target == "middle" else (data.y >= JUMPS[target]).astype(float)
    usual = np.zeros(len(y)) if target == "middle" else data.rows[f"usual_{target}{end}"].astype(float)
    frame = pd.DataFrame({"c": data.c, "food": data.rows["food"], "end": data.end, "y": y, "guess": guess, "usual": usual})[keep]
    groups = frame.groupby(["c", "food", "end"])
    size = groups.size()
    month = groups.median() if target == "middle" else groups.mean()
    month = month[size >= least].reset_index()
    miss = (lambda a: np.abs(a)) if target == "middle" else (lambda a: a**2)
    month["a"], month["b"] = miss(month["usual"] - month["y"]), miss(month["guess"] - month["y"])
    flat = month.groupby(["c", "end"])[["a", "b"]].mean().reset_index()
    shape = len(data.countries), len(data.months)
    out = []
    for name in ("a", "b"):
        table = np.full(shape, np.nan)
        table[flat["c"], flat["end"]] = flat[name]
        out.append(table)
    return out


def trust_later(data, guess, before):
    """Pick the trusted places on 2023 and 2024 alone, then score them on the months after."""
    first, later = data.between(("2023-01", "2024-12")), data.between(("2025-01", w.FINAL[1]))
    names, usual = list(data.countries["iso3"]), w.LEAST_MONTHS
    try:
        w.LEAST_MONTHS = 18  # of the 24 months used to pick
        trusted = (w.verdicts(names, *tables(data, "10", guess, first), before)["verdict"] == "works").to_numpy()
        seen = tables_by_food(data, "10", guess, first)[0]
        liked = set(map(tuple, seen.loc[(seen["gain"] > 0) & (seen["months"] >= 18), ["c", "food"]].to_numpy()))
        food = np.fromiter((key in liked for key in zip(data.c, data.rows["food"])), bool, len(data.c))
        w.LEAST_MONTHS = 12  # of the later months
        out = {"countries trusted": int(trusted.sum())}
        for label, rows in (("trusted countries", trusted[data.c]), ("other countries", ~trusted[data.c]),
                            ("trusted foods in trusted countries", trusted[data.c] & food),
                            ("other foods in trusted countries", trusted[data.c] & ~food)):
            out[label] = w.world(*tables(data, "10", guess, later & rows))
    finally:
        w.LEAST_MONTHS = usual
    return out


def base_of(picked, target):
    """Which usual rate is the guess to beat, as chosen in development."""
    return "_recent" if picked[target]["against"].endswith("recent") else ""


def tables_by_food(data, target, guess, keep, end=""):
    """Gain, months and the monthly record of each food in each country."""
    keep = keep & np.isfinite(guess)
    if target == "middle":
        y = np.clip(data.y, -w.CAP, w.CAP)
        a, b = np.abs(y), np.abs(y - guess)
        chance = happened = usual = np.zeros(len(y))
    else:
        happened = (data.y >= JUMPS[target]).astype(float)
        usual, chance = data.rows[f"usual_{target}{end}"].astype(float), guess
        a, b = w.brier(usual, happened), w.brier(chance, happened)
    frame = pd.DataFrame({"c": data.c, "food": data.rows["food"], "end": data.end, "a": a, "b": b,
                          "chance": chance, "usual": usual, "jump": happened})[keep]
    month = frame.groupby(["c", "food", "end"]).mean().reset_index()
    out = month.groupby(["c", "food"]).agg(months=("end", "nunique"), a=("a", "sum"), b=("b", "sum"),
                                           jump=("jump", "mean")).reset_index()
    out["gain"] = 100 * (1 - out["b"] / out["a"].where(out["a"] > 0))
    return out, month


def write_foods(data, names, country, foods):
    """One line per food and country: gains, trust, and the monthly record in whole percents."""
    name = data.series.drop_duplicates("commodity_id").set_index("commodity_id")["commodity"]
    works = {t: set(country[t].loc[country[t]["verdict"] == "works", "iso3"]) for t in foods}
    first = data.position(w.FINAL[0])
    lines = []
    chance, month = foods["10"]
    others = {t: foods[t][0].set_index(["c", "food"]) for t in foods}
    record = {key: g.set_index("end") for key, g in month.groupby(["c", "food"])}
    for r in chance.itertuples():
        iso3 = names[r.c]
        own = {t: others[t].loc[(r.c, r.food)] for t in foods}
        g = record[r.c, r.food].reindex(range(first, len(data.months)))
        text = lambda column: " ".join("-" if np.isnan(v) else f"{100 * v:.0f}" for v in g[column])
        lines.append({
            "iso3": iso3, "commodity_id": r.food, "commodity": name[r.food], "months": r.months,
            "jumps": round(100 * r.jump, 1), **{f"gain_{t}": round(own[t]["gain"], 1) for t in foods},
            **{f"trust_{t}": bool(iso3 in works[t] and own[t]["gain"] > 0 and own[t]["months"] >= w.LEAST_MONTHS) for t in foods},
            "first": data.months[first], "said": text("chance"), "usual": text("usual"), "happened": text("jump")})
    pd.DataFrame(lines).to_csv(w.RESULTS / "foods.csv", index=False)


def centres(folder):
    """Middle of the markets of each country, for the map."""
    rows = pd.concat([pd.read_csv(path, usecols=["countryiso3", "market_id", "latitude", "longitude"], keep_default_na=False, na_values=[""])
                      .drop_duplicates("market_id") for path in sorted(folder.glob("[0-9][0-9][0-9][0-9].csv"))])
    middle = rows.dropna().groupby("countryiso3")[["longitude", "latitude"]].median().round(2)
    (w.RESULTS / "centres.json").write_text(json.dumps({k: list(v) for k, v in zip(middle.index, middle.to_numpy())}) + "\n")


def calibration(data, guess, happened, keep):
    keep = keep & np.isfinite(guess)
    weight = w.weights(data.c[keep], data.end[keep], data.rows["food"][keep])
    edges = np.array([0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 1.01])
    bin_ = np.digitize(guess[keep], edges) - 1
    rows = []
    for k in range(len(edges) - 1):
        at = bin_ == k
        if at.any():
            rows.append({"from": edges[k], "to": min(edges[k + 1], 1.0), "share": weight[at].sum() / weight.sum(),
                         "said": np.average(guess[keep][at], weights=weight[at]),
                         "happened": np.average(happened[keep][at], weights=weight[at])})
    return pd.DataFrame(rows)


def counts(data, guess, happened, keep, limit):
    """Warnings and jumps per 100 forecasts, each country weighing by its months."""
    keep = keep & np.isfinite(guess)
    weight = w.weights(data.c[keep], data.end[keep], data.rows["food"][keep])
    said, jump = guess[keep] >= limit, happened[keep] > 0
    share = lambda mask: float(weight[mask].sum() / weight.sum())
    return {"limit": limit, "warned": share(said), "jumps": share(jump), "caught": share(said & jump) / share(jump),
            "right": share(said & jump) / max(share(said), 1e-9), "rows": int(keep.sum())}


def from_today(data, guess, keep, limit=0.5):
    """The same warnings, with the rise counted from the forecast month and not from the latest published price."""
    today = data.t + data.wait
    price = np.full(len(today), np.nan)
    inside = today < len(data.months)
    at = data.rows["i"][inside]
    price[inside] = data.x[at, today[inside]] - data.x[at, data.t[inside]]
    keep = keep & np.isfinite(guess) & np.isfinite(price)
    line = JUMPS["10"]
    frame = {"latest": data.y >= line, "today": data.y - price >= line, "before": price >= line}
    weight = w.weights(data.c[keep], data.end[keep], data.rows["food"][keep])
    said, late = guess[keep] >= limit, data.wait[keep]
    got = {k: v[keep] for k, v in frame.items()}
    def shares(mask):
        share = lambda top, of: float(weight[mask & top & of].sum() / weight[mask & of].sum())
        every = np.ones(len(weight), bool)
        return {"forecasts": int(mask.sum()), "right from the latest price": share(got["latest"], said),
                "right from the forecast month": share(got["today"], said),
                "usual rate from the forecast month": share(got["today"], every),
                "already up by the forecast month": share(got["before"], said),
                "caught from the forecast month": share(said, got["today"])}
    return {"all": shares(late >= 0), **{f"{k} months late": shares(late == k) for k in np.unique(late)}}


def buyers(data, guess, cost):
    """Saving after inflation of buying three months ahead, in percent of what waiting would cost."""
    r = data.rows
    later = r["later_real"].astype(float)
    keep = np.isfinite(later) & np.isfinite(guess) & (data.end >= data.position(w.FINAL[0]))
    price = np.exp(np.clip(later, -w.CAP, w.CAP))  # target price for each unit of today's shelf price
    saved = price - (1 + cost)
    perfect, always = np.maximum(saved, 0), saved
    rule = np.where(np.exp(guess) > 1 + cost, saved, 0)
    known = np.where(np.isfinite(r["usual_10"]), 0.0, np.nan)
    pay, a, b, c, share = w.monthly(data, keep, price, rule + known, always, perfect, (np.exp(guess) > 1 + cost).astype(float))
    return pay, a, b, c, share


def ratio(pay, saved):
    ok = np.isfinite(pay) & np.isfinite(saved)
    return 100 * np.where(ok, saved, 0).sum(-1) / np.where(np.where(ok, pay, 0).sum(-1) > 0, np.where(ok, pay, 0).sum(-1), np.nan)


def world_ratio(pay, saved, draws=2000):
    who = w.scored(pay)
    pay, saved = pay[who], saved[who]
    used = np.flatnonzero(np.isfinite(pay).any(axis=0))
    pay, saved = pay[:, used[0]:used[-1] + 1], saved[:, used[0]:used[-1] + 1]
    rng = np.random.default_rng(w.SEED)
    results = []
    for when in w.circle(pay.shape[1], 12, draws, rng):
        pick = rng.integers(0, len(pay), len(pay))
        results.append(np.nanmean(ratio(pay[pick][:, when], saved[pick][:, when])))
    low, high = np.nanpercentile(results, [5, 95])
    return {"gain": float(np.nanmean(ratio(pay, saved))), "low": float(low), "high": float(high), "countries": int(who.sum())}


def report(folder):
    picked = json.loads(CHOICES.read_text())
    data = w.Data(folder)
    load = lambda key: np.load(w.store(folder, key)).astype(float)
    keep = data.between(w.FINAL)
    names = list(data.countries["iso3"])
    out = {"choices": picked, "final years": [w.FINAL[0], data.months[int(data.end[keep].max())]]}
    guesses = {t: load(f"final {t}") for t in (*JUMPS, "middle")}
    dev = {}
    for target in guesses:
        before = w.cached(folder, f"dev {target} {picked[target]['method']}", None)
        a, b = tables(data, target, before, data.between(w.DEV), base_of(picked, target))
        dev[target] = w.gain(a, b)
    country, foods = {}, {}
    for target, guess in guesses.items():
        a, b = tables(data, target, guess, keep, base_of(picked, target))
        out[target] = w.world(a, b)
        if target != "middle":
            for label, end in (("whole past", ""), ("recent rate", "_recent")):
                out[f"{target} against the {label}"] = w.world(*tables(data, target, guess, keep, end))
        country[target] = w.verdicts(names, a, b, dev[target])
        out[f"{target} verdicts"] = country[target]["verdict"].value_counts().to_dict()
        foods[target] = tables_by_food(data, target, guess, keep, base_of(picked, target))
    write_foods(data, names, country, foods)
    a, b = tables(data, "10", guesses["10"], keep)

    # Tests meant to break the main result.
    checks = {}
    for key, label in (("final 10 twin", "prices only"), ("final 10 momentum", "momentum"),
                       ("final 10 trend gap", "trend gap (ALPS idea)"), ("final 10 scrambled", "scrambled past")):
        checks[label] = w.world(*tables(data, "10", load(key), keep))
    checks["gain from outside drivers alone"] = w.world(tables(data, "10", load("final 10 twin"), keep)[1], b)
    checks["same season"] = w.world(*tables(data, "10", data.rows["same_10"].astype(float), keep))
    fold = np.full(len(data.y), np.nan)
    for k in range(FOLDS):
        part = load(f"final 10 unseen {k}")
        fold = np.where(np.isfinite(part), part, fold)
    checks["unseen country"] = w.world(*tables(data, "10", fold, keep))
    first, last = data.position(w.FINAL[0]), int(data.end[keep].max())
    wrong, passes = [], []
    for shift in SHIFTS:
        ta, tb = tables(data, "10", moved(data, guesses["10"], shift, first, last), keep)
        wrong.append(w.world(ta, tb))
        v = w.verdicts(names, ta, tb, dev["10"])["verdict"]
        passes.append(int((v == "works").sum()))
    checks["wrong time"] = {k: float(np.mean([r[k] for r in wrong])) for k in ("gain", "low", "high")}
    checks["wrong time"]["countries that pass, by shift"] = passes
    each = w.gain(a, b)
    checks["leave one country out"] = [float(np.nanmean(np.delete(each[w.scored(a)], k))) for k in range(int(w.scored(a).sum()))]
    checks["leave one country out"] = [min(checks["leave one country out"]), max(checks["leave one country out"])]
    years = {}
    for year in range(2023, 2027):
        drop = np.array([m.startswith(str(year)) for m in data.months])
        years[year] = float(np.nanmean(w.gain(np.where(drop, np.nan, a), b)[w.scored(a)]))
    checks["leave one year out"] = years
    moving = keep & (np.nan_to_num(data.rows["still"]) < 0.5)
    checks["without markets where most months show no change"] = w.world(*tables(data, "10", guesses["10"], moving))
    checks["shared move of five or more markets"] = {
        t: w.world(*common(data, t, guesses[t], keep, base_of(picked, t))) for t in guesses}
    out["trust picked on 2023 and 2024, scored on 2025 and 2026"] = trust_later(data, guesses["10"], dev["10"])
    long = w.verdicts(names, a, b, dev["10"], length=12)
    out["10 verdicts with 12-month blocks"] = long["verdict"].value_counts().to_dict()
    for name in ("equation, all", "equation, prices"):
        line = load(f"final 10 {name}")
        checks[name] = w.world(*tables(data, "10", line, keep))
        checks[f"the method against {name}"] = w.world(tables(data, "10", line, keep)[1], b)
    out["checks"] = checks

    happened = (data.y >= JUMPS["10"]).astype(float)
    calibration(data, guesses["10"], happened, keep).round(4).to_csv(w.RESULTS / "calibration-10.csv", index=False)
    calibration(data, guesses["25"], (data.y >= JUMPS["25"]).astype(float), keep).round(4).to_csv(w.RESULTS / "calibration-25.csv", index=False)
    out["counts"] = {"method": [counts(data, guesses["10"], happened, keep, x) for x in (1 / 3, 0.5)],
                     "usual rate": [counts(data, data.rows["usual_10"].astype(float), happened, keep, x) for x in (1 / 3, 0.5)]}

    out["counts from the forecast month"] = from_today(data, guesses["10"], keep)

    # Ranges.
    ranges = {q: load(f"final range {q}") for q in w.QUANTILES}
    stacked = np.sort(np.column_stack([ranges[q] for q in w.QUANTILES]), axis=1)
    pin_a = sum(w.pinball(w.simple_ranges(data, q, w.FINAL), data.y, q) for q in w.QUANTILES)
    pin_b = sum(w.pinball(stacked[:, k], data.y, q) for k, q in enumerate(w.QUANTILES))
    ra, rb = w.monthly(data, keep, pin_a, pin_b)
    inside = {}
    for label, lo, hi in (("50", 1, 2), ("90", 0, 3)):
        hit = ((data.y >= stacked[:, lo]) & (data.y <= stacked[:, hi])).astype(float)
        hit[~np.isfinite(stacked[:, lo])] = np.nan
        table = w.monthly(data, keep, hit)[0]
        good = w.scored(table)
        per = np.nanmean(table[good], axis=1)
        inside[label] = {"mean": float(per.mean()), "lowest": float(per.min()), "highest": float(per.max())}
    out["ranges"] = {"against past changes": w.world(ra, rb), "inside": inside}

    # Worth to a buyer.
    guess = load("final buyer")
    out["buyer"] = {}
    for cost in COSTS:
        pay, rule, always, perfect, acted = buyers(data, guess, cost)
        out["buyer"][f"cost {cost:.0%}"] = {"rule": world_ratio(pay, rule), "always": world_ratio(pay, always),
                                         "perfect": world_ratio(pay, perfect), "rule minus always": world_ratio(pay, rule - always),
                                         "share of months bought ahead": float(np.nanmean(acted[w.scored(pay)]))}
        if cost == 0.05:
            zero = pay * 1.0
            value = w.verdicts(names, zero, zero - rule)  # saving as a share of what waiting costs
            value["always"], value["perfect"] = ratio(pay, always), ratio(pay, perfect)
            value.to_csv(w.RESULTS / "buyers.csv", index=False, float_format="%.3f")
            out["buyer"]["verdicts"] = value["verdict"].value_counts().to_dict()
    full = country["10"].merge(country["25"], on="iso3", suffixes=("_10", "_25")).merge(
        country["middle"].add_suffix("_middle"), left_on="iso3", right_on="iso3_middle").drop(columns="iso3_middle")
    full = data.countries.merge(full, on="iso3")

    # After general inflation.
    real = w.Data(folder, real=True)
    keep = real.between(w.FINAL)
    for target in ("10", "middle"):
        a, b = tables(real, target, load(f"real {target}"), keep)
        out[f"{target} after inflation"] = w.world(a, b)
        v = w.verdicts(names, a, b)
        out[f"{target} after inflation verdicts"] = v["verdict"].value_counts().to_dict()
        full[f"gain_{target}_real"], full[f"verdict_{target}_real"] = v["gain"], v["verdict"]
    full.to_csv(w.RESULTS / "countries.csv", index=False, float_format="%.3f")
    (w.RESULTS / "final.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    centres(folder)
    print(json.dumps(out, indent=1, default=float))


def main(argv=None):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["choose", "run", "report"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--only")
    args = parser.parse_args(argv)
    if args.command == "choose":
        print(json.dumps(choose(args.folder), indent=1))
    elif args.command == "run":
        run(args.folder, args.only)
    else:
        report(args.folder)


if __name__ == "__main__":
    main()

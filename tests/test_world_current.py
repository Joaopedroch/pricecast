"""Offline tests for the study of the current price. All prices here are invented."""

import sys
import types
import unittest
import warnings
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
except ModuleNotFoundError as exc:
    if exc.name not in {"numpy", "pandas"}:
        raise
    raise unittest.SkipTest("The study of the current price needs NumPy and pandas") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import world_current as wc  # noqa: E402
import world_warnings as w  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
MONTHS = [str(m) for m in pd.period_range("2005-01", "2016-12", freq="M")]
WAITS = (0, 1, 2, 3)


def world(seed=1):
    """Four countries with delays of 0 to 3 months, two foods and three markets each."""
    rng = np.random.default_rng(seed)
    size = len(MONTHS)
    x = np.cumsum(rng.normal(0.01, 0.06, (24, size)), axis=1) + 3
    x[rng.random(x.shape) < 0.05] = np.nan
    series = pd.DataFrame({"iso3": np.repeat(["AAA", "BBB", "CCC", "DDD"], 6), "commodity_id": [1, 1, 1, 2, 2, 2] * 4,
                           "commodity": (["Maize"] * 3 + ["Oil (palm)"] * 3) * 4,
                           "category": (["cereals and tubers"] * 3 + ["oil and fats"] * 3) * 4})
    countries = pd.DataFrame({"iso3": ["AAA", "BBB", "CCC", "DDD"], "wait": WAITS, "live": True})
    prices = {k: np.cumsum(rng.normal(0, 0.05, size)) + 5 for k in ("Palm oil", "Soybean oil", "Maize")}
    places = {"AAA": [0, 0], "BBB": [1, 1], "CCC": [2, 0], "DDD": [3, 1]}
    return x, series, countries, prices, places


def inputs(x, series, countries, prices, places):
    return wc.extra(x, series, countries, MONTHS, prices, places)


def rows(x, series, countries, keep=None):
    """A small stand-in for the rows that the models read."""
    data = object.__new__(wc.Current)
    i, t = np.nonzero(np.isfinite(x))
    if keep is not None:
        i, t = i[keep(i, t)], t[keep(i, t)]
    data.x, data.series, data.countries, data.months = x, series, countries, MONTHS
    data.c = np.unique(series["iso3"], return_inverse=True)[1][i]
    data.t, data.wait = t, countries["wait"].to_numpy()[data.c]
    data.now, data.end = t + data.wait, t + data.wait + 3
    data.year = np.array([int(m[:4]) for m in MONTHS] + [2017] * 6)[data.now]
    data.rows = {"i": i, "food": series["commodity_id"].to_numpy()[i], "level": np.zeros(len(i)), "gap": np.zeros(len(i)),
                 "a": x[i, t]}
    data.gap = data.price(data.now) - data.price(data.t)
    return data


class NothingFromTheFuture(unittest.TestCase):
    def test_inputs_ignore_what_was_not_published(self):
        today = 110
        old, new = world(), world()
        for i, iso3 in enumerate(new[1]["iso3"]):
            wait = WAITS[["AAA", "BBB", "CCC", "DDD"].index(iso3)]
            new[0][i, today - wait + 1:] += 1.5  # prices this country has not published by today
        for series in new[3].values():
            series[today:] += 3  # world prices are used up to the month before
        before, after = inputs(*old), inputs(*new)
        for c, wait in enumerate(WAITS):
            at = slice(6 * c, 6 * c + 6)
            for name in wc.FRESH:
                np.testing.assert_allclose(before[name][at, today - wait], after[name][at, today - wait], err_msg=f"{name}, delay {wait}")

    def test_inputs_do_use_fresher_neighbours(self):
        today = 110
        old, new = world(), world()
        new[0][:6, today] += 1.5  # AAA has no delay, so DDD can see this
        before, after = inputs(*old), inputs(*new)
        self.assertTrue((np.abs(before["near_since"][18:21, today - 3] - after["near_since"][18:21, today - 3]) > 0.01).all())

    def test_models_learn_only_from_published_outcomes(self):
        x, series, countries, _, _ = world()
        data = rows(x, series, countries)
        ask = data.now == MONTHS.index("2014-06")
        guess = lambda y: wc.refit(data, y, data.now, ask, ["a"], "line", chance=False)[ask]
        y = data.gap.copy()
        late = data.now + data.wait > MONTHS.index("2014-01")
        changed = np.where(late, y + 5, y)
        np.testing.assert_allclose(guess(y), guess(changed))
        early = np.where(~late, y + 5, y)
        self.assertGreater(np.abs(guess(y) - guess(early)).min(), 0.5)  # misses are capped

    def test_a_country_left_out_teaches_nothing(self):
        x, series, countries, _, _ = world()
        data = rows(x, series, countries)
        ask = data.year == 2014
        guess = lambda y: wc.refit(data, y, data.now, ask, ["a"], "line", chance=False, folds=data.c)
        changed = np.where(data.c == 2, data.gap + 5, data.gap)
        same = ask & (data.c == 2)
        np.testing.assert_allclose(guess(data.gap)[same], guess(changed)[same])


class InPlace(unittest.TestCase):
    def test_true_move_gives_the_true_inputs(self):
        x, series, countries, _, _ = world()
        data = rows(x, series, countries)
        r = wc.in_place(data, data.gap).rows
        now = data.price(data.now)
        for k in (3, 6, 12):
            month = data.now - k
            true = np.full(len(now), np.nan)
            ok = month >= 0
            true[ok] = now[ok] - x[data.rows["i"][ok], month[ok]]
            np.testing.assert_allclose(r[f"own_{k}_now"], true)


class Season(unittest.TestCase):
    def test_only_moves_that_ended_count(self):
        x = np.arange(60, dtype=float)[None]
        total, count = wc.from_season(x, 2, 3)
        self.assertEqual(count[0, 30], 2)  # moves that began in months 20 and 8
        self.assertEqual(total[0, 30], 28)
        self.assertEqual(wc.from_season(x, 10, 3)[1][0, 30], 2)  # the move of month 28 has not ended by month 30


if __name__ == "__main__":
    unittest.main()

"""Offline tests for the worldwide 90-day warnings. All prices here are invented."""

import sys
import unittest
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import world_forecast as wf  # noqa: E402
import world_inputs as wi  # noqa: E402
import world_page as wp  # noqa: E402
import world_warnings as ww  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)
MONTHS = [str(m) for m in pd.period_range("2005-01", "2015-12", freq="M")]
OUTCOMES = {"y", "real", "later", "later_real"}


def inputs(seed=1):
    rng = np.random.default_rng(seed)
    n, size = 6, len(MONTHS)
    x = np.cumsum(rng.normal(0.01, 0.06, (n, size)), axis=1) + 3
    x[rng.random((n, size)) < 0.05] = np.nan
    info = pd.DataFrame({"commodity_id": [1, 1, 1, 2, 2, 2], "commodity": ["Maize"] * 3 + ["Oil (palm)"] * 3,
                         "category": ["cereals and tubers"] * 3 + ["oil and fats"] * 3})
    line = lambda: np.cumsum(rng.normal(0, 0.05, size)) + 5
    names = ["Palm oil", "Soybean oil", "Maize", "Crude oil, average"]
    return {"x": x, "rate": np.tile(line(), (n, 1)), "info": info, "world": {k: line() for k in names},
            "rain": (np.exp(line()), np.exp(line())), "green": rng.random(size), "cpi": line()}


def features(d, wait):
    f, parts, h = wi.country(d["x"], d["rate"], d["info"], MONTHS, d["world"], d["rain"], d["green"], d["cpi"], wait)
    return f, parts, h


class NoLookingAhead(unittest.TestCase):
    """Change everything that was not yet published. No input of the model may move."""

    def check(self, wait):
        base = 100
        old, new = inputs(), inputs()
        new["x"][:, base + 1:] += 1.5
        new["rate"][:, base + 1:] -= 2
        for key in new["world"]:
            new["world"][key][base + wait:] += 3
        for series in (*new["rain"], new["green"]):
            series[base + wait:] *= 7
        new["cpi"][base + 1:] += 4
        a, parts_a, h = features(old, wait)
        b, parts_b, _ = features(new, wait)
        self.assertEqual(h, 3 + wait)
        for name in a:
            if name not in OUTCOMES:
                np.testing.assert_allclose(a[name][:, : base + 1], b[name][:, : base + 1], err_msg=name)
        for name in ("10", "25"):
            np.testing.assert_allclose(parts_a[name][0][:, : base + 1], parts_b[name][0][:, : base + 1])
            same_a, same_b = (wi.same_months(p[name][1], h)[0][:, : base + 1] for p in (parts_a, parts_b))
            np.testing.assert_allclose(same_a, same_b)
        self.assertFalse(np.allclose(a["y"][:, base], b["y"][:, base], equal_nan=True))

    def test_every_delay(self):
        for wait in range(4):
            with self.subTest(wait=wait):
                self.check(wait)


class Arithmetic(unittest.TestCase):
    def test_lag_looks_back_and_ahead(self):
        x = np.array([[1.0, 2, 3, 4]])
        np.testing.assert_array_equal(wi.lag(x, 1), [[np.nan, 1, 2, 3]])
        np.testing.assert_array_equal(wi.lag(x, -1), [[2, 3, 4, np.nan]])

    def test_trend_gap_is_zero_on_a_seasonal_trend(self):
        t = np.arange(120)
        x = (0.01 * t + 0.1 * np.sin(2 * np.pi * t / 12))[None]
        self.assertLess(np.nanmax(np.abs(wi.trend_gap(x))), 0.05)
        x[0, 110] += 0.5
        self.assertGreater(wi.trend_gap(x)[0, 110], 3)

    def test_delay(self):
        x = np.zeros((10, 24))
        x[3:, -2] = np.nan
        x[:, -1] = np.nan
        months = MONTHS[:24]
        self.assertEqual(wi.delay(x, months), (1, True))
        x[2:, -2] = np.nan
        self.assertEqual(wi.delay(x, months), (2, True))
        x[:, -5:] = np.nan
        self.assertEqual(wi.delay(x, months), (1, False))

    def test_unconfirmed_change_of_currency_is_dropped(self):
        series = pd.DataFrame({"iso3": ["AAA"], "currency": ["NEW"]})
        months = MONTHS[:12]
        x = np.full((1, 12), np.log(100.0))
        fixed = wi.unconfirmed(x, series, months, [("AAA", "NEW", months[-2], 10.0)])
        np.testing.assert_allclose(np.exp(fixed[0, :10]), 10)
        self.assertTrue(np.isnan(fixed[0, 10:]).all())
        kept = wi.unconfirmed(x, series, months, [("AAA", "NEW", months[4], 10.0)])
        np.testing.assert_array_equal(kept, x)


class Scores(unittest.TestCase):
    def test_foods_weigh_the_same(self):
        w = ww.weights(np.zeros(4, int), np.zeros(4, int), np.array([1, 1, 1, 2]))
        np.testing.assert_allclose(w, [1 / 6, 1 / 6, 1 / 6, 1 / 2])

    def test_gain(self):
        self.assertAlmostEqual(float(ww.gain(np.array([2.0, 2, np.nan]), np.array([1.0, 1, 5]))), 50)

    def test_equation_finds_the_chance(self):
        rng = np.random.default_rng(0)
        z = rng.normal(size=(20000, 2))
        p = 1 / (1 + np.exp(-(z[:, 0] - 1)))
        guess = ww.Line(True).fit(z, (rng.random(20000) < p).astype(float), np.ones(20000)).predict(z)
        self.assertLess(np.abs(guess - p).mean(), 0.02)

    def test_verdict_false_alarms(self):
        """With no real skill, few countries should pass."""
        rng = np.random.default_rng(3)
        base = np.ones((200, 48))
        drift = np.repeat(rng.normal(0, 0.3, (200, 12)), 4, axis=1)
        found = ww.verdicts([str(k) for k in range(200)], base, base + drift)["verdict"]
        self.assertLess((found == "works").mean(), 0.05)
        real = ww.verdicts([str(k) for k in range(200)], base, base * 0.7 + drift)["verdict"]
        self.assertGreater((real == "works").mean(), 0.5)


class Files(unittest.TestCase):
    def test_names_are_unique(self):
        series = pd.DataFrame({"iso3": ["A", "A", "B"], "commodity": ["Rice"] * 3, "unit": ["KG"] * 3,
                               "market": ["Town"] * 3, "market_id": [1, 2, 3], "currency": ["X"] * 3})
        self.assertEqual(wf.products(series).tolist(), ["Rice, KG, Town (1, X)", "Rice, KG, Town (2, X)", "Rice, KG, Town"])

    def test_digits(self):
        self.assertEqual([wf.digits(v) for v in (1234567.0, 12.3456, 0.01234)], ["1235000", "12.35", "0.01234"])

    def test_months(self):
        self.assertEqual(wf.later("2026-12", 3), "2027-03")

    def test_map_keeps_east_to_the_right_and_north_on_top(self):
        self.assertLess(wp.project(0, 0)[0], wp.project(10, 0)[0])
        self.assertLess(wp.project(0, 10)[1], wp.project(0, 0)[1])

    def test_forecasts_on_record_make_sense(self):
        """Every committed file: ordered ranges, possible chances, and plain guesses where nothing passed."""
        folder = Path(__file__).resolve().parents[1] / "forecasts"
        files = sorted(folder.glob("world-20??-??/*.csv"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(path.name):
                rows = pd.read_csv(path)
                self.assertFalse(rows["product"].duplicated().any())
                ranges = rows[["q05", "q25", "q50", "q75", "q95"]].to_numpy()
                self.assertTrue((np.diff(ranges, axis=1) >= 0).all())
                self.assertTrue((rows["prob_jump_25pct"] <= rows["prob_jump_10pct"] + 1e-9).all())
                self.assertTrue(rows["prob_jump_10pct"].between(0, 1).all())
                plain = rows[rows["chance_from"] == "usual rate"]
                self.assertTrue(np.allclose(plain["prob_jump_10pct"], plain["usual_10pct"]))
                still = rows[rows["price_from"] == "no change"]
                self.assertTrue(np.allclose(still["price"], still["latest_price"], rtol=1e-3))


if __name__ == "__main__":
    unittest.main()

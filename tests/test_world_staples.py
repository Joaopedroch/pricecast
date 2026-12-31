"""Offline tests. Every price here is invented."""

import sys
import unittest
from pathlib import Path

try:
    import numpy as np
    import pandas as pd
except ModuleNotFoundError as exc:
    if exc.name not in {"numpy", "pandas"}:
        raise
    raise unittest.SkipTest("The world staples study needs NumPy and pandas") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import world_chart as chart
import world_prices as prices
import world_staples as tool


def invented(seasonal=0.0, trend=0.0, noise=0.02, countries=4, markets=4, seed=1):
    """Two foods in a few markets of made-up countries, 2005-01 to 2026-12."""
    rng = np.random.default_rng(seed)
    months = [str(m) for m in pd.period_range("2005-01", "2026-12", freq="M")]
    t = np.arange(len(months))
    rows, tables = [], []
    for c in range(countries):
        for food in (1, 2):
            shared = np.cumsum(rng.normal(trend, noise, len(t)))
            wave = seasonal * np.sin(2 * np.pi * (t + 5 * food) / 12)
            for market in range(markets):
                rows.append((f"C{c}", market, food, "KG", "XXX", "Retail", "Town", "Maize", "cereals"))
                tables.append(3 + shared + wave + rng.normal(0, noise / 4, len(t)))
    names = [*prices.KEYS, "market", "commodity", "category"]
    x = np.array(tables)
    return pd.DataFrame(rows, columns=names), months, x, np.zeros_like(x), []


class Prices(unittest.TestCase):
    def test_new_currency_unit_is_undone(self):
        x = np.log(np.tile([1000.0, 1100, 1.2, 1.3], (3, 1)))
        fixed, moves = prices.rebase(x)
        self.assertEqual([t for t, _ in moves], [2])
        self.assertTrue(np.allclose(np.diff(fixed[0])[1], 0))
        self.assertTrue(np.allclose(np.exp(fixed[:, 2:]), [1.2, 1.3]))

    def test_new_unit_after_a_gap_is_found(self):
        x = np.log(np.tile([1000.0, np.nan, 1.0, 1.1], (3, 1)))
        self.assertEqual([t for t, _ in prices.rebase(x)[1]], [2])

    def test_one_bad_price_is_left_alone(self):
        x = np.log(np.ones((4, 5)))
        x[0, 2] = np.log(1000)
        self.assertEqual(prices.rebase(x)[1], [])


class Rows(unittest.TestCase):
    def test_guesses_do_not_see_the_future(self):
        _, _, x, rate, _ = invented(seasonal=0.1, countries=1)
        foods = np.repeat([1, 2], 4)
        now = 150
        changed = x.copy()
        changed[:, now + 1 :] = np.random.default_rng(3).normal(0, 5, changed[:, now + 1 :].shape)
        for relative in (False, True):
            a, b = (tool.country_rows(v, rate, foods, relative=relative) for v in (x, changed))
            for name in (*tool.FEATURES, "season_raw", "years", "swing", "inflation", "year_ago"):
                one, two = a[name][a["t"] <= now], b[name][b["t"] <= now]
                self.assertTrue(np.array_equal(one, two, equal_nan=True), name)

    def test_yearly_refit_uses_only_known_targets(self):
        data = invented(seasonal=0.05)
        rows = tool.collect(data, ["C0", "C1"])
        year = 2018
        late = rows["t"] + tool.AHEAD >= data[1].index(f"{year}-01")
        broken = {**rows, "y": np.where(late, 99.0, rows["y"])}
        _, a = tool.pooled(rows, rows, data[1], False)
        _, b = tool.pooled(broken, rows, data[1], False)
        self.assertTrue(np.allclose(a[year], b[year]))
        self.assertFalse(np.allclose(a[year + 1], b[year + 1]))

    def test_seasonal_change_matches_a_count_by_hand(self):
        change = np.arange(60.0)
        mean, _, years = tool.seasonal(change, 3)
        t = 50  # earlier windows end at t+3-12k: 41, 29, 17, 5
        self.assertEqual(years[t], 4)
        self.assertEqual(mean[t], (41 + 29 + 17 + 5) / 4)


class Score(unittest.TestCase):
    def gains(self, **options):
        data = invented(**options)
        names = ["C0", "C1", "C2", "C3"]
        rows = tool.collect(data, names)
        guesses = {"today": np.zeros(len(rows["y"])), "seasonal": tool.season_guess(rows, False, 3)}
        guesses["pooled"] = tool.cross_fit(rows, data[1], True, folds=2)
        keep = tool.scored(rows, data[1])
        tables = tool.monthly(rows, tool.losses(rows, guesses), keep)
        return {n: float(np.mean(tool.gain(tables["today"], tables[n]))) for n in ("seasonal", "pooled")}

    def test_a_real_season_is_found(self):
        found = self.gains(seasonal=0.15)
        self.assertGreater(found["seasonal"], 50)
        self.assertGreater(found["pooled"], 50)

    def test_a_random_walk_gives_no_gain(self):
        found = self.gains(noise=0.05)
        self.assertLess(found["seasonal"], 1)
        self.assertLess(found["pooled"], 3)

    def test_forecasts_can_be_scored(self):
        data = invented(seasonal=0.15, countries=2)
        series, months, x, _, _ = data
        x[0, -1] = np.nan  # one series ends a month early
        choice = {"method": "pooled", "absolute": False}
        made, known = tool.forecast(data, choice, ["C0", "C1"], tool.TARGETS, "2026-09", markets=3)
        self.assertEqual(len(made), 2 * 2 * 3 * 3)
        self.assertEqual(len({(r[1], r[0]) for r in made}), len(made))
        latest = {}
        for name, month, _ in known:
            latest[name] = max(month, latest.get(name, ""))
        self.assertLessEqual(set(latest.values()), {"2026-11", "2026-12"})
        base = pd.DataFrame(known, columns=["product", "month", "price"])
        base.insert(2, "published", "2026-12-30")
        row = {**series.loc[5].to_dict(), "month": "2027-02", "price": 21.5}
        table = tool.outcomes(pd.DataFrame([row]), set(base["product"]), base, tool.TARGETS, "2027-04-01")
        self.assertEqual(table.iloc[-1].tolist()[1:], ["2027-02", "2027-04-01", "21.5"])

    def test_countries_weigh_the_same(self):
        w = tool.weights(np.array([0, 0, 0, 1]), np.zeros(4, int), np.array([1, 1, 2, 1]))
        self.assertEqual(w.tolist(), [0.25, 0.25, 0.5, 1.0])

    def test_split_is_fixed_and_complete(self):
        names = [f"C{n:02d}" for n in range(9)]
        a, b = tool.split(names)
        self.assertEqual(sorted(a + b), names)
        self.assertEqual((a, b), tool.split(names[::-1]))

    def test_local_crops(self):
        for name, answer in {
            "Maize (white)": True, "Rice (imported)": False, "Rice (local)": True,
            "Maize flour": False, "Oil (groundnut)": False, "Rice": False, "Beans (niebe)": True,
        }.items():
            self.assertEqual(tool.is_local(name), answer, name)

    def test_chart_shows_every_country(self):
        row = {"iso3": "NER", "gain": "5", "low": "1", "high": "9", "verdict": "beats"}
        other = {"iso3": "BTN", "gain": "-3", "low": "", "high": "", "verdict": "too short"}
        image = chart.draw([other, row], {"gain": 1.0, "low": 0.5, "high": 1.5})
        self.assertLess(image.index(">Niger<"), image.index(">Bhutan<"))
        self.assertIn("beats: 1", image)


if __name__ == "__main__":
    unittest.main()

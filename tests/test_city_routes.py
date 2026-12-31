import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
if np is not None:
    import city_routes as routes


@unittest.skipIf(np is None, "needs numpy")
class CityRoutes(unittest.TestCase):
    def made_up(self, warning=0.0, cities=5, foods=1, years=18):
        """Invented prices. With a warning, every city repeats part of city 0's last change."""
        dice = np.random.default_rng(4)
        size = 12 * years
        moves = dice.normal(0, 0.03, (cities, foods, size)) + dice.normal(0, 0.02, (1, foods, size))
        moves[1:, :, 1:] += warning * moves[:1, :, :-1]
        months = [f"{2005 + m // 12}-{m % 12 + 1:02d}" for m in range(size)]
        return np.cumsum(moves, axis=2), months

    def gain(self, panel):
        leaders = routes.best(routes.past_gains(panel))
        alone, helped = panel.forecasts(), panel.forecasts(leaders)
        return leaders, np.abs(alone - panel.target) - np.abs(helped - panel.target)

    def save_pages(self, folder, prices, months):
        for c, city in enumerate(prices):
            rows = []
            for m, month in enumerate(months):
                price = dict(zip(routes.FOODS, city[:, m]))
                cells = [f"{10 * np.exp(price[c]):.2f}".replace(".", ",") if c in price else "-" for c in routes.dieese.COLS]
                rows.append(f"<tr><td>{month[5:]}-{month[:4]}</td>" + "".join(f"<td>{x}</td>" for x in cells) + "</tr>")
            Path(folder, f"city-{c}.html").write_text(f"<table>{''.join(rows)}</table>", encoding="utf-8")

    def printed(self, function, *args, **options):
        out = io.StringIO()
        with redirect_stdout(out):
            function(*args, **options)
        return out.getvalue()

    # What goes into a forecast

    def test_mean_of_the_others_leaves_the_city_out(self):
        values = np.array([[1.0, np.nan], [2.0, 5.0], [6.0, 7.0]])
        np.testing.assert_allclose(routes.others_mean(values), [[4, 6], [3.5, 7], [1.5, 5]])
        self.assertTrue(np.isnan(routes.others_mean(np.array([[1.0], [np.nan]]))[0, 0]))

    def test_inputs(self):
        prices = np.array([[[1.0, 2, 4, 8]], [[0.0, 1, 1, 3]], [[0.0, 3, 6, 6]]])
        panel = routes.Panel(prices, ["2005-01", "2005-02", "2005-03", "2005-04"])
        # Last change, the one before, mean change of the others, distance, city 2's change net of the others
        np.testing.assert_allclose(panel.inputs(0, 0, [2])[3], [1, 4, 2, 1, 8 - 4.5, 0 - 3])
        np.testing.assert_allclose(panel.inputs(0, 0, [2], pieces=2)[3], [1, 4, 2, 0])

    def test_target_and_last_year(self):
        prices, months = self.made_up()
        panel = routes.Panel(prices, months, ahead=3)
        self.assertAlmostEqual(panel.target[2, 0, 10], prices[2, 0, 13] - prices[2, 0, 10])
        self.assertTrue(np.isnan(panel.target[2, 0, -3:]).all())
        self.assertAlmostEqual(panel.year_ago[2, 0, 20], prices[2, 0, 11] - prices[2, 0, 20])
        self.assertEqual(panel.year[months.index("2014-10")], 2015)

    # Nothing from the future

    def test_leaders_are_chosen_before_the_test_years(self):
        prices, months = self.made_up(warning=0.3)
        for ahead, first_unknown in ((1, "2015-01"), (3, "2014-11")):
            changed = prices.copy()
            changed[:, :, months.index(first_unknown) :] = 0
            before, after = (routes.past_gains(routes.Panel(p, months, ahead)) for p in (prices, changed))
            np.testing.assert_array_equal(before, after)

    def test_forecast_ignores_later_prices(self):
        prices, months = self.made_up(warning=0.3)
        for ahead in (1, 3):
            made = months.index("2019-01") - ahead  # the first forecast for 2019
            changed = prices.copy()
            changed[:, :, made + 1 :] = 0
            before, after = (routes.Panel(p, months, ahead).forecast(1, 0, [0]) for p in (prices, changed))
            np.testing.assert_array_equal(before[: made + 1], np.r_[after[:made], before[made]])
            weights = []
            for p in (prices, changed):
                panel = routes.Panel(p, months, ahead)
                past = panel.known_before(2019) & ~np.isnan(panel.inputs(1, 0, [0])).any(axis=1)
                weights.append(routes.fit(panel.inputs(1, 0, [0])[past], panel.target[1, 0][past]))
            np.testing.assert_array_equal(*weights)

    def test_correction_uses_only_known_outcomes(self):
        prices, months = self.made_up()
        end = months.index("2016-06")
        changed = prices.copy()
        changed[:, :, end + 1 :] = 0
        signal = routes.Panel(prices, months).national
        zero = np.zeros_like(prices)
        before, after = (routes.correct(zero, routes.Panel(p, months, 3), signal) for p in (prices, changed))
        self.assertFalse(np.isnan(before[:, :, end]).any())
        np.testing.assert_array_equal(before[:, :, : end + 1], after[:, :, : end + 1])

    def test_correction_finds_the_missing_part(self):
        prices, months = self.made_up()
        panel = routes.Panel(prices, months, 3)
        forecast = panel.target - 0.01 - 0.5 * panel.national
        fixed = routes.correct(forecast, panel, panel.national)[:, :, 100:-3]
        np.testing.assert_allclose(fixed, panel.target[:, :, 100:-3], atol=1e-9)

    # What is measured

    def test_finds_a_city_that_warns_the_others(self):
        leaders, gain = self.gain(routes.Panel(*self.made_up(warning=0.6)))
        self.assertEqual(leaders[1:, 0, 0].tolist(), [0, 0, 0, 0])
        self.assertGreater(routes.interval(gain)[0], 0)

    def test_no_warning_no_gain(self):
        _, gain = self.gain(routes.Panel(*self.made_up()))
        self.assertLess(routes.interval(gain)[0], 0)

    def test_range_covers_90_percent(self):
        noise = np.random.default_rng(2).normal(0, 1, (1, 1, 600))
        low, high = routes.interval(noise)
        self.assertAlmostEqual(high - low, 2 * 1.645 / 600**0.5, delta=0.02)

    def test_range_draws_months_in_blocks(self):
        months_in_turn = np.tile([1.0, -1.0], 60)[None, None]
        np.testing.assert_allclose(routes.interval(months_in_turn), [0, 0], atol=1e-12)

    def test_jumps_shocks_and_warnings(self):
        rise = np.full((3, 1, 40), np.log(1.09))
        for city, month in ((0, 10), (0, 11), (1, 11), (2, 30)):
            rise[city, 0, month] = np.log(1.10)
        panel = routes.Panel(np.zeros((3, 1, 40)), ["2020-01"] * 40)
        panel.target = rise
        jumps = routes.Jumps(panel, np.ones_like(rise, bool))
        self.assertEqual([(food, run.tolist()) for food, run in jumps.shocks], [(0, [10, 11]), (0, [30])])
        self.assertEqual(np.argwhere(jumps.first)[:, [0, 2]].tolist(), [[0, 10], [2, 30]])
        self.assertEqual(np.argwhere(jumps.spread)[:, [0, 2]].tolist(), [[1, 11]])
        self.assertEqual(np.argwhere(jumps.again)[:, [0, 2]].tolist(), [[0, 11]])
        score = np.random.default_rng(3).random(rise.shape)
        score[1, 0, 11] = 2
        score[0, 0, 10:12] = score[2, 0, 30] = -1
        self.assertEqual(jumps.caught(score), (1, 0, 1, 0, 1))
        self.assertEqual((jumps.warned(score) & ~jumps.all).sum(), 6)  # 5% of 116

    def test_each_year_is_forecast_with_the_others(self):
        error = routes.error_by_year(np.ones((4, 1)), np.array([0.0, 0, 1, 1]), np.array([1, 1, 2, 2]))
        self.assertAlmostEqual(error, 1)

    def test_periods(self):
        early, late = routes.by_period(np.array([[[1.0, 3, 10]]]), np.array([2019, 2020, 2021]))
        self.assertEqual((early[0, 0], late[0, 0]), (2, 10))

    def test_one_capital_per_food_does_not_warn_itself(self):
        gains = np.zeros((3, 2, 3))
        gains[:, 0, 1] = gains[:, 1, 2] = 1
        gains[range(3), :, range(3)] = -np.inf
        leader, same = routes.one_per_food(gains)
        self.assertEqual((leader.tolist(), same), ([1, 2], [[[1], [2]], [[], [2]], [[1], []]]))

    def test_comparison_with_random_capitals(self):
        gains = np.tile(np.arange(5.0), (5, 2, 1))
        for c in range(5):
            gains[c, :, c] = np.nan
        self.assertEqual(routes.beats_random(gains, np.array([[[4]] * 2] * 4 + [[[3]] * 2])), 1)
        self.assertEqual(routes.beats_random(gains, np.array([[[1]] * 2] + [[[0]] * 2] * 4)), 0)

    def test_gain_of_each_route(self):
        panel = routes.Panel(*self.made_up(warning=0.6))
        alone = panel.forecasts()
        gains = routes.route_gains(panel, alone, ~np.isnan(alone + panel.target))
        self.assertTrue((gains[1:, 0, 0] > 0).all())
        self.assertTrue(np.isnan(gains[1, 0, 1]))

    def test_gain_is_positive_when_the_forecast_improves(self):
        panel = routes.Panel(*self.made_up())
        text = self.printed(routes.compare, panel, [("far", panel.target + 0.02), ("near", panel.target + 0.01)])
        self.assertIn("| near | 1.00% | +1.000 | +1.000 to +1.000 |", text)

    def test_forecasts_are_compared_on_the_same_months(self):
        panel = routes.Panel(*self.made_up())
        gap = panel.target.copy()
        gap[0, 0, 50:60] = np.nan
        text = self.printed(routes.compare, panel, [("all", panel.target), ("some", gap)])
        self.assertIn(f"{(~np.isnan(gap)).sum()} forecasts", text)

    # The commands

    def test_past_v2_is_relative_to_the_price_of_the_day_and_kept(self):
        prices, months = self.made_up(cities=3, foods=len(routes.FOODS))
        row = {"made": "2010-05", "product": "Rice", "forecast": 12.0, "prob": None, "actual": 1}
        with tempfile.TemporaryDirectory() as folder:
            args = (folder, "upstream", ["a", "b", "c"], months, prices)
            with patch.object(routes.dieese, "backtest_city_v2", return_value=[row]) as run:
                routes.past_v2(*args)
                change, chance = routes.past_v2(*args)
            self.assertEqual(run.call_count, 3)
        spot = (1, routes.FOODS.index("Arroz"), months.index("2010-05"))
        self.assertAlmostEqual(change[spot], np.log(12) - prices[spot])
        self.assertEqual((~np.isnan(change)).sum(), 3)
        self.assertTrue(np.isnan(chance).all())

    def test_commands_read_saved_pages(self):
        prices, months = self.made_up(warning=0.6, cities=4, foods=len(routes.FOODS), years=17)
        others = routes.Panel(prices, months).national

        def v2(page, upstream, first):
            """Knows the future price, but leaves out the last change in the other capitals."""
            c = int(page.stem[-1])
            return [
                {
                    "made": months[m],
                    "product": routes.dieese.ENGLISH[food],
                    "forecast": 10 * np.exp(prices[c, f, m + 3] - others[c, f, m]),
                    "prob": 0.1 + m % 7,
                }
                for f, food in enumerate(routes.FOODS)
                for m in range(48, len(months) - 3)
            ]

        with tempfile.TemporaryDirectory() as folder:
            self.save_pages(folder, prices, months)
            names, read, loaded = routes.load(folder)
            self.assertEqual((names[0], read), ("city-0", months))
            np.testing.assert_allclose(loaded, prices + np.log(10), atol=0.02)
            report = self.printed(routes.report, folder, draws=20)
            check = self.printed(routes.check, folder)
            with patch.object(routes.dieese, "backtest_city_v2", side_effect=v2):
                report_v2 = self.printed(routes.report_v2, folder, "upstream")
        self.assertIn("+ the average change in the other 3 capitals", report)
        self.assertRegex(report, r"\+ the capital with the best record \| [\d.]+% \| \+")
        self.assertIn("Coffee: city-0, Soybean oil: city-0, Beef: city-0", check)
        # Planted routes add to the gain, and more so when the part repeated is larger
        planted = [float(x) for x in re.findall(r"^\| 20 \| \d+% \| \d+ \| ([+-][\d.]+) ", check, re.M)]
        self.assertGreater(planted[1], planted[0])
        # The missing part is found, and the change of 12 months before does not replace it
        self.assertRegex(report_v2, r"\| 2015 on \|.*\| \+[\d.]+ \| \+")
        self.assertRegex(report_v2, r"\| Check: .*\| -[\d.]+ to")
        self.assertIn("| v2's own chance of a jump, 2017 on |", report_v2)


if __name__ == "__main__":
    unittest.main()

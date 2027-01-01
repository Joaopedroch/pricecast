"""Offline tests for the scores of the study of the current price. All numbers here are invented."""

import sys
import types
import unittest
from pathlib import Path

try:
    import numpy as np
    import openpyxl  # noqa: F401
    import pandas as pd
    import sklearn  # noqa: F401
except ModuleNotFoundError as exc:
    if exc.name not in {"numpy", "openpyxl", "pandas", "sklearn"}:
        raise
    raise unittest.SkipTest("The study of the current price needs the packages in requirements-v2.txt") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import world_bank_compare as wb  # noqa: E402
import world_current_test as wct  # noqa: E402
import world_delays as wd  # noqa: E402


class SameNumberOfWarnings(unittest.TestCase):
    def test_the_highest_chances_are_taken_until_the_weight_is_reached(self):
        said = wct.top(np.array([0.1, 0.9, 0.5, 0.7]), np.array([1.0, 1.0, 1.0, 1.0]), 2.0)
        self.assertEqual(said.tolist(), [False, True, False, True])

    def test_no_warnings_when_none_are_asked_for(self):
        self.assertFalse(wct.top(np.array([0.1, 0.9]), np.ones(2), 0.0).any())

    def test_shares(self):
        said, risen = np.array([1, 1, 0, 0], bool), np.array([1, 0, 1, 0], bool)
        found = wct.shares(np.array([3.0, 1.0, 1.0, 1.0]), said, risen, np.array([0, 1, 0, 0], bool))
        self.assertAlmostEqual(found["right"], 0.75)
        self.assertAlmostEqual(found["caught"], 0.75)
        self.assertAlmostEqual(found["already up 10%"], 0.25)


class MoveOfOtherMarkets(unittest.TestCase):
    def test_a_market_never_counts_itself(self):
        data = types.SimpleNamespace(c=np.zeros(5, int), t=np.zeros(5, int), rows={"food": np.array([1, 1, 1, 2, 2])},
                                     gap=np.array([9.0, 1.0, 3.0, 5.0, 7.0]))
        found = wct.others(data)
        np.testing.assert_allclose(found[:3], [2.0, 6.0, 5.0])
        self.assertTrue(np.isnan(found[3:]).all())  # only one other market


class OldForecasts(unittest.TestCase):
    def test_only_earlier_forecasts_are_used(self):
        end = np.arange(5, 25)
        data = types.SimpleNamespace(series=[0], rows={"i": np.zeros(20, int)}, end=end, x=np.zeros((1, 40)), months=[str(k) for k in range(40)])
        old = wct.stale(data, end.astype(float), 12)
        self.assertTrue(np.isnan(old[:12]).all())
        np.testing.assert_allclose(old[12:], end[12:] - 12)


class WorldBankVersions(unittest.TestCase):
    def test_a_version_from_the_last_days_or_later_is_never_used(self):
        dates = ["2024-02-10", "2024-03-20", "2024-03-29", "2024-04-02"]
        self.assertEqual(wb.version_for("2024-03", dates), "2024-03-20")
        self.assertIsNone(wb.version_for("2024-01", dates))

    def test_series_match_up_to_a_constant_only(self):
        rng = np.random.default_rng(1)
        ours = np.cumsum(rng.normal(0, 0.05, 30))
        other = np.cumsum(rng.normal(0, 0.05, 30))
        self.assertEqual(wb.same_item(ours, np.stack([other, ours + 0.7])), 1)
        self.assertEqual(wb.same_item(ours, other[None]), -1)
        short = np.where(np.arange(30) < 5, ours, np.nan)
        self.assertEqual(wb.same_item(ours, short[None]), -1)

    def test_food_names_must_share_a_word(self):
        self.assertTrue(wb.same_food("Beans (red)", "beans"))
        self.assertFalse(wb.same_food("Sweet potatoes", "millet"))


class PastDelays(unittest.TestCase):
    def test_the_delay_grows_until_new_prices_arrive(self):
        updates = [("2024-01-10", "2023-12"), ("2024-04-05", "2024-03")]
        self.assertEqual(wd.month_ends(updates, "2024-04"), {"2024-01": 1, "2024-02": 2, "2024-03": 3, "2024-04": 1})
        self.assertEqual(wd.month_ends([], "2024-04"), {})


if __name__ == "__main__":
    unittest.main()

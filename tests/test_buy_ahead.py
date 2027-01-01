"""Every price here is invented. Expected values were worked out by hand."""

import csv
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import buy_ahead as tool

FIELDS = ["made", "target", "product", "today", "year_ago", "forecast", "actual", "jump", "prob"]


def backtest(folder, prices, chances, name="city.csv", first="2020-01"):
    """Write a v2 backtest file from invented monthly prices. chances[i] is about month i + 3."""
    months = [tool.shift(first, i) for i in range(len(prices))]
    path = Path(folder) / name
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        for i in range(len(prices) - 3):
            if prices[i] is None or prices[i + 3] is None:
                continue
            row = {"made": months[i], "target": months[i + 3], "product": "Rice"}
            row |= {"today": prices[i], "forecast": prices[i], "actual": prices[i + 3]}
            chance = chances.get(i, 0.0)
            writer.writerow(row | {"jump": 0, "prob": "" if chance is None else chance})
    return str(path)


class BuyAheadTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def plan(self, prices, chances, **options):
        path = backtest(self.folder, prices, chances, **options)
        data = tool.read_backtest(path, "Rice", Decimal(25))
        return tool.chances(*data, "Rice", Decimal(10))

    def follow(self, plan, paid, rule="warned", packs=5, **options):
        return tool.replay(plan, paid, tool.by(plan, rule), Decimal(packs), **options)

    def test_a_warning_moves_the_purchase_it_is_about(self):
        # The January price is known in February. The household buys April's rice in February.
        plan, paid = self.plan([4, 5, 6, 7, 7, 7], {0: 0.3})
        moved, most = self.follow(plan, paid)
        self.assertEqual([(m["buy"], m["due"]) for m in moved], [("2020-02", "2020-04")])
        self.assertEqual(moved[0]["saved"], 5 * (7 - 5))
        self.assertEqual(most, 25)
        late, _ = self.follow(plan, paid, late=1)
        self.assertEqual((late[0]["buy"], late[0]["saved"]), ("2020-03", 5))

    def test_threshold_is_included(self):
        plan, _ = self.plan([4, 4, 4, 4, 4, 4], {0: 0.25, 1: 0.2499})
        self.assertEqual([c["warned"] for c in plan], [True, False, False])

    def test_a_false_alarm_can_save_and_a_right_warning_can_lose(self):
        # April is up 5% on January and 1 above February. July is up 10% on April and below May.
        plan, paid = self.plan([20, 20, 20, 21, 25, 22, "23.1", 22], {0: 0.9, 3: 0.9})
        moved, _ = self.follow(plan, paid, packs=1)
        self.assertEqual([m["jump"] for m in moved], [False, True])
        self.assertEqual([m["saved"] for m in moved], [1, Decimal("-1.9")])

    def test_price_drop_uses_only_published_prices(self):
        plan, paid = self.plan([5, 4, 4, 3, 9, 9, 9], {})
        # February is below January and April below March. A tie does not count.
        self.assertEqual([c["due"] for c in plan if c["drop"]], ["2020-05", "2020-07"])
        moved, _ = self.follow(plan, paid, "drop", packs=1)
        self.assertEqual([m["saved"] for m in moved], [5, 0])

    def test_price_rise_uses_only_published_prices(self):
        plan, paid = self.plan([5, 6, 6, 7, 4, 4, 9], {})
        # February is above January and April above March. A tie does not count.
        self.assertEqual([c["due"] for c in plan if c["rise"]], ["2020-05", "2020-07"])
        moved, _ = self.follow(plan, paid, "rise", packs=1)
        self.assertEqual([m["saved"] for m in moved], [-2, 5])

    def test_limit_skips_a_warning_and_frees_room_when_the_rice_is_due(self):
        plan, paid = self.plan([1, 2, 3, 4, 5, 6, 7, 8], {0: 1, 1: 1, 2: 1})
        moved, most = self.follow(plan, paid, packs=1, limit=2)
        self.assertEqual(([m["due"] for m in moved], most), (["2020-04", "2020-05", "2020-06"], 7))
        moved, most = self.follow(plan, paid, packs=1, limit=1)
        self.assertEqual(([m["due"] for m in moved], most), (["2020-04", "2020-06"], 4))
        self.assertEqual(self.follow(plan, paid, limit=0), ([], 0))

    def test_always_and_hindsight(self):
        plan, paid = self.plan([5, 5, 5, 6, 4, 4, 4], {})
        always, _ = self.follow(plan, paid, "always", packs=1)
        self.assertEqual([m["saved"] for m in always], [1, -1, -2, 0])
        best, _ = self.follow(plan, paid, "hindsight", packs=1)
        self.assertEqual([m["saved"] for m in best], [1])

    def test_a_missing_month_is_never_filled_in(self):
        # August 2020 has no price. The first three forecasts have no chance yet.
        prices = [5] * 7 + [None] + [5] * 6
        plan, paid = self.plan(prices, {i: None if i < 3 else 1 for i in range(11)})
        by_due = {c["due"]: c for c in plan}
        self.assertEqual((plan[0]["due"], plan[-1]["due"], len(plan)), ("2020-07", "2021-02", 8))
        self.assertIsNone(by_due["2020-08"]["price"])
        self.assertFalse(by_due["2020-11"]["warned"])
        # Nothing is due in August, and October cannot be bought in August.
        always, _ = self.follow(plan, paid, "always")
        self.assertEqual(
            [m["due"] for m in always],
            ["2020-07", "2020-09", "2020-11", "2020-12", "2021-01", "2021-02"],
        )
        # November has no forecast because August is missing. It still moves two months.
        self.assertEqual(always[2]["buy"], "2020-09")
        warned, _ = self.follow(plan, paid)
        self.assertEqual(
            [m["due"] for m in warned], ["2020-07", "2020-09", "2020-12", "2021-01", "2021-02"]
        )
        self.assertIn("not followed for lack of a price: 1.", tool.report(plan, paid, Decimal(5), "kg"))

    def test_groups_close_after_three_quiet_months(self):
        self.assertEqual(tool.groups([]), 0)
        plan = [{"due": tool.shift("2020-01", i), "warned": i in (0, 3, 7)} for i in range(9)]
        self.assertEqual(tool.groups(plan), 2)

    def test_moving_the_warnings_wraps_around_and_keeps_their_number(self):
        prices = [1] * 3 + [2, 1] + [1] * 14
        plan, paid = self.plan(prices, {0: 1})
        moves = tool.shifted(plan, paid, Decimal(1))
        self.assertEqual(len(plan), 16)
        self.assertEqual(len(moves), 16 - 2 * tool.NEAREST + 1)
        self.assertEqual(moves, [0] * 5)
        self.assertEqual(tool.luck(Decimal(1), moves), "0 of 5 moves saved as much (p = 0.167).")
        self.assertEqual(tool.luck(Decimal(0), moves), "5 of 5 moves saved as much (p = 1.000).")
        self.assertIn("too few", tool.luck(Decimal(0), []))
        # One month is expensive. The move of 8 skips it and the move of 10 buys in it.
        prices = [1] * 11 + [2] + [1] * 7
        plan, paid = self.plan(prices, {0: 1}, name="later.csv")
        self.assertEqual(tool.shifted(plan, paid, Decimal(1)), [0, 0, 1, 0, -1])

    def test_report(self):
        path = backtest(self.folder, [4, 5, 6, 7, 7, 7], {0: 0.3})
        with redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")) as raw:
            tool.main([path])
            raw.flush()
            output = raw.buffer.getvalue().decode()
        self.assertIn("Purchases due from 2020-04 to 2020-06: 3, 5 kg each.", output)
        self.assertIn("Bill on schedule: 105.00.", output)
        self.assertIn("| After a warning | 1 | 10.00 | 40.00 | 9.5% | 10.00 | 5.00 | 25.00 |", output)
        self.assertIn("| Right, the jump came | 1 | 10.00 | 5.00 |", output)
        self.assertIn("| False alarms | 0 | 0.00 | 0.00 |", output)
        self.assertIn("Worst year: 2020 (10.00). Without the best year (2020): 0.00.", output)
        self.assertIn("Saved per 100 paid ahead: 40.00.", output)

    def test_the_worst_year_is_the_one_that_lost_most(self):
        # The warning about November 2020 saves 1. The one about February 2021 loses 2.
        prices = [5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 6, 7, 5, 5, 5]
        plan, paid = self.plan(prices, {7: 1, 10: 1})
        output = tool.report(plan, paid, Decimal(1), "kg")
        self.assertIn("Worst year: 2021 (-2.00). Without the best year (2020): -2.00.", output)

    def test_several_places_are_averaged(self):
        paths = [
            backtest(self.folder, [4, 5, 6, 7, 7, 7], {0: 0.3}, name="a.csv"),
            backtest(self.folder, [7, 7, 8, 6, 6, 6], {0: 0.3}, name="b.csv"),
        ]
        with redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")) as raw:
            tool.main(paths)
            raw.flush()
            output = raw.buffer.getvalue().decode()
        self.assertIn("| a | 1 | 1 | 10.00 | 5.00 |", output)
        self.assertIn("| b | 1 | 1 | -5.00 | -10.00 |", output)
        self.assertIn("| Average | 1 | 1 | 2.50 | -2.50 |", output)
        # Always ahead, after a drop, and after a rise. Place b never has a drop.
        self.assertIn("| 10.00 | 10.00 | 15.00 | 5.00 | 0.00 | 0.00 | 2 | 5.00 | 0.00 | 2.50 |", output)
        self.assertIn("| -5.00 | -5.00 | -15.00 | -5.00 | 0.00 | 0.00 | 1 | 0.00 | 0.00 | 0.00 |", output)

    def test_several_places_worst_year_drop_and_luck(self):
        prices = [5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 6, 7, 5, 5, 5]
        places = {"loss": self.plan(prices, {7: 1, 10: 1}, name="loss.csv")}
        row = tool.compare(places, Decimal(1)).splitlines()[2]
        self.assertEqual([cell.strip() for cell in row.split("|")][7], "-2.00")
        # Only the first place has an expensive month. One of the five moves buys in it and loses.
        places = {
            "spike": self.plan([1] * 11 + [2] + [1] * 7, {0: 1}, name="spike.csv"),
            "flat": self.plan([1] * 19, {0: 1}, name="flat.csv"),
        }
        output = tool.compare(places, Decimal(1))
        self.assertIn("in time together: 4 of 5 moves saved as much (p = 0.833).", output)
        drop = tool.compare({"drop": self.plan([5, 4, 4, 3, 9, 9, 9], {})}, Decimal(1)).splitlines()[2]
        self.assertEqual([cell.strip() for cell in drop.split("|")][9:13], ["10.00", "2.50", "5.00", "2.50"])

    def test_scorer_files_give_the_same_plan(self):
        folder = Path(self.folder)
        prices = [4, 5, 6, 7, 7, 7]
        months = [tool.shift("2020-01", i) for i in range(6)]
        lines = [f"Rice,{m},{tool.shift(m, 1)}-05,{p}" for m, p in zip(months, prices)]
        (folder / "prices.csv").write_text("\n".join(["product,month,published,price", *lines]))
        warned = {"2020-04": "yes"}
        lines = [
            f"{tool.shift(m, -2)}-06,{m},Rice,5,{warned.get(m, 'no')}" for m in months[3:]
        ]
        (folder / "forecasts.csv").write_text("\n".join(["made,month,product,price,warning", *lines]))
        data = (
            tool.read_prices(folder / "prices.csv"),
            tool.read_forecasts(folder / "forecasts.csv"),
        )
        self.assertEqual(
            tool.chances(*data, "Rice", Decimal(10)), self.plan(prices, {0: 0.3})
        )

    def test_errors_are_short(self):
        path = backtest(self.folder, [4, 5, 6, 7], {0: None})
        for arguments in ([path], [path, "--product", "Beans"], ["missing.csv"], ["--scorer", path]):
            with self.subTest(arguments), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as stop:
                    tool.main(arguments)
                self.assertTrue(str(stop.exception).startswith("error: "))


if __name__ == "__main__":
    unittest.main()

"""Offline tests with invented prices whose spikes are known."""
import contextlib
from decimal import Decimal
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import coffee_spikes as cs  # noqa: E402

START = cs.month_number("2000-01")


def series(*values):
    return {START + i: Decimal(str(v)) for i, v in enumerate(values)}


def spike(start, rise=0.1, closed=None, last=1000):
    return {"start": start, "rise": rise, "closed": closed, "last": last}


class Spikes(unittest.TestCase):
    def test_exact_ten_percent_starts_a_spike_and_a_cent_less_does_not(self):
        self.assertEqual(len(cs.find_spikes(series(10, 10, 10, 10, 11, 11, 11))), 1)
        self.assertEqual(cs.find_spikes(series(10, 10, 10, 10, 10.99, 10.99, 10.99)), [])

    def test_old_price_is_the_one_three_months_before(self):
        (only,) = cs.find_spikes(series(10, 10, 10, 10.4, 10.8, 11.2, 11.2))
        self.assertEqual((only["start"] - START, only["before"]), (5, Decimal(10)))
        self.assertAlmostEqual(float(only["rise"]), 0.12)

    def test_back_means_exactly_five_percent_above_or_less(self):
        self.assertEqual(cs.find_spikes(series(*[10] * 4, 12, 10.5, 10.5))[0]["length"], 1)
        self.assertIsNone(cs.find_spikes(series(*[10] * 4, 12, 10.51, 10.51))[0]["length"])

    def test_highest_price_looks_only_twelve_months_ahead(self):
        (only,) = cs.find_spikes(series(*[10] * 4, *[12] * 12, 13, 13.1, 13.1))
        self.assertAlmostEqual(float(only["peak"]), 0.3)

    def test_new_spike_can_start_right_after_the_recovery_is_confirmed(self):
        # Back in months 5 and 6. Months 6 and 7 jump, and only month 7 is after the confirmation.
        late = cs.find_spikes(series(*[10] * 4, 12, 10, 10, 13.2, 13.2))
        self.assertEqual([s["start"] - START for s in late], [4, 7])
        early = cs.find_spikes(series(*[9] * 4, 11, 9.4, 9.45, 9.45, 10.4, 10.4))
        self.assertEqual([s["start"] - START for s in early], [4, 8])

    def test_month_that_confirms_the_recovery_cannot_start_a_spike(self):
        found = cs.find_spikes(series(10, 10, 10, 9.4, 11, 10.4, 10.4, 10.4))
        self.assertEqual([s["start"] - START for s in found], [4])

    def test_length_counts_to_the_first_of_two_months_near_the_old_price(self):
        # One month back at the old price is not enough.
        found = cs.find_spikes(series(10, 10, 10, 10, 12, 10, 12, 10.5, 10.5, 10.5))
        self.assertEqual([(s["start"] - START, s["length"], s["closed"] - START) for s in found], [(4, 3, 8)])

    def test_last_month_alone_cannot_close_a_spike(self):
        (only,) = cs.find_spikes(series(10, 10, 10, 10, 12, 12, 10))
        self.assertIsNone(only["length"])

    def test_one_long_climb_is_not_counted_every_month(self):
        climb = [10, 10, 10, 10] + [round(10 * 1.05**i, 2) for i in range(1, 30)]
        self.assertEqual(len(cs.find_spikes(series(*climb))), 1)

    def test_new_spike_waits_a_year_when_the_first_stays_open(self):
        def prices(quiet):
            return series(*[10] * 4, *[12] * quiet, *[15] * 6)

        self.assertEqual(len(cs.find_spikes(prices(8))), 1)
        self.assertEqual(len(cs.find_spikes(prices(11))), 1)
        self.assertEqual(len(cs.find_spikes(prices(12))), 2)
        self.assertEqual(len(cs.find_spikes(prices(8), wait=6)), 2)

    def test_missing_month_is_not_filled_in(self):
        prices = series(10, 10, 10, 10, 12, 10, 10, 12, 12)
        self.assertEqual(cs.find_spikes(prices)[0]["length"], 1)
        del prices[START + 6]
        self.assertIsNone(cs.find_spikes(prices)[0]["length"])


class Forecasts(unittest.TestCase):
    def test_result_is_unknown_until_the_horizon_has_passed(self):
        self.assertIsNone(cs.recovered(spike(10, last=12), 3))
        self.assertFalse(cs.recovered(spike(10, last=13), 3))
        self.assertTrue(cs.recovered(spike(10, closed=13), 3))
        self.assertFalse(cs.recovered(spike(10, closed=14), 3))

    def test_later_results_cannot_change_a_forecast(self):
        past = [spike(0, closed=2), spike(20)]
        now = spike(40)
        chance = cs.forecast(past, now, 6)
        self.assertEqual(chance[0], 0.5)
        self.assertEqual(cs.forecast(past + [spike(36, closed=38), now, spike(60, closed=61)], now, 6), chance)

    def test_size_rule_uses_only_similar_rises(self):
        past = [spike(0, 0.1, 2), spike(10, 0.11, 12), spike(20, 0.3), spike(30, 0.4)]
        self.assertEqual(cs.forecast(past, spike(50, 0.1), 6), (0.5, 0.75))
        self.assertEqual(cs.forecast(past, spike(50, 0.5), 6), (0.5, 0.25))

    def test_middle_is_the_median(self):
        past = [spike(0, 0.1, 2), spike(10, 0.11), spike(20, 0.12), spike(30, 0.9)]
        self.assertEqual(cs.forecast(past, spike(50, 0.2), 6), (1 / 3, 0.25))
        for s in past:
            s["signs"] = {"size": s["rise"]}
        now = {**spike(50), "signs": {"size": 0.2}}
        self.assertEqual(cs.chance_by_sign(past, now, 6, "size"), (1 / 3, 0.25))

    def test_score_uses_only_spikes_after_the_split(self):
        late = cs.month_number(cs.SPLIT)
        last = late + 100
        spikes = [spike(late - 50, last=last), spike(late, last=last)]
        n, average, _ = cs.score(spikes, spikes, 6)
        self.assertEqual(n, 1)
        self.assertAlmostEqual(average, (1 / 3) ** 2)

    def test_wilson_interval(self):
        low, high = cs.wilson(2, 8)
        self.assertAlmostEqual(low, 0.0715, places=4)
        self.assertAlmostEqual(high, 0.5907, places=4)


class Benchmarks(unittest.TestCase):
    def test_steady_prices_never_recover_and_falling_ones_do_in_the_second_month(self):
        first = spike(0, rise=0.1)
        flat = {n: Decimal(10) for n in range(40)}
        self.assertEqual(cs.random_paths(flat, first, paths=20)[12], 0)
        falling = {n: Decimal(100) * Decimal("0.9") ** n for n in range(40)}
        self.assertEqual(cs.random_paths(falling, first, paths=20)[:4], [0, 0, 1, 1])

    def test_random_paths_keep_the_order_inside_a_block(self):
        # Up and down by the same factor: a path can never stay near the old price for two months.
        zigzag = {n: Decimal(12 if n % 2 else 10) for n in range(41)}
        self.assertEqual(cs.random_paths(zigzag, spike(0, rise=0.1), paths=200, months=6)[6], 0)

    def test_range_draws_whole_years(self):
        # Ten equal spikes in one year are one piece of evidence, so the range spans both years.
        rows = [(0, 1)] * 10 + [(12, 0)] * 10
        self.assertEqual(cs.by_year(rows, draws=400), (0, 1))
        self.assertEqual(cs.by_year(rows, cs.statistics.fmean, draws=400), (0, 1))

    def test_still_high_stops_counting_open_spikes_after_the_data_end(self):
        spikes = [spike(0, closed=2, last=100), spike(98, last=100), spike(99, last=100)]
        self.assertEqual(cs.still_high(spikes, 3), [1.0, 1.0, 0.5, 0.5])

    def test_same_sign_side_is_used(self):
        def past(start, value, closed=None):
            return {**spike(start, closed=closed), "signs": {"world3": value}}

        history = [past(0, -0.1, 2), past(10, -0.2, 12), past(20, 0.1), past(30, 0.2)]
        self.assertEqual(cs.chance_by_sign(history, past(50, -0.3), 6, "world3"), (0.5, 0.75))
        self.assertEqual(cs.chance_by_sign(history, past(50, 0.3), 6, "world3"), (0.5, 0.25))


class Files(unittest.TestCase):
    def test_short_download_is_refused(self):
        with self.assertRaisesRegex(ValueError, "2000-03"):
            cs.complete(series(1, 1), "file", "2000-01", "2000-03")

    def test_price_that_follows_inflation_is_flat_after_correction(self):
        first, last = cs.month_number(cs.FIRST), cs.month_number(cs.LAST)
        rows = [{"data": f"01/{cs.month_name(n)[5:]}/{cs.month_name(n)[:4]}", "valor": "1.00"}
                for n in range(first, last + 1)]
        prices = {n: Decimal(10) * Decimal("1.01") ** (n - first) for n in range(first, last + 1)}
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "ipca.json").write_text(json.dumps(rows), encoding="utf-8")
            real = cs.deflate(prices, Path(folder))
        self.assertAlmostEqual(real[first], prices[last])
        self.assertAlmostEqual(real[first + 100], prices[last])

    def test_world_price_is_the_average_bean_times_the_exchange_rate(self):
        months = range(cs.month_number(cs.FIRST), cs.month_number(cs.LAST) + 1)
        labels = ["Coffee, Arabica", "Coffee, Robusta"] + [cs.month_name(n).replace("-", "M") for n in months]
        rows = ['<row r="1"><c r="B1" t="s"><v>0</v></c><c r="C1" t="s"><v>1</v></c></row>'] + [
            f'<row r="{i}"><c r="A{i}" t="s"><v>{i}</v></c><c r="B{i}"><v>4</v></c><c r="C{i}"><v>2</v></c></row>'
            for i in range(2, len(labels))
        ]
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            with zipfile.ZipFile(folder / "worldbank.xlsx", "w") as book:
                book.writestr("xl/workbook.xml", '<sheet name="Monthly Prices" sheetId="2" r:id="rId2"/>')
                book.writestr("xl/_rels/workbook.xml.rels", '<Relationship Id="rId2" Target="worksheets/sheet2.xml"/>')
                book.writestr("xl/sharedStrings.xml", "".join(f"<si><t>{x}</t></si>" for x in labels))
                book.writestr("xl/worksheets/sheet2.xml", "".join(rows))
            rates = [{"data": f"01/{cs.month_name(n)[5:]}/{cs.month_name(n)[:4]}", "valor": "5"} for n in months]
            (folder / "usdbrl.json").write_text(json.dumps(rates), encoding="utf-8")
            world = cs.world_prices(folder)
        self.assertEqual(set(world.values()), {15.0})


class Commands(unittest.TestCase):
    """Run the reports on one invented series: a spike that ends in 2 months and one that stays open."""

    def setUp(self):
        months = range(cs.month_number(cs.FIRST), cs.month_number(cs.LAST) + 1)
        self.prices = {n: Decimal(10) for n in months}
        for month in ("1998-01", "1998-02"):
            self.prices[cs.month_number(month)] = Decimal("11.5")
        for n in range(cs.month_number("2016-01"), months[-1] + 1):
            self.prices[n] = Decimal("10.8") if n % 2 else Decimal("11.5")
        world = {n: 1.0 + n % 7 for n in months}
        for name, value in {
            "load": lambda *_: self.prices,
            "deflate": lambda prices, _: prices,
            "world_prices": lambda _: world,
        }.items():
            patch = mock.patch.object(cs, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def run_command(self, name):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            getattr(cs, name)(Path("unused"))
        return out.getvalue()

    def test_report(self):
        text = self.run_command("report")
        self.assertIn("| 1998-01 | 10.00 | +15.0% | +15% | 2 |", text)
        self.assertIn("| 2016-01 | 10.00 | +15.0% | +15% | open after 130 |", text)
        self.assertIn("| 3 months | São Paulo | 1 of 1 | 21% to 100% | 0 of 1 |", text)

    def test_both_cities_are_forecast_from_sao_paulo(self):
        real_find = cs.find_spikes
        with mock.patch.object(cs, "find_spikes", side_effect=lambda p: real_find(p)) as find, mock.patch.object(
            cs, "score", return_value=(0, None, None)
        ) as score:
            self.run_command("report")
        self.assertEqual(find.call_count, 2)
        self.assertEqual(len({id(call.args[0]) for call in score.call_args_list}), 1)

    def test_check_keeps_the_same_spikes_and_applies_each_tolerance(self):
        for n in self.prices:
            if n >= cs.month_number("2016-02"):
                self.prices[n] = Decimal("10.8")
        rows = [line for line in self.run_command("check").splitlines() if "old price" in line or "planned" in line]
        self.assertEqual([row.split(" | ")[1] for row in rows[:3]], ["1 of 2", "1 of 2", "2 of 2"])

    def test_charts_are_valid_xml(self):
        from xml.etree import ElementTree

        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            for draw in (cs.chart, cs.chart_capitals):
                out = Path(folder) / "chart.svg"
                draw(Path("unused"), out)
                ElementTree.parse(out)


if __name__ == "__main__":
    unittest.main()

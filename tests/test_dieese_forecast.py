"""Offline tests for tools/dieese_forecast.py. Every price here is invented."""

import contextlib
import csv
import io
import math
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import dieese_forecast as df
import score_forecasts as score

EXPECTED_CAPITALS = [
    "aracaju",
    "belem",
    "belo-horizonte",
    "brasilia",
    "curitiba",
    "florianopolis",
    "fortaleza",
    "goiania",
    "joao-pessoa",
    "natal",
    "porto-alegre",
    "recife",
    "rio-de-janeiro",
    "salvador",
    "vitoria",
]
EXPECTED_PRODUCTS = ["Rice", "Beef", "Soybean oil", "Sugar", "Coffee"]


def dieese_row(mm_yyyy, values):
    cells = "".join(f"<td>{v}</td>" for v in values)
    return f"<tr><td>{mm_yyyy}</td>{cells}</tr>"


class Slugify(unittest.TestCase):
    def test_accents_and_spaces_become_ascii_slugs(self):
        cases = {
            "São Paulo": "sao-paulo",
            "Belém": "belem",
            "Florianópolis": "florianopolis",
            "João Pessoa": "joao-pessoa",
            "Vitória": "vitoria",
            "Brasília": "brasilia",
            "  Rio de Janeiro ": "rio-de-janeiro",
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                self.assertEqual(df.slugify(name), expected)


class ExactJump(unittest.TestCase):
    def test_exact_ten_percent_boundary(self):
        self.assertTrue(df.exact_jump(2.42, 2.20))
        self.assertTrue(df.exact_jump("2.42", "2.20"))
        self.assertFalse(df.exact_jump(2.41, 2.20))
        self.assertFalse(df.exact_jump("2.419999", "2.20"))

    def test_custom_threshold(self):
        self.assertTrue(df.exact_jump("11.50", "10.00", pct="15"))
        self.assertFalse(df.exact_jump("11.49", "10.00", pct="15"))

    def test_non_positive_today_raises_value_error(self):
        for bad in (0, -1, "0", "-5.25"):
            with self.subTest(today=bad), self.assertRaises(ValueError):
                df.exact_jump("10.00", bad)


class ParseDieeseHtml(unittest.TestCase):
    def test_parses_brazilian_numbers_and_missing_regional_items(self):
        vals_jan = [
            "1.234,56", "40,10", "6,50", "8,20", "5,43", "4,10", "-",
            "6,00", "7,80", "45,00", "5,10", "3,90", "8,75", "12,30",
        ]
        vals_feb = [
            "1.250,00", "41,00", "6,60", "8,30", "5,50", "4,20", "4,50",
            "6,10", "7,90", "46,00", "5,20", "3,95", "8,80", "12,40",
        ]
        html = (
            "<table>"
            + dieese_row("02-2026", vals_feb)
            + dieese_row("01-2026", vals_jan)
            + "</table>"
        )
        parsed = df.parse_dieese_html(html)
        self.assertEqual(list(parsed.keys()), ["2026-01", "2026-02"])
        self.assertAlmostEqual(parsed["2026-01"]["Cesta"], 1234.56)
        self.assertAlmostEqual(parsed["2026-01"]["Arroz"], 5.43)
        self.assertIsNone(parsed["2026-01"]["Batata"])
        self.assertAlmostEqual(parsed["2026-02"]["Batata"], 4.50)

    def test_deduplicates_months_keeping_first_occurrence(self):
        first = ["100,00"] + ["5,00"] * 13
        duplicate = ["999,99"] + ["9,99"] * 13
        html = dieese_row("03-2026", first) + dieese_row("03-2026", duplicate)
        parsed = df.parse_dieese_html(html)
        self.assertEqual(list(parsed.keys()), ["2026-03"])
        self.assertAlmostEqual(parsed["2026-03"]["Cesta"], 100.00)

    def test_months_listed_before_publication_are_left_out(self):
        html = dieese_row("11-2026", ["1.018,49"] + ["5,14"] * 13) + dieese_row("12-2026", ["-"] * 14)
        self.assertEqual(list(df.parse_dieese_html(html)), ["2026-11"])

    def test_empty_or_malformed_html_returns_empty_dict(self):
        for bad in ("", "<html><body>No table</body></html>", "<tr><td>01-2026</td><td>10,00</td></tr>"):
            with self.subTest(bad=bad):
                self.assertEqual(df.parse_dieese_html(bad), {})


class RunDates(unittest.TestCase):
    """Every command here runs on 8 January 2027."""

    def run_main(self, *args):
        today = datetime(2027, 1, 8, tzinfo=timezone.utc)
        with (
            mock.patch.object(df, "datetime", **{"now.return_value": today}),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            df.main(args)

    def last_month_asked(self, *args):
        web = mock.MagicMock()
        web.open.return_value.read.return_value = b""
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.object(df, "build_opener", return_value=web),
            mock.patch.object(df, "list_dieese_capitals", return_value=([("1", "Vitória", "1988-10")], ["1"])),
            mock.patch.object(df, "fetch_upstream"),
        ):
            self.run_main("fetch", "vitoria", "--data-dir", folder, *args)
        return parse_qs(web.open.call_args.kwargs["data"].decode())["dataFinal"]

    def test_fetch_asks_for_prices_up_to_the_current_month(self):
        self.assertEqual(self.last_month_asked(), ["012027"])

    def test_fetch_can_stop_at_the_month_of_a_past_forecast(self):
        self.assertEqual(self.last_month_asked("--through", "2026-11"), ["112026"])
        for bad in ("2026-13", "112026", "2026-11-30"):
            with self.subTest(bad=bad), self.assertRaises(SystemExit):
                self.last_month_asked("--through", bad)

    def test_exchange_rates_have_no_last_month(self):
        self.assertNotIn("dataFinal", df.BCB_FX_URL)

    def test_forecast_is_dated_today_unless_told_otherwise(self):
        for args, expected in (((), "2027-01-08"), (("--made", "2026-12-29"), "2026-12-29")):
            with self.subTest(args=args), mock.patch.object(df, "forecast_city_v2", return_value=[]) as forecast:
                self.run_main("forecast", "vitoria.html", *args)
                self.assertEqual(forecast.call_args.kwargs["made_date"], expected)


class CausalRollingZ(unittest.TestCase):
    def test_strict_causality(self):
        base = [math.sin(i * 0.3) + 0.02 * i for i in range(80)]
        modified = list(base)
        k = 45
        for j in range(k + 1, len(modified)):
            modified[j] = 1000.0 if j % 2 == 0 else -1000.0
        z_base = df.causal_rolling_z(base)
        z_mod = df.causal_rolling_z(modified)
        self.assertEqual(z_base[: k + 1], z_mod[: k + 1])

    def test_unit_invariance(self):
        series = [math.log(5.0 + 0.1 * i + (i % 4) * 0.2) for i in range(75)]
        shifted = [x + 6.9 for x in series]
        z1 = df.causal_rolling_z(series)
        z2 = df.causal_rolling_z(shifted)
        for a, b in zip(z1, z2):
            if a is None:
                self.assertIsNone(b)
            else:
                self.assertAlmostEqual(a, b, delta=1e-9)

    def test_expanding_fallback_clipping_and_degenerate_inputs(self):
        # For n > 26, a single outlier among [0, 1] values produces |z| > 5 before clipping.
        pos_series = [0.0, 1.0] * 18 + [100.0]
        z_pos = df.causal_rolling_z(pos_series, win=60, min_p=24, expand_min=12, clip=5.0)
        self.assertTrue(all(v is None for v in z_pos[:11]))
        self.assertIsNotNone(z_pos[11])
        self.assertEqual(z_pos[-1], 5.0)

        neg_series = [0.0, 1.0] * 18 + [-100.0]
        z_neg = df.causal_rolling_z(neg_series, win=60, min_p=24, expand_min=12, clip=5.0)
        self.assertEqual(z_neg[-1], -5.0)

        with_gaps = [None, float("nan")] + [float(i) for i in range(15)]
        z_gaps = df.causal_rolling_z(with_gaps, expand_min=12)
        self.assertIsNone(z_gaps[0])
        self.assertIsNone(z_gaps[1])
        self.assertIsNone(z_gaps[12])
        self.assertIsNotNone(z_gaps[13])

        constant = [3.14] * 30
        self.assertTrue(all(v is None for v in df.causal_rolling_z(constant)))


class ScoreIntegration(unittest.TestCase):
    def test_write_score_csv_integrates_with_score_forecasts(self):
        rows = [
            {
                "made": "2026-12-29",
                "month": "2027-02",
                "product": "Rice",
                "price": "5.50",
                "warning": "yes",
                "prob_jump_10pct": "0.350",
                "q10": "5.00",
                "q50": "5.45",
                "q90": "6.10",
            },
            {
                "made": "2026-12-29",
                "month": "2027-02",
                "product": "Coffee",
                "price": "50.00",
                "warning": "no",
                "prob_jump_10pct": "0.010",
                "q10": "48.00",
                "q50": "49.90",
                "q90": "52.00",
            },
        ]
        prices_csv = (
            "product,month,published,price\n"
            "Rice,2026-02,2026-03-05,4.80\n"
            "Rice,2026-11,2026-12-05,5.00\n"
            "Rice,2027-02,2027-03-05,5.50\n"
            "Coffee,2026-02,2026-03-05,45.00\n"
            "Coffee,2026-11,2026-12-05,51.00\n"
            "Coffee,2027-02,2027-03-05,50.00\n"
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fc_path = root / "nested" / "forecast.csv"
            pr_path = root / "prices.csv"
            df.write_score_csv(fc_path, rows)
            pr_path.write_text(prices_csv, encoding="utf-8")

            forecasts = score.read_forecasts(str(fc_path))
            prices = score.read_prices(str(pr_path))
            matched = score.match(forecasts, prices, Decimal(10))
            text = score.report(matched, Decimal(10))

        self.assertEqual(len(matched), 2)
        self.assertTrue(matched[0]["jump"])
        self.assertTrue(matched[0]["warned"])
        self.assertFalse(matched[1]["jump"])
        self.assertFalse(matched[1]["warned"])
        self.assertIn("| Jumps caught | 1 of 1 (100%) |", text)
        self.assertIn("| Warnings that were right | 1 of 1 (100%) |", text)
        self.assertIn("| False alarms | 0 |", text)


def past(target, forecast, today=10.0, actual=10.0, year_ago=8.0, prob=0.1):
    return {
        "target": target,
        "forecast": forecast,
        "today": today,
        "actual": actual,
        "year_ago": year_ago,
        "prob": prob,
        "jump": int(df.exact_jump(actual, today)),
    }


class BacktestSummary(unittest.TestCase):
    def test_average_miss_of_forecast_and_guesses(self):
        rows = [past("2026-01", 11.0), past("2026-02", 10.0, today=5.0, year_ago=None)]
        self.assertEqual(
            df.summarize_backtest(rows, "Rice"),
            "| Rice | 2 | 5.00% | 25.00% | n/a |\n"
            "| Rice, with last year's price | 1 | 10.00% | 0.00% | 20.00% |",
        )

    def test_fully_matched_prices_need_only_one_row(self):
        rows = [past("2026-01", 11.0)]
        self.assertEqual(df.summarize_backtest(rows, "Rice"), "| Rice | 1 | 10.00% | 0.00% | 20.00% |")

    def test_no_prior_year_prices_leave_the_other_comparison_intact(self):
        rows = [past("2026-01", 11.0, year_ago=None)]
        self.assertEqual(df.summarize_backtest(rows, "Rice"), "| Rice | 1 | 10.00% | 0.00% | n/a |")

    def test_warning_counts_include_missed_jumps(self):
        rows = [
            past("2026-01", 10.0, actual=11.0, prob=0.25),
            past("2026-02", 10.0, prob=0.30),
            past("2026-03", 10.0, actual=12.0, prob=0.24),
        ]
        self.assertEqual(df.summarize_warnings(rows, 0.25), (2, 1, 2))

    def test_interval_is_exact_for_a_constant_gain_and_repeatable(self):
        same = [past(f"2026-{m:02d}", 10.0, today=9.0) for m in range(1, 13)]
        for bound in df.bootstrap_gain(same, draws=200):
            self.assertAlmostEqual(bound, 10.0)
        mixed = [past(f"2026-{m:02d}", 10.0 + m % 3, today=9.0) for m in range(1, 13)]
        low, high = df.bootstrap_gain(mixed, draws=200)
        self.assertLessEqual(low, high)
        self.assertEqual((low, high), df.bootstrap_gain(mixed, draws=200))

    def test_first_month_is_drawn_as_often_as_the_others(self):
        # All of the gain is in January. Blocks that never wrap would draw it too rarely.
        rows = [past("2026-01", 10.0, today=11.2)]
        rows += [past(f"2026-{m:02d}", 10.0) for m in range(2, 13)]
        low, high = df.bootstrap_gain(rows)
        self.assertAlmostEqual(low, 0.0)
        self.assertAlmostEqual(high, 2.0)


class CommittedForecasts(unittest.TestCase):
    def test_sao_paulo_v2_csv_is_valid(self):
        path = ROOT / "forecasts" / "sao-paulo-2027-02-v2.csv"
        self.assertEqual([r["product"] for r in score.read_forecasts(str(path))], EXPECTED_PRODUCTS)
        with open(path, encoding="utf-8", newline="") as handle:
            for raw in csv.DictReader(handle):
                prob = float(raw["prob_jump_10pct"])
                self.assertEqual(raw["warning"], "yes" if prob >= df.WATCH_THRESHOLD else "no")
                self.assertLessEqual(float(raw["q10"]), float(raw["q50"]))
                self.assertLessEqual(float(raw["q50"]), float(raw["q90"]))

    def test_all_15_feb2027_capital_csvs_are_valid(self):
        folder = ROOT / "forecasts" / "brazil-2027-02"
        files = sorted(folder.glob("*.csv"))
        self.assertEqual([p.stem for p in files], EXPECTED_CAPITALS)

        for path in files:
            with self.subTest(file=path.name):
                parsed = score.read_forecasts(str(path))
                self.assertEqual(len(parsed), 5)
                self.assertEqual([r["product"] for r in parsed], EXPECTED_PRODUCTS)
                for row in parsed:
                    self.assertEqual(row["made"].isoformat(), "2026-12-29")
                    self.assertEqual(row["month"], "2027-02")

                with open(path, encoding="utf-8", newline="") as handle:
                    raw_rows = list(csv.DictReader(handle))
                self.assertEqual(len(raw_rows), 5)
                for raw in raw_rows:
                    prob = float(raw["prob_jump_10pct"])
                    self.assertGreaterEqual(prob, 0.0)
                    self.assertLessEqual(prob, 1.0)
                    expected_warn = "yes" if prob >= df.WATCH_THRESHOLD else "no"
                    self.assertEqual(raw["warning"], expected_warn)
                    q10, q50, q90 = float(raw["q10"]), float(raw["q50"]), float(raw["q90"])
                    self.assertLessEqual(q10, q50)
                    self.assertLessEqual(q50, q90)


if __name__ == "__main__":
    unittest.main()

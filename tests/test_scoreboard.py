"""Offline tests for the scoreboard. Every price here is invented."""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import forecast_history
import score_forecasts as score
import scoreboard as board
import scoreboard_page as page
import scoreboard_replay as replay

TODAY = date(2027, 3, 20)


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def repo(self, files, day="2026-12-29"):
        (self.folder / "repo").mkdir()
        repo = replay.Repo(self.folder / "repo")
        for name, text in files.items():
            repo.write(name, text)
        repo.commit(day)
        return repo

    def save_prices(self, name="prices.csv", without=()):
        lines = [("product", "month", "published", "price")]
        for product, months in replay.drill_prices().items():
            for month, versions in months.items():
                if month not in without:
                    lines += [(product, month, day, price) for day, price in versions]
        path = self.folder / name
        path.write_text(page.csv_text(lines), encoding="utf-8")
        return str(path)

    def build(self, repo, prices, today=TODAY):
        sources = [{"files": "*.csv", "model": "Test", "source": "file", "place": prices}]
        return board.build(repo.folder, self.folder, today, sources=sources)


class Tampering(unittest.TestCase):
    def test_every_way_of_cheating_is_caught_and_the_untouched_file_is_not_accused(self):
        for name, action, expected in replay.CHEATS:
            with self.subTest(name):
                found, false = replay.run_case(action)
                self.assertIn(expected, found)
                self.assertEqual(false, [])

    def test_honest_changes_are_left_alone(self):
        for name, action in replay.HONEST:
            with self.subTest(name):
                self.assertEqual(replay.run_case(action), ({}, []))

    def test_a_rewritten_history_is_a_known_gap(self):
        # If this ever fails, the guide must stop saying that it cannot be seen.
        for name, action in replay.GAPS:
            self.assertEqual(replay.run_case(action), ({}, []))


class History(Folder):
    def test_the_first_version_is_scored_after_an_edit(self):
        repo = self.repo({replay.TARGET: replay.FILE})
        prices = self.save_prices()
        before = self.build(repo, prices)[2]
        repo.edit(replay.TARGET, "11.00", "12.50")
        repo.commit("2027-03-19")
        text, _, after, _ = self.build(repo, prices)
        self.assertEqual([e.f for e in after], [e.f for e in before])
        self.assertIn("price was 11.00, now 12.50", text)
        self.assertIn(f"](../forecasts/{replay.TARGET})", text)
        repo.path(replay.TARGET).unlink()
        self.assertNotIn("](../forecasts", self.build(repo, prices)[0])

    def test_part_of_a_history_is_refused(self):
        repo = self.repo({replay.TARGET: replay.FILE})
        repo.commit("2026-12-30", "Another")
        subprocess.run(
            ["git", "clone", "-q", "--depth", "1", repo.folder.as_uri(), self.folder / "part"],
            check=True, capture_output=True,
        )
        with self.assertRaisesRegex(forecast_history.HistoryError, "unshallow"):
            forecast_history.history(self.folder / "part")

    def test_a_folder_without_git_is_refused(self):
        with (
            mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self.folder.parent)}),
            self.assertRaises(forecast_history.HistoryError),
        ):
            forecast_history.history(self.folder)

    def test_check_command_fails_only_after_a_change(self):
        repo = self.repo({replay.TARGET: replay.FILE})
        with mock.patch("sys.stdout"):
            self.assertEqual(board.main(["--repo", str(repo.folder), "check"]), 0)
            repo.edit(replay.TARGET, "11.00", "12.50")
            self.assertEqual(board.main(["--repo", str(repo.folder), "check"]), 1)

    def test_known_prices_are_not_counted_as_forecasts(self):
        rows = "product,price\nRice,5.00\nBeans,7.00\n"
        repo = self.repo({replay.TARGET: replay.FILE, "world-2027/known-prices.csv": rows})
        with mock.patch("builtins.print") as said:
            self.assertEqual(board.main(["--repo", str(repo.folder), "check"]), 0)
        self.assertIn(" and 2 known prices kept beside them checked", said.call_args[0][0])

    def test_files_with_a_different_format_are_still_guarded(self):
        text = "made,state,expected,low\n2026-12-30,MS,0.80,-0.71\n"
        repo = self.repo({"tax.csv": text})
        repo.edit("tax.csv", "0.80", "0.90")
        rows = board.changed(forecast_history.history(repo.folder))
        self.assertEqual(rows[0].changes, [("expected", "0.80", "0.90")])


class Scores(Folder):
    def test_interval_score_matches_the_hand_calculation(self):
        for actual, expected in (("10", 4), ("7", 4 + 10), ("13", 4 + 10)):
            # Range 8 to 12. Missing by 1 costs 2 / 0.2 = 10.
            self.assertEqual(board.interval_score(80, Decimal(8), Decimal(12), Decimal(actual)), expected)

    def test_numbers_match_score_forecasts_and_the_hand_calculation(self):
        repo, prices = self.repo({replay.TARGET: replay.FILE}), self.save_prices()
        entries = self.build(repo, prices)[2]
        direct = score.match(score.read_forecasts(repo.path(replay.TARGET)), score.read_prices(prices), Decimal(10))
        for guess in ("today", "year_ago"):
            self.assertEqual(score.errors([e.f for e in entries], guess), score.errors(direct, guess))
        result = board.summarize(entries)
        # Rice 11 against 12.5, beans 4.1 against 4, sugar 3 against 3.1.
        self.assertAlmostEqual(float(result["guesses"]["today"][1]), (12 + 2.5 + 100 / 31) / 3)
        self.assertEqual((result["jumps"], result["caught"], result["warned"]), (1, 1, 1))
        # Rice is outside 9.5 to 12. The other two are inside.
        self.assertAlmostEqual(result["ranges"][0][1].value, 2 / 3)
        # Brier: (0.3 - 1)^2, 0.05^2 and 0.1^2.
        self.assertAlmostEqual(result["chances"][0][2][0], (0.49 + 0.0025 + 0.01) / 3)
        self.assertEqual(result["ranges"][0][2], "too early to say")

    def test_a_copy_of_the_guesses_ties_with_them(self):
        steady = {board.shift("2010-01", k): Decimal(100 + (7 * k) % 13) for k in range(100)}
        copy = replay.guess(steady, "2018-04", 3, "copy")
        self.assertEqual(copy["price"], steady["2018-04"])
        changes = board.past_changes(steady, 3)
        self.assertEqual(copy["q10"], steady["2018-04"] * board.quantile(changes, Decimal("0.1")))

    def test_seasonal_guess_uses_the_same_months_of_earlier_years(self):
        past = {}
        for year in range(2015, 2021):
            past |= {f"{year}-11": Decimal(10), f"{year + 1}-02": Decimal(11), f"{year}-06": Decimal(50)}
        del past["2021-02"]
        self.assertAlmostEqual(float(board.seasonal(past, "2020-11", "2021-02")), 11)
        self.assertIsNone(board.seasonal({k: v for k, v in past.items() if k > "2017"}, "2020-11", "2021-02"))

    def test_history_range_knows_nothing_from_after_the_forecast(self):
        repo = self.repo({replay.TARGET: replay.FILE})
        first = self.build(repo, self.save_prices())[2]
        with open(self.folder / "prices.csv", "a", encoding="utf-8") as file:
            file.write("Rice,2027-01,2027-02-12,99\nRice,2026-10,2027-01-02,99\n")
        second = self.build(repo, str(self.folder / "prices.csv"))[2]
        self.assertEqual([e.ranges for e in first], [e.ranges for e in second])
        self.assertEqual([e.f for e in first], [e.f for e in second])

    def test_blocks_of_months_give_a_wide_interval_and_the_plain_average(self):
        pairs = [(f"{y}-{m:02}", y % 2) for y in range(2010, 2020) for m in range(1, 13) for _ in range(5)]
        result = board.average(pairs)
        self.assertEqual((result.value, result.count, result.months), (0.5, 600, 120))
        # 600 independent values would give about 0.08.
        self.assertGreater(result.high - result.low, 0.2)
        self.assertEqual(result, board.average(pairs))
        self.assertIsNone(board.average([]))

    def test_few_blocks_widen_the_interval(self):
        # Student's t for 97.5% is 3.182 with 3 degrees of freedom and 2.131 with 15.
        self.assertAlmostEqual(board.widen(24), 3.182 / 1.96 * (4 / 3) ** 0.5, delta=0.03)
        self.assertAlmostEqual(board.widen(96), 2.131 / 1.96 * (16 / 15) ** 0.5, delta=0.01)
        self.assertFalse(board.average([(f"2020-{m:02}", m) for m in range(1, 12)]).spread)

    def test_no_verdict_before_enough_months(self):
        pairs = [(f"2020-{m:02}", 0) for m in range(1, 13)]
        self.assertEqual(board.coverage_verdict(80, board.average(pairs)), "too early to say")
        pairs += [(f"{y}-{m:02}", 0) for y in (2021, 2022) for m in range(1, 13)]
        self.assertEqual(board.coverage_verdict(80, board.average(pairs)), "too narrow")


class Input(Folder):
    def test_pending_then_scored_then_overdue(self):
        repo = self.repo({replay.TARGET: replay.FILE})
        empty = self.save_prices("early.csv", without=["2027-02"])
        self.assertEqual({e.state for e in self.build(repo, empty, date(2027, 1, 5))[2]}, {"pending"})
        self.assertEqual({e.state for e in self.build(repo, self.save_prices())[2]}, {"scored"})
        late = self.build(repo, empty, date(2027, 6, 1))[2]
        self.assertEqual({e.reason for e in late}, {"no price found by 2027-06-01"})

    def test_one_bad_file_does_not_stop_the_others(self):
        bad = {
            "words.csv": "made,month,product,price\n2026-12-29,2027-02,Rice,cheap\n",
            "date.csv": "made,month,product,price\nyesterday,2027-02,Rice,11\n",
            "chance.csv": "made,month,product,price,prob_jump_10pct\n2026-12-29,2027-02,Rice,11,1.5\n",
            "range.csv": "made,month,product,price,q10,q90\n2026-12-29,2027-02,Rice,11,12,9\n",
            "broken.csv": 'made,month,product,price\n"2026-12-29,2027-02\n',
            "empty.csv": "",
            "short.csv": "made,month,product,price\n2026-12-29,2027-02\n",
        }
        repo = self.repo({replay.TARGET: replay.FILE, **bad})
        text, _, entries, _ = self.build(repo, self.save_prices())
        by_file = {}
        for e in entries:
            by_file.setdefault(Path(e.row.path).name, []).append(e)
        self.assertEqual([e.state for e in by_file[replay.TARGET]], ["scored"] * 3)
        self.assertIn("not a price", by_file["words.csv"][0].reason)
        self.assertIn("not a date", by_file["date.csv"][0].reason)
        # The price is still scored when only the extra column is wrong.
        self.assertEqual(by_file["chance.csv"][0].state, "scored")
        self.assertIsNone(by_file["chance.csv"][0].chance)
        self.assertEqual(by_file["range.csv"][0].ranges, [])
        for name in ("broken.csv", "empty.csv", "short.csv"):
            self.assertIn(name, text.split("### Files with errors")[1])

    def test_missing_prices_are_reported_and_the_page_is_still_written(self):
        repo = self.repo({replay.TARGET: replay.FILE})
        text, web, entries, problems = self.build(repo, str(self.folder / "none.csv"))
        self.assertEqual(len(problems), 1)
        self.assertIn("Missing prices", text)
        self.assertTrue(web.endswith("</html>\n"))

    def test_hostile_names_are_escaped(self):
        name = '<script>alert(1)</script> | [x](javascript:1)'
        repo = self.repo({"x.csv": f'made,month,product,price\n2026-12-29,2027-02,"{name}",11\n'})
        text, web, _, _ = self.build(repo, self.save_prices(), date(2027, 1, 5))
        self.assertNotIn("<script", web)
        self.assertNotIn("<script", text)
        self.assertNotRegex(text, r"[^\\]\]\(javascript")
        self.assertIn(r"\|", text)

    def test_known_file_formats_find_their_prices(self):
        def find(path, product):
            row = forecast_history.Row(path, (), {"product": product})
            return board.locate(row, "forecasts", board.read_sources())[1:]

        cases = {
            ("forecasts/sao-paulo-2027-02.csv", "Rice"): ("dieese", "sao-paulo", "Arroz"),
            ("forecasts/sao-paulo-2027-02-v2.csv", "Rice"): ("dieese", "sao-paulo", "Arroz"),
            ("forecasts/brazil-2027-02/belem.csv", "Coffee"): ("dieese", "belem", "Café"),
            ("forecasts/brazil-2027-02-basket.csv", "Basic basket, Belém"): ("dieese", "belem", "Cesta"),
            ("forecasts/vitoria-2027-02.csv", "ACUCAR / CRISTAL"): ("conab", "vitoria", "ACUCAR / CRISTAL"),
        }
        for (path, product), expected in cases.items():
            with self.subTest(path):
                self.assertEqual(find(path, product), expected)
        self.assertEqual(find("forecasts/icms-campo-grande.csv", "")[0], "other")
        self.assertEqual(board.read_chance({"prob_rise_5pct": "0.14"}), (5, Decimal("0.14")))


class Prices(Folder):
    def test_a_revision_is_added_and_the_first_price_stays(self):
        path = self.folder / "city.csv"
        board.store(path, {"Arroz": {"2026-11": "5.14"}}, "dieese", date(2026, 12, 30))
        board.store(path, {"Arroz": {"2026-11": "5.14", "2026-12": "5.20"}}, "dieese", date(2027, 1, 9))
        board.store(path, {"Arroz": {"2026-11": "5.99"}}, "dieese", date(2027, 2, 1))
        saved = score.read_prices(path)["Arroz"]
        # The day we saw it, or the 12th of the next month if that is earlier.
        self.assertEqual(saved["2026-11"], [(date(2026, 12, 12), Decimal("5.14")), (date(2027, 2, 1), Decimal("5.99"))])
        self.assertEqual(saved["2026-12"], [(date(2027, 1, 9), Decimal("5.20"))])

    def test_a_failed_city_keeps_its_prices_and_does_not_stop_the_others(self):
        old = self.folder / "dieese" / "natal.csv"
        board.store(old, {"Arroz": {"2026-11": "5.00"}}, "dieese", date(2026, 12, 1))
        os.utime(old, (0, 0))
        before = old.read_bytes()
        row = "<tr><td>11-2026</td>" + "<td>5,14</td>" * 14 + "</tr>"

        def fetch(city, products, path, end):
            self.assertEqual(end, "032027")
            path.write_text("<html>Try later</html>" if city == "1" else row + "\n", encoding="utf-8")
            return path

        cities = [("1", "Natal", ""), ("2", "São Paulo", "")]
        needs = {("dieese", "natal"): set(), ("dieese", "sao-paulo"): set(), ("dieese", "atlantis"): set()}
        with (
            mock.patch.object(board.dieese_forecast, "list_dieese_capitals", return_value=(cities, [])),
            mock.patch.object(board.dieese_forecast, "fetch_city_html", side_effect=fetch) as web,
        ):
            problems = board.refresh(needs, self.folder, TODAY, wait=0)
            self.assertEqual(web.call_count, 4)  # Three tries for one city, one for the other.
        self.assertEqual(old.read_bytes(), before)
        self.assertTrue((self.folder / "dieese" / "sao-paulo.csv").exists())
        self.assertEqual(len(problems), 2)
        self.assertRegex(" ".join(problems), "atlantis.*natal|natal.*atlantis")

    def test_no_network_is_a_warning(self):
        with (
            mock.patch.object(board.dieese_forecast, "list_dieese_capitals", side_effect=OSError("down")),
            mock.patch.object(board.conab_prices, "fetch", side_effect=OSError("down")),
        ):
            problems = board.refresh({("dieese", "natal"): set(), ("conab", "vitoria"): set()}, self.folder, TODAY, wait=0)
        self.assertEqual(len(problems), 2)

    def test_a_crash_while_writing_keeps_the_old_page(self):
        path = self.folder / "page.md"
        path.write_text("old")
        with mock.patch("os.replace", side_effect=OSError), self.assertRaises(OSError):
            board.write_atomic(path, "new")
        self.assertEqual((path.read_text(), list(self.folder.iterdir())), ("old", [path]))

    def test_conab_city_and_first_copy(self):
        def row(price):
            return {"id": "1", "product": "ACUCAR / CRISTAL", "city": "VITÓRIA-ES", "uf": "ES", "month": "2026-11", "price": price}

        copies = [("2026-12-30", [row("3.10")]), ("2027-01-30", [row("3.20")])]
        with mock.patch.object(board.conab_prices, "load", return_value=copies):
            prices = board.conab_series(self.folder, "vitoria", {"ACUCAR / CRISTAL"})
        self.assertEqual(
            prices["ACUCAR / CRISTAL"]["2026-11"],
            [(date(2026, 12, 28), Decimal("3.10")), (date(2027, 1, 30), Decimal("3.20"))],
        )


class Page(Folder):
    def test_html_is_self_contained_and_tables_are_complete(self):
        repo = self.repo({replay.TARGET: replay.FILE})
        text, web, _, _ = self.build(repo, self.save_prices())
        self.assertIn("width=device-width", web)
        self.assertNotRegex(web, r"<script|<link|src=|https?://")
        for tag in ("table", "tr", "details", "div", "svg"):
            self.assertEqual(len(re.findall(rf"<{tag}\b", web)), web.count(f"</{tag}>"), tag)
        widths = [line.count("|") - line.count(r"\|") for line in text.splitlines()]
        for before, after in zip(widths, widths[1:]):
            self.assertTrue(not before or not after or before == after)
        self.assertFalse(any(line != line.rstrip() for line in (text + web).splitlines()))


class Replay(Folder):
    def test_past_forecasts_use_only_earlier_prices(self):
        months = [board.shift("2005-01", k) for k in range(140)]
        prices = {
            name: {m: [(board.released(m, "dieese", date.max), Decimal(100 + (k * 7) % 11))] for k, m in enumerate(months)}
            for name in ("Cesta", "Arroz", "Carne", "Óleo", "Açúcar", "Café")
        }
        every = list(replay.past_forecasts("x", prices))
        cut = {name: {m: v for m, v in series.items() if m <= "2015-06"} for name, series in prices.items()}
        early = list(replay.past_forecasts("x", cut))
        self.assertTrue(early)
        self.assertEqual(early, every[: len(early)])


if __name__ == "__main__":
    unittest.main()

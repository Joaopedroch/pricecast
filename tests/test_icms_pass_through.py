import csv
import gzip
import io
import json
import math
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
    import icms_pass_through as icms


@unittest.skipIf(np is None, "needs numpy")
class IcmsPassThrough(unittest.TestCase):
    def made_up(self, share, items=30, noise=0.004):
        """Invented prices with a known share of each tax rise passed on."""
        dice = np.random.default_rng(1)
        rise = icms.doses()[:, :, icms.LEADS :].sum(axis=2) / icms.LAGS
        months, areas = rise.shape
        goods = {}
        for number in range(items):
            common = dice.normal(0, 0.03, (months, 1))
            habit = np.linspace(-0.002, 0.002, areas)
            changes = common + habit + share * rise + dice.normal(0, noise, (months, areas))
            changes[dice.random((months, areas)) < 0.1] = np.nan
            goods[f"{number}"] = (changes, np.ones((months, areas)))
        return goods

    def test_dose(self):
        self.assertAlmostEqual(icms.full_pass_through(18, 20), math.log(0.82 / 0.80))
        table = icms.doses()
        place = list(icms.AREAS).index("2301")
        row = icms.month_number("202401") - icms.MONTHS[0]
        self.assertAlmostEqual(table[row, place, icms.LEADS], math.log(0.82 / 0.80))
        self.assertAlmostEqual(table[row - 3, place, 0], math.log(0.82 / 0.80))
        self.assertEqual(table[:, list(icms.AREAS).index("3501")].sum(), 0)

    def test_groups_do_not_overlap(self):
        starts = [code for codes in icms.GROUPS.values() for code in codes.split()]
        for one in starts:
            others = [other for other in starts if other != one]
            self.assertFalse(any(one.startswith(other) for other in others), one)
        self.assertEqual(icms.group_of("1112003"), "Packaged groceries")
        self.assertEqual(icms.group_of("1101002"), "Basic foods")
        self.assertIsNone(icms.group_of("5104001"))

    def test_known_share_comes_back(self):
        for share in (0, 0.5, 1):
            effects = icms.fit(icms.condense(self.made_up(share)), icms.doses())
            self.assertAlmostEqual(icms.after(effects), share, delta=0.12)
            self.assertAlmostEqual(icms.before(effects), 0, delta=0.12)

    def test_chance_separates_effect_from_nothing(self):
        real, _ = icms.chance(icms.condense(self.made_up(1)), icms.after, 200)
        self.assertLess(real, 0.02)

    def test_one_area_out(self):
        items = self.made_up(0.5, items=8)
        spread, found = icms.jackknife(items, icms.doses(), [icms.after])
        self.assertEqual(found.shape, (len(icms.AREAS), 1))
        self.assertGreater(spread[0], 0)

    def test_partial_download_cannot_generate_a_forecast(self):
        result = {"classificacoes": [{"categoria": {"1": "1112003.Biscoito"}}], "series": []}
        data = json.dumps([{"id": "63", "resultados": [result]}]).encode()
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / "ipca-0.json.gz").write_bytes(gzip.compress(data))
            with self.assertRaisesRegex(ValueError, "expected 56"):
                icms.forecast(folder, "2026-12-30")
            with patch.object(icms, "ITEM_COUNTS", {"Packaged groceries": 1}):
                with self.assertRaisesRegex(ValueError, "Incomplete monthly data"):
                    icms.load(folder)

    def test_score(self):
        """Campo Grande rises 1% more than the others in one of four months."""
        months = ["202703", "202704", "202705", "202706"]
        series = []
        for area, (state, _) in icms.AREAS.items():
            values = dict.fromkeys(months, "0.50")
            if state == "MS":
                values["202704"] = "1.505"
            series.append({"localidade": {"id": area}, "serie": values})
        result = {"classificacoes": [{"categoria": {"1": "1112003.Biscoito"}}], "series": series}
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            answer = [{"id": "63", "resultados": [result]}]
            data = json.dumps(answer).encode()
            (folder / "ipca-0.json.gz").write_bytes(gzip.compress(data))
            plan = folder / "plan.csv"
            with open(plan, "w", newline="") as output:
                writer = csv.writer(output)
                writer.writerow("state,first_month,months,expected,low,high,full,usual_lead".split(","))
                writer.writerow(["MS", "202703", 4, 0.8, -1, 2, 2.44, 0.1])
            with self.assertRaisesRegex(ValueError, "expected 56"):
                icms.score(folder, plan)
            with patch.object(icms, "ITEM_COUNTS", {"Packaged groceries": 1}), redirect_stdout(io.StringIO()) as text:
                actual = icms.score(folder, plan)
            self.assertAlmostEqual(actual, 100 * math.log(1.01) - 0.1, places=3)
            self.assertIn("range: yes", text.getvalue())


if __name__ == "__main__":
    unittest.main()

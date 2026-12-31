"""Offline tests for tools/regional_impact.py. The budget tables here are invented."""

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import regional_impact as ri

HEADER = ["Até 1 908 (2)"] + [f"Mais de {n}" for n in ("1 908", "2 862", "5 724", "9 540", "14 310")] + [
    "Mais de\n23 850"
]


def sheet(rows):
    """A worksheet in which every cell holds an inline number or a shared string index."""
    lines = []
    for number, cells in enumerate(rows, 1):
        parts = []
        for column, value in cells.items():
            kind = " t='s'" if isinstance(value, int) else ""
            parts.append(f"<c r='{column}{number}'{kind}><v>{value}</v></c>")
        lines.append(f"<row r='{number}'>{''.join(parts)}</row>")
    return (
        "<worksheet xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>"
        f"<sheetData>{''.join(lines)}</sheetData></worksheet>"
    )


def workbook(path, consumption, at_home, classes=HEADER):
    strings = classes + ["Total", "  Despesas de consumo", "Alimentação no domicílio"]
    index = {text: n for n, text in enumerate(strings)}
    header = {"B": index["Total"], **{c: index[t] for c, t in zip("CDEFGHI", classes)}}
    first = [header, {"A": index["  Despesas de consumo"], **dict(zip(ri.COLUMNS, map(float, consumption)))}]
    third = [header, {"A": index["Alimentação no domicílio"], **dict(zip(ri.COLUMNS, map(float, at_home)))}]
    shared = "".join(f"<si><t>{text}</t></si>" for text in strings)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "xl/sharedStrings.xml",
            f"<sst xmlns='http://schemas.openxmlformats.org/spreadsheetml/2006/main'>{shared}</sst>",
        )
        archive.writestr("xl/worksheets/sheet1.xml", sheet(first))
        archive.writestr("xl/worksheets/sheet2.xml", sheet([]))
        archive.writestr("xl/worksheets/sheet3.xml", sheet(third))


class Budgets(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.patch = mock.patch.object(ri, "CACHE", self.folder)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def write_all(self, classes=HEADER):
        for prefix in ri.REGIONS.values():
            workbook(
                self.folder / f"Tab {prefix}.1 até {prefix}.4.xls.xlsx",
                [1000, 400, 500, 600, 800, 1000, 1500, 2000],
                [200, 100, 110, 120, 130, 140, 150, 160],
                classes,
            )

    def test_reads_the_total_and_seven_classes_of_each_region(self):
        self.write_all()
        data = ri.budgets()
        self.assertEqual(list(data), list(ri.REGIONS))
        self.assertEqual(data["South"][0], (ri.ALL, 200.0, 1000.0))
        self.assertEqual(data["South"][1], ("Up to 1,908", 100.0, 400.0))
        self.assertEqual(data["South"][-1], ("Over 23,850", 160.0, 2000.0))

    def test_refuses_classes_in_another_order(self):
        self.write_all(list(reversed(HEADER)))
        with self.assertRaises(SystemExit):
            ri.budgets()

    def test_asks_to_fetch_when_the_tables_are_missing(self):
        with self.assertRaisesRegex(SystemExit, "fetch"):
            ri.budgets()


class Forecast(unittest.TestCase):
    def test_every_capital_has_a_november_cost_and_a_forecast(self):
        changes = ri.basket_changes()
        self.assertEqual(len(changes), 16)
        november, forecast, low, high = changes["Curitiba"]
        self.assertEqual(november, 921.49)
        self.assertLess(low, forecast)
        self.assertLess(forecast, high)

    def test_region_change_averages_the_capitals(self):
        changes = {"Curitiba": (100, 98, 90, 110), "Florianópolis": (200, 190, 180, 220), "Porto Alegre": (50, 50, 45, 55)}
        forecast, low, high = ri.region_change("South", changes)
        self.assertAlmostEqual(forecast, (-2 - 5 + 0) / 3)
        self.assertAlmostEqual(low, (-10 - 10 - 10) / 3)
        self.assertAlmostEqual(high, (10 + 10 + 10) / 3)


class Rows(unittest.TestCase):
    def rows(self):
        data = {region: [(ri.ALL, 100.0, 1000.0), ("Up to 1,908", 50.0, 250.0)] for region in ri.REGIONS}
        changes = {c: (100, 102, 95, 110) for names in ri.CAPITALS.values() for c in names}
        return ri.build_rows(data, changes)

    def test_budget_effect_is_the_food_share_times_the_basket_change(self):
        low = self.rows()[1]
        self.assertEqual(low["food_at_home_share_pct"], 20.0)
        self.assertEqual(low["basket_change_pct"], 2.0)
        self.assertEqual(low["budget_points"], 0.4)
        self.assertEqual(low["budget_points_low"], -1.0)
        self.assertEqual(low["budget_points_high"], 2.0)
        self.assertEqual(low[f"budget_points_if_{ri.RISE}pct_rise"], 1.0)

    def test_page_lists_every_region(self):
        text = ri.page(self.rows())
        for region in ri.REGIONS:
            self.assertIn(f"<td>{region}</td>", text)
        self.assertIn("Example: a family in the South earning up to R$1,908 spends 20.0%", text)

class Map(unittest.TestCase):
    def geojson(self, codes):
        features = []
        for n, code in enumerate(codes):
            square = [[-60 + n, -10], [-59 + n, -10], [-59 + n, -9], [-60 + n, -9], [-60 + n, -10]]
            features.append({"properties": {"codarea": code}, "geometry": {"type": "Polygon", "coordinates": [square]}})
        path = Path(tempfile.mkdtemp()) / "regions.geojson"
        path.write_text(json.dumps({"type": "FeatureCollection", "features": features}), encoding="utf-8")
        return path

    def test_area_codes_follow_the_order_of_the_regions(self):
        shapes = ri.region_shapes(self.geojson(["1", "2", "3", "4", "5"]))
        self.assertEqual(list(shapes), list(ri.REGIONS))
        self.assertEqual(shapes["South"][0][0], [-57, -10])

    def test_refuses_a_map_without_the_five_regions(self):
        with self.assertRaises(SystemExit):
            ri.region_shapes(self.geojson(["1", "2", "3", "4", "4"]))

    def test_map_page_draws_both_income_groups(self):
        shapes = ri.region_shapes(self.geojson(["1", "2", "3", "4", "5"]))
        text = ri.map_page(Rows().rows(), shapes)
        self.assertEqual(text.count("<svg"), 2)
        self.assertEqual(text.count("<path"), 10)
        self.assertIn("Families earning up to R$1,908 a month", text)


if __name__ == "__main__":
    unittest.main()

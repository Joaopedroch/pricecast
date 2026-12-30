"""Offline tests with invented prices whose true pass-through is known."""
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

try:
    import numpy as np
except ModuleNotFoundError as exc:
    if exc.name != "numpy":
        raise
    raise unittest.SkipTest("The fuel study needs NumPy") from exc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import fuel_tax_pass_through as ft  # noqa: E402


def prices(share, dose, start="2022-01-02", week0="2022-07-03", noise=0.0, seed=0):
    """Every state has its own level, all share a national path, and pass on `share` of the tax at once."""
    rng = np.random.default_rng(seed)
    out = {}
    for i, s in enumerate(ft.STATES.values()):
        for t, w in enumerate(ft.weeks_from(start, 45)):
            p = 7 + i / 50 - t / 40 + (share * dose[s] if w >= week0 else 0) + rng.normal(0, noise)
            out[s, w] = (p, 10)
    return out


class Estimate(unittest.TestCase):
    def setUp(self):
        self.d = ft.load_doses()

    def test_recovers_a_known_share(self):
        for share in (0, 0.6, 1):
            y = ft.change(prices(share, self.d["cut"]), *ft.WINDOWS["cut"])
            self.assertAlmostEqual(ft.slope(y, self.d["cut"]), share, places=9)

    def test_range_covers_the_truth_and_shuffling_agrees(self):
        y = ft.change(prices(0.8, self.d["cut"], noise=0.05), *ft.WINDOWS["cut"])
        b, low, high, _ = ft.fit(y, self.d["cut"])
        self.assertTrue(low < 0.8 < high)
        self.assertLess(ft.shuffle_p(y, self.d["cut"], 500), 0.01)

    def test_control_removes_a_second_tax(self):
        d = self.d
        both = {s: 0.5 * d["cut"][s] + 2 * d["cut_diesel"][s] for s in d["cut"]}
        self.assertAlmostEqual(ft.slope(both, d["cut"], [d["cut_diesel"]]), 0.5, places=9)

    def test_gap_is_the_difference_of_slopes(self):
        d = self.d
        r = ft.gap({s: v for s, v in d["cut"].items()}, d["cut"], {s: 0.4 * v for s, v in d["june"].items()}, d["june"])
        self.assertAlmostEqual(r[0], -0.6, places=9)

    def test_false_dates_see_nothing_before_the_cut(self):
        fake = ft.false_dates(prices(1, self.d["cut"], start="2021-11-07"), self.d["cut"])
        self.assertGreater(len(fake), 10)
        self.assertTrue(all(abs(f[1]) < 1e-9 for f in fake))

    def test_weekly_slopes_jump_in_week_zero(self):
        w = {k: b for k, _, b, _, _ in ft.by_week(prices(1, self.d["cut"]), self.d["cut"], "2022-06-12")}
        self.assertAlmostEqual(w[0], 0, places=9)
        self.assertAlmostEqual(w[1], 1, places=9)

    def test_national_step_is_ranked_against_ordinary_weeks(self):
        weeks = ft.weeks_from("2023-08-06", 30)
        flat = {(s, w): (5 + (0.2 if w >= weeks[15] else 0), 10) for s in ft.STATES.values() for w in weeks}
        (_, step, rare, n), = ft.national_steps(flat, [weeks[14]])
        self.assertAlmostEqual(step, 0.2)
        self.assertEqual((n, round(rare * n)), (26, 2))


class Doses(unittest.TestCase):
    def test_table(self):
        d = ft.load_doses()
        self.assertTrue(all(set(v) == set(ft.STATES.values()) for v in d.values()))
        self.assertAlmostEqual(d["cut"]["RJ"], -1.25)
        # Rio Grande do Sul's treasury published R$0.71 for the same cut.
        self.assertAlmostEqual(d["cut"]["RS"], -(1.5446 - 0.8348), places=2)
        self.assertEqual(sum(v > 0 for v in d["spring"].values()), 12)


class Reader(unittest.TestCase):
    def test_reads_only_the_rows_it_needs(self):
        names = ["DATA INICIAL", "ESTADO", "PRODUTO", "NÚMERO DE POSTOS PESQUISADOS", "PREÇO MÉDIO REVENDA",
                 "ACRE", "GASOLINA COMUM", "GLP"]
        cell = lambda col, row, v, text: f'<c r="{col}{row}"{" t=" + chr(34) + "s" + chr(34) if text else ""}><v>{v}</v></c>'  # noqa: E731,E501
        rows = ["".join(cell(c, 1, i, True) for i, c in enumerate("ABCDE"))]
        for n, fuel in ((2, 6), (3, 7)):
            rows.append(cell("A", n, 44724, False) + cell("B", n, 5, True) + cell("C", n, fuel, True)
                        + cell("D", n, 12, False) + cell("E", n, 7.25, False))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.xlsx"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("xl/sharedStrings.xml", "<sst>" + "".join(f"<si><t>{n}</t></si>" for n in names) + "</sst>")
                z.writestr("xl/worksheets/sheet1.xml", "".join(f'<row r="{i}">{r}</row>' for i, r in enumerate(rows, 1)))
            self.assertEqual(ft.extract(path, "2022-01-01", "2022-12-31"),
                             [["2022-06-12", "AC", "", "gasoline", 12, 7.25]])


if __name__ == "__main__":
    unittest.main()

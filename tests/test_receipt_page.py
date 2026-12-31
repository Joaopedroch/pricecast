"""Tests for tools/receipt_page.py. The February 2027 prices here are invented.

They live in a temporary folder and never reach docs/. The browser tests need
`pip install playwright` and `playwright install chromium`, and are skipped without them.
"""

import csv
import re
import shutil
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import basket_forecast as basket
import dieese_forecast as v2
import receipt_page as receipt

PAGE = ROOT / "docs" / "february-receipt.html"
PRICES = ROOT / "docs" / "february-receipt-prices.csv"
EMPTY = "product,month,published,price\n"
INVENTED = """product,month,published,price
"Basic basket, São Paulo",2027-02,2027-04-06,999.99
"Basic basket, São Paulo",2027-02,2027-03-05,1040.00
"Basic basket, Recife",2027-02,2027-03-05,690.00
"Basic basket, Recife",2026-11,2026-12-05,1.00
"Basic basket, Goiânia",2027-02,2027-03-05,1000.00
"Basic basket, Natal",2027-02,2027-03-05,
"""


def rows(path):
    with open(ROOT / path, encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def baskets():
    """Read the frozen baskets again, without the tool: {city: (November, forecast, q10, q90)}."""
    text = (ROOT / "docs/whole-basket.md").read_text(encoding="utf-8")
    november = {m[1]: Decimal(m[2]) for m in re.finditer(r"^\| ([^|]+) \| ([\d.]+) \| [\d.]+ \| [\d.]+ to", text, re.M)}
    return {
        city: (november[city], *(Decimal(row[k]) for k in ("price", "q10", "q90")))
        for row in rows("forecasts/brazil-2027-02-basket.csv")
        for city in [row["product"].removeprefix("Basic basket, ")]
    }


class Copy(unittest.TestCase):
    """Works on a copy of the files the page is made from."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        copy_inputs(self.root)

    def edit(self, path, old, new):
        path = self.root / path
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def february(self, text=INVENTED):
        (self.root / "docs/february-receipt-prices.csv").write_text(text, encoding="utf-8")
        return {city["name"]: city["february"] for city in receipt.load(self.root)["cities"]}


def copy_inputs(root, february=EMPTY):
    """Copy the forecasts and the tables to `root`, with these February prices instead of the real ones."""
    shutil.copytree(ROOT / "forecasts", root / "forecasts")
    (root / "docs").mkdir()
    for path in (ROOT / "docs").glob("*.md"):
        shutil.copy(path, root / "docs")
    (root / "docs/february-receipt-prices.csv").write_text(february, encoding="utf-8")


class DigitChances(unittest.TestCase):
    def check(self, points, shown, expected):
        found = receipt.digit_chances(points, shown)
        self.assertEqual(len(found), len(expected))
        for one, other in zip(found, expected):
            self.assertAlmostEqual(one, other, places=9)

    def test_a_range_inside_one_hundred_keeps_its_first_digit(self):
        # 910 to 970 holds 80% of the chance. All of it starts with 9. 930 to 939.99 is 10 of 60 reais,
        # 0.8 / 6. The digit 4 before the point covers 6 of 60 reais. Each cents digit is 1 in 10.
        self.check([(910, 0.1), (970, 0.9)], 934.56, [0.8, 0.8 / 6, 0.08, 0.08, 0.08])

    def test_a_range_across_a_thousand_splits_the_first_digits(self):
        # 980 to 1040: 40 of 60 reais start with 10. Only 1000 to 1009.99 has a 0 in the tens.
        two_thirds = 0.8 * 40 / 60
        self.check([(980, 0.1), (1040, 0.9)], 1005.00, [two_thirds, two_thirds, 0.8 / 6, 0.08, 0.08, 0.08])

    def test_uneven_chance_is_followed(self):
        # Half of the 80% lies in 100 to 110 and half in 110 to 150, so 110 to 119.99 has 0.4 / 4.
        points = [(100, 0.1), (110, 0.5), (150, 0.9)]
        self.assertAlmostEqual(receipt.digit_chances(points, 105)[1], 0.4)
        self.assertAlmostEqual(receipt.digit_chances(points, 115)[1], 0.1)

    def test_chance_outside_the_range_is_never_counted(self):
        for city in receipt.load(ROOT)["cities"]:
            for amount in [city, *city["foods"]]:
                self.assertLessEqual(max(amount["chances"]), 0.8 + 1e-9)


class BasketPoints(unittest.TestCase):
    def test_the_chance_of_a_rise_is_a_point_when_it_falls_inside(self):
        # November 100 and a 20% chance of a 5% rise put 80% of the chance below 105.
        self.assertEqual(
            receipt.basket_points(90, 98, 112, november=100, rise=0.2),
            [(90, 0.1), (98, 0.5), (105, 0.8), (112, 0.9)],
        )

    def test_a_rise_below_the_forecast_or_outside_the_range_is_left_out(self):
        plain = [(90, 0.1), (98, 0.5), (112, 0.9)]
        self.assertEqual(receipt.basket_points(90, 98, 112, november=90, rise=0.6), plain)
        self.assertEqual(receipt.basket_points(90, 98, 112, november=110, rise=0.05), plain)


class RealForecasts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = receipt.load(ROOT)
        cls.city = {city["name"]: city for city in cls.data["cities"]}

    def test_first_digits_match_the_hand_calculation(self):
        # Sao Paulo: 964.60 (10%), 1007.18 (50%). Below 1000 inside the range: 0.4 x 35.40 / 42.58.
        self.assertAlmostEqual(self.city["São Paulo"]["chances"][0], 0.8 - 0.4 * 35.40 / 42.58, places=6)
        # Recife: 5% above 758.02 is 795.921 (88.4%) and 801.25 is 90%. Only 1.25 of 5.329 is above 800.
        self.assertAlmostEqual(self.city["Recife"]["chances"][0], 0.8 - 0.016 * 1.25 / 5.329, places=6)

    def test_what_the_page_says_about_the_first_digit_holds_in_every_city(self):
        for name, city in self.city.items():
            first, rest = city["chances"][0], city["chances"][-4:]
            self.assertGreater(first, 0.4, name)
            self.assertLess(max(rest), 0.12, name)

    def test_food_lines_use_the_quantity_of_the_region(self):
        beef = {name: city["foods"][0] for name, city in self.city.items()}
        self.assertEqual(beef["São Paulo"]["name"], "Beef")
        self.assertAlmostEqual(beef["São Paulo"]["price"], 368.28)  # 6 kg x 61.38
        self.assertAlmostEqual(beef["Recife"]["price"], 229.32)  # 4.5 kg x 50.96

    def test_no_potato_and_less_beef_is_true_of_the_marked_capitals_only(self):
        marked = {city["id"] for city in self.data["cities"] if city["north"]}
        quantity = {city["id"]: basket.quantities(city["id"]) for city in self.data["cities"]}
        self.assertEqual({name for name, foods in quantity.items() if "Batata" not in foods}, marked)
        self.assertEqual({name for name, foods in quantity.items() if foods["Carne"] < 6}, marked)
        self.assertEqual({len(foods) for name, foods in quantity.items() if name in marked}, {12})
        # The mark is one bar over neighbours, so the marked receipts must hang side by side.
        self.assertEqual({city["id"] for city in self.data["cities"][-len(marked):]}, marked)


class Prices(Copy):
    def test_the_first_publication_wins_in_any_order(self):
        self.assertEqual(self.february()["São Paulo"], 1040.00)

    def test_a_missing_price_stays_missing(self):
        found = self.february()
        self.assertIsNone(found["Natal"])
        self.assertIsNone(found["Aracaju"])

    def test_other_months_are_not_february(self):
        self.assertEqual(self.february()["Recife"], 690.00)

    def test_a_misspelled_city_is_refused(self):
        with self.assertRaisesRegex(ValueError, "Sao Paulo"):
            self.february(INVENTED.replace("São Paulo", "Sao Paulo"))

    def test_a_price_from_before_the_forecast_is_refused(self):
        with self.assertRaisesRegex(ValueError, "2026-12-29"):
            self.february(INVENTED.replace("2027-03-05,690", "2026-12-29,690"))


class Page(Copy):
    def test_the_committed_page_is_the_one_its_files_make(self):
        """An invented price, a hand edit or a forgotten rebuild all fail here."""
        same = PAGE.read_text(encoding="utf-8") == receipt.page(receipt.load(ROOT))
        self.assertTrue(same, "run tools/receipt_page.py")

    def test_the_opening_before_march_matches_a_separate_count(self):
        found = baskets().values()
        self.assertEqual(len(found), 16)
        cheaper = sum(forecast < november for november, forecast, _, _ in found)
        self.assertTrue(all(low <= november <= high for november, _, low, high in found))
        opening = self.opening()
        self.assertIn(f"{cheaper} of 16 baskets are forecast cheaper than in November", opening)
        self.assertIn("Cities move together", opening)
        self.assertIn("November's price is still inside every range", opening)

    def test_the_table_has_every_published_number(self):
        text = receipt.page(receipt.load(ROOT))
        for city, numbers in baskets().items():
            november, forecast, low, high = (f"{n:.2f}" for n in numbers)
            self.assertIn(f"<td>{city}</td><td>{november}</td><td>{forecast}</td><td>{low} to {high}</td>", text)
        foods = {v2.slugify(city): f"forecasts/brazil-2027-02/{v2.slugify(city)}.csv" for city in baskets()}
        foods["sao-paulo"] = "forecasts/sao-paulo-2027-02-v2.csv"
        for city in baskets():
            for row in rows(foods[v2.slugify(city)]):
                name = f"{city}, {row['product'].lower()}"
                self.assertIn(f"<td>{name}</td><td>{row['price']}</td><td>{row['q10']} to {row['q90']}</td>", text)
        self.assertNotIn("<td>0%</td>", text)  # A small chance is not no chance.

    def test_the_sentence_about_the_earlier_model_matches_its_files(self):
        warned = {r["product"] for r in rows("forecasts/sao-paulo-2027-02.csv") if r["warning"] == "yes"}
        self.assertEqual(warned, {"Beef", "Rice", "Soybean oil"})
        self.assertFalse([r for r in rows("forecasts/sao-paulo-2027-02-v2.csv") if r["warning"] == "yes"])
        self.assertIn("beef, rice and soybean oil", receipt.page(receipt.load(ROOT)))

    def test_files_that_disagree_stop_the_build(self):
        self.edit("forecasts/brazil-2027-02-basket.csv", "1007.18", "1008.18")
        with self.assertRaisesRegex(ValueError, "São Paulo"):
            receipt.load(self.root)

    def test_march_opening_matches_the_hand_calculation(self):
        before = receipt.page(receipt.load(self.root))
        self.february()
        opening = self.opening()
        # Sao Paulo 1040 is inside 964.60 to 1084.27. Recife 690 and Goiania 1000 are outside.
        self.assertIn("inside the likely range in 1 of 3 capitals", opening)
        # Misses: 32.82 / 1040, 49.83 / 690 and 95.09 / 1000. November: 21.51, 68.02 and 101.55.
        self.assertIn("missed by 6.6% on average", opening)
        self.assertIn("November's price missed by 7.4%", opening)
        for old in ("before the prices exist", "should publish February"):
            self.assertIn(old, before)
            self.assertNotIn(old, receipt.page(receipt.load(self.root)))

    def opening(self):
        text = re.search(r'<header class="top">(.*?)</header>', receipt.page(receipt.load(self.root)), re.S)[1]
        return " ".join(text.split())


# Text and controls of the open receipt that touch each other, leave the paper or leave the screen.
COLLISIONS = """() => {
  const box = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
  const own = e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim());
  const paper = document.querySelector('.sheet').getBoundingClientRect(), found = [];
  const capital = document.querySelector('#capital');
  if (capital.scrollWidth > capital.clientWidth) found.push('clipped city: ' + capital.value);
  const parts = [...document.querySelectorAll('#receipt *')]
    .filter(e => !e.closest('.sr') && !e.closest('[role=listbox]') && (own(e) || e.matches('input, .number')) && getComputedStyle(e).visibility !== 'hidden')
    .map(e => ({name: e.textContent.trim().slice(0, 18) || e.className.baseVal || e.className, inside: !!e.closest('.sheet'),
      b: e.matches('input, .number') ? e.getBoundingClientRect() : box(e)}));
  for (const [i, p] of parts.entries()) {
    if (p.b.left < -.5 || p.b.right > innerWidth + .5) found.push('off screen: ' + p.name);
    if (p.inside && (p.b.right > paper.right + .5 || p.b.bottom > paper.bottom + .5)) found.push('off paper: ' + p.name);
    for (const q of parts.slice(i + 1))
      if (Math.min(p.b.right, q.b.right) - Math.max(p.b.left, q.b.left) > 1 && Math.min(p.b.bottom, q.b.bottom) - Math.max(p.b.top, q.b.top) > 1)
        found.push(p.name + ' over ' + q.name);
  }
  const dot = document.querySelector('#edge .feb').getBoundingClientRect(), past = box(document.querySelector('.past'));
  if (dot.width && dot.bottom > past.top && dot.top < past.bottom) found.push('price dot over the text under the receipt');
  for (const s of document.querySelectorAll('.strip')) {
    const name = s.querySelector('.city'), nov = s.querySelector('.nov');
    if (getComputedStyle(name).visibility !== 'hidden' && box(name).bottom > nov.getBoundingClientRect().top) found.push('name over mark: ' + name.textContent);
  }
  if (document.documentElement.scrollWidth > innerWidth) found.push('sideways scroll');
  return found;
}"""


@unittest.skipIf(sync_playwright is None, "needs playwright")
class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        for name, prices in (("today", EMPTY), ("march", INVENTED)):
            root = Path(folder.name) / name
            root.mkdir()
            copy_inputs(root, prices)
            setattr(cls, name, root / f"{name}.html")
            getattr(cls, name).write_text(receipt.page(receipt.load(root)), encoding="utf-8")

    def open(self, path=None, width=1280, height=860, city="", **options):
        context = self.browser.new_context(
            viewport={"width": width, "height": height}, **{"reduced_motion": "reduce", **options}
        )
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(5000)
        self.errors, self.loaded = [], []
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on("console", lambda message: message.type == "error" and self.errors.append(message.text))
        page.on("request", lambda request: self.loaded.append(request.url))
        page.goto((path or self.today).as_uri() + city)
        return page

    def city(self, page):
        return page.get_by_role("combobox", name="Capital").input_value()

    def pick(self, page, name):
        picker = page.get_by_role("combobox", name="Capital")
        picker.click()
        page.get_by_role("option", name=name, exact=True).click()
        self.assertEqual(self.city(page), name)

    def total(self, page):
        """The digits a reader sees in the total."""
        return "".join(page.locator("#total [data-digit]").evaluate_all("all => all.map(e => e.dataset.digit)"))

    def strip(self, page, name):
        return page.get_by_role("radio", name=re.compile("^" + name))

    def test_first_screen_says_forecast_and_loads_nothing_else(self):
        page = self.open()
        for text in ("February's receipt, before the prices exist", "FORECAST, NOT A PRICE"):
            box = page.get_by_text(text, exact=True).bounding_box()
            self.assertLess(box["y"] + box["height"], 860)
        self.assertEqual(self.total(page), "100718")
        self.assertEqual([u for u in self.loaded if not u.startswith(("file:", "data:"))], [])
        self.assertEqual(self.errors, [])

    def test_ink_of_a_digit_follows_its_chance(self):
        page = self.open(city="#recife")
        length = "() => document.querySelector('#total [data-digit]').getTotalLength()"
        self.assertEqual(self.total(page), "73983")
        faint = page.evaluate(length)
        page.locator("#edge").focus()
        page.keyboard.press("Home")
        self.assertEqual(self.total(page), "70531")
        # The outline of a dot grows with its radius, so a 79.6% chance has 0.892 of the full outline.
        self.assertAlmostEqual(faint / page.evaluate(length), 0.7962**0.5, delta=0.01)

    def test_search_accents_keyboard_and_cancel(self):
        page = self.open()
        picker = page.get_by_role("combobox", name="Capital")
        picker.click()
        picker.fill("belem")
        picker.press("Enter")
        self.assertEqual(self.city(page), "Belém")
        picker.fill("unknown")
        self.assertTrue(page.get_by_text("No matches").is_visible())
        picker.press("Escape")
        self.assertEqual(self.city(page), "Belém")
        self.assertEqual(picker.get_attribute("aria-expanded"), "false")
        picker.press("ArrowDown")
        picker.press("Home")
        picker.press("Enter")
        self.assertEqual(self.city(page), "São Paulo")
        self.assertTrue(picker.evaluate("e => e === document.activeElement"))

    def test_every_way_to_choose_a_city(self):
        page = self.open()
        self.strip(page, "Belém").click()
        self.assertEqual((self.city(page), self.total(page)), ("Belém", "81649"))
        page.wait_for_url("**#belem")
        page.keyboard.press("ArrowRight")  # The next strip is the next cheaper basket.
        self.assertEqual(self.city(page), "Recife")
        self.pick(page, "Natal")
        self.assertEqual((self.city(page), self.total(page)), ("Natal", "71216"))
        self.assertEqual(self.strip(page, "Natal").get_attribute("aria-checked"), "true")
        page.goto(self.today.as_uri() + "#curitiba")
        self.assertEqual(self.city(page), "Curitiba")
        page.goto(self.today.as_uri() + "#nowhere")
        page.reload()
        self.assertEqual(self.city(page), "São Paulo")
        self.assertEqual(self.errors, [])

    def test_tearing_shows_one_possible_total_and_then_lets_go(self):
        page = self.open()
        edge = page.locator("#edge").bounding_box()
        page.mouse.move(edge["x"] + 60, edge["y"] + 10)
        page.mouse.down()
        page.mouse.move(edge["x"] + 60, edge["y"] + edge["height"] + 200)
        self.assertEqual(self.total(page), "108427")  # It stops at the end of the range.
        self.assertTrue(page.get_by_text("ONE POSSIBLE TOTAL").is_visible())
        page.mouse.up()
        self.assertEqual(self.total(page), "100718")
        self.assertEqual(page.get_by_text("ONE POSSIBLE TOTAL").count(), 0)

    def test_tearing_with_the_keyboard_is_spoken(self):
        page = self.open()
        edge = page.get_by_role("slider")
        edge.focus()
        page.keyboard.press("Home")
        # 1018.49 in November less 964.60 is 53.89.
        self.assertIn("R$ 53.89 less than in November", edge.get_attribute("aria-valuetext"))
        page.keyboard.press("ArrowDown")
        self.assertEqual(edge.get_attribute("aria-valuenow"), "965.60")
        page.keyboard.press("Escape")
        self.assertEqual(self.total(page), "100718")

    def test_touch(self):
        page = self.open(width=390, height=844, has_touch=True, is_mobile=True)
        self.strip(page, "Vitória").tap()
        self.assertEqual(self.city(page), "Vitória")
        # The strips are below the receipt on a phone, so the page goes back up to it.
        page.wait_for_function("document.querySelector('#receipt').getBoundingClientRect().top >= 0")
        # A thumb that lands on the frayed edge still scrolls the page.
        edge = page.locator("#edge")
        edge.scroll_into_view_if_needed()
        box, before = edge.bounding_box(), page.evaluate("scrollY")
        # Send contact points. Some headless Chromium builds turn a synthetic
        # touch scroll into a tap, with no touchmove events at all.
        page.evaluate("addEventListener('scrollend', () => window.swipeEnded = true, {once: true})")
        touch = page.context.new_cdp_session(page)
        x, y = box["x"] + 60, box["y"] + 20
        touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        for dy in range(40, 201, 40):
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y - dy}]})
        touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        page.wait_for_function("window.swipeEnded")
        self.assertGreater(page.evaluate("scrollY"), before + 100)
        self.assertEqual(self.total(page), "90650")
        # The round handle is the part that tears. Pulled past the end, it stops at 982.93.
        edge.scroll_into_view_if_needed()
        box = edge.bounding_box()
        thumb = [{"x": box["x"] + 60, "y": box["y"] + 20}]
        touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": thumb})
        self.assertEqual(self.total(page), "90650")
        touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        box = page.locator("#knob").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y + 200}]})
        self.assertEqual(self.total(page), "98293")
        touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        self.assertEqual(self.total(page), "90650")

    def test_nothing_collides_in_any_city(self):
        for path in (self.today, self.march):
            for width in (320, 360, 390, 768, 1000, 1280):
                page = self.open(path, width=width, height=800)
                for name in baskets():
                    self.pick(page, name)
                    with self.subTest(page=path.name, width=width, city=name):
                        self.assertEqual(page.evaluate(COLLISIONS), [])
                self.assertEqual(self.errors, [])
                page.context.close()

    def test_march_shows_the_first_price_and_never_fills_a_gap(self):
        page = self.open(self.march)
        february = page.locator("#february")
        self.assertIn("R$ 1040.00", february.inner_text())
        self.assertEqual(self.total(page), "100718")  # The forecast keeps its own ink.
        self.pick(page, "Natal")
        self.assertIn("NOT PUBLISHED", february.inner_text())
        self.assertNotIn("R$", february.inner_text())
        self.assertNotIn("999.99", page.content())

    def test_the_committed_page_shows_only_committed_february_prices(self):
        published = {r["product"] for r in rows(PRICES) if r["month"] == "2027-02" and r["price"]}
        page = self.open(PAGE)
        for name in baskets():
            self.pick(page, name)
            self.assertEqual("R$" in page.locator("#february").inner_text(), f"Basic basket, {name}" in published)

    def test_printing_never_mixes_two_hundreds_and_ends_in_the_same_picture(self):
        """Florianopolis is forecast at 966.94 and may pass 1000. A 0 printed over the 9 adds dots to it."""
        dots = "() => document.querySelector('#total path').getAttribute('d').match(/M/g).length"
        still = self.open(city="#florianopolis")
        nine, picture = still.evaluate(dots), still.locator("#total").inner_html()
        page = self.open(city="#florianopolis", reduced_motion="no-preference")
        for _ in range(8):
            page.wait_for_timeout(200)
            self.assertEqual(page.evaluate(dots), nine)
            self.assertEqual(page.locator("#total path").count(), 5)
        page.wait_for_function("still => document.querySelector('#total').innerHTML === still", arg=picture)

    def test_the_numbers_are_there_without_scripts(self):
        page = self.open(java_script_enabled=False)
        page.get_by_text("All the numbers").click()
        self.assertEqual(page.locator("table").first.locator("tbody tr").count(), 16)
        self.assertEqual(page.locator("table").nth(1).locator("tbody tr").count(), 80)


if __name__ == "__main__":
    unittest.main()

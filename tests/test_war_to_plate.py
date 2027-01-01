"""Tests for the page "From Hormuz to the plate" and for the frozen files behind it.

They read only files committed here. The browser tests need `pip install playwright` and
`playwright install chromium`, and are skipped without them.
"""

import hashlib
import json
import re
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import war_page as picture  # noqa: E402
import war_to_plate as war  # noqa: E402

DOCS = ROOT / "docs"
PLAN = DOCS / "war-to-plate-plan.md"
TEXT = DOCS / "war-to-plate.md"
PAGE = DOCS / "war-to-plate.html"
DATA = DOCS / "war-to-plate.json"
FROZEN = DOCS / "experiments" / "war-to-plate"
RESULT = FROZEN / "dados" / "resultado-guerra.txt"
# Written down when each file was made, before this repository had it.
PLAN_HASH = "4faa1f1704175d05283ec82c370c726fc5948eeb7105862604d2b93ace2a91fd"
RESULT_HASH = "d54bb39ac1b94cd4e1cc9e5a2d0267a900d68cb0d55879aa7af5771db8955a74"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return path.read_text(encoding="utf-8")


def plan():
    """The frozen plan, without the note above it and the quote marks, as the study's `sed` command reads it."""
    return "".join(re.findall(r"^> ?(.*\n)", read(PLAN), re.M))


def section(name):
    """One section of the study, from its heading to the next one of the same level."""
    return re.search(rf"^## {name}\n.*?(?=^## |\Z)", read(TEXT), re.M | re.S)[0]


def words(html):
    """The text a reader sees, without scripts, styles and tags."""
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", html).replace("&#x27;", "'").replace("&quot;", '"').split())


def readme_entry():
    """The lines of the README that lead to this study."""
    return "\n".join(line for line in read(ROOT / "README.md").splitlines() if "war-to-plate" in line)


def official():
    """The ranges in the output of the one official run."""
    text = read(RESULT)
    main = re.search(r"MAIN TEST\n.*\n  range ([-+.\d]+) to ([-+.\d]+) ", text)
    later = re.search(r"later months, IBGE: .* range ([-+.\d]+) to ([-+.\d]+) cents", text)
    return [tuple(float(n) for n in found.groups()) for found in (main, later)]


class FrozenFiles(unittest.TestCase):
    def test_the_plan_is_the_one_frozen_before_the_run(self):
        self.assertEqual(hashlib.sha256(plan().encode()).hexdigest(), PLAN_HASH)
        self.assertEqual(war.plan(), plan())
        self.assertEqual(read(FROZEN / "plano-final.sha256").split(), [PLAN_HASH, "plano-final.md", "frozen", "2026-12-31T15:55:28Z"])

    def test_every_file_named_in_the_plan_is_here_unchanged(self):
        named = dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|$", plan(), re.M))
        self.assertEqual(len(named), 9)
        for name, expected in named.items():
            self.assertEqual(sha(FROZEN / name), expected, name)

    def test_the_official_output_is_unchanged_and_says_we_cannot_tell(self):
        self.assertEqual(sha(RESULT), RESULT_HASH)
        self.assertEqual(re.findall(r"ANSWER: (.*)", read(RESULT)), ["WE CANNOT TELL"])

    def test_no_price_file_came_along(self):
        """Raw files stay out: only the frozen code, the list of hashes and the output are here."""
        kept = {str(path.relative_to(FROZEN)) for path in FROZEN.rglob("*") if path.is_file() and "__pycache__" not in path.parts}
        self.assertEqual(kept, {
            "README.md", "plano-final.sha256", "dados/SHA256SUMS", "dados/resultado-guerra.txt",
            "scripts/teste-final/teste.py", "scripts/teste-final/projeto.json", "scripts/teste-final/requirements.txt",
            "scripts/preparo/00_baixar.sh", "scripts/preparo/01_rotas.py", "scripts/preparo/02_tabelas.py",
            "scripts/preparo/03_desenho.py", "scripts/preparo/05_elos.py",
        })


class Repeat(unittest.TestCase):
    def test_addresses_and_hashes_come_from_the_plan(self):
        inputs = war.inputs(plan())
        listed = {name: digest for digest, name in (line.split(None, 1) for line in read(FROZEN / "dados/SHA256SUMS").splitlines())}
        self.assertEqual(len(inputs), 20)  # The roads are asked for by the frozen 01_rotas.py.
        for name, (digest, address) in inputs.items():
            self.assertEqual(listed[name.removeprefix("dados/")], digest)
            self.assertTrue(address.startswith("https://"), name)
            self.assertNotIn(" ", address)

    def test_a_changed_input_is_named(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            (work / "dados/final-municipios").mkdir(parents=True)
            shutil.copytree(FROZEN / "scripts", work / "scripts")
            (work / "dados/final-municipios/municipios.csv").write_text("not the same file")
            found = war.differences(work)
        self.assertIn("final-municipios/municipios.csv", found["changed"])
        self.assertIn("final-anp-brasil/semanal-brasil-desde-2013.xlsx", found["missing"])
        # Laws, studies and notes that the test never opens do not count as missing inputs.
        self.assertFalse([name for name in found["missing"] if name.startswith(("leis/", "artigos/", "ataque-"))])


class Numbers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(read(DATA))
        cls.lanes = {lane["id"]: lane for lane in cls.data["lanes"]}

    def test_the_boxes_are_the_ranges_of_the_official_run(self):
        self.assertEqual([(box["low"], box["high"]) for box in self.data["food"]["boxes"]], official())
        self.assertEqual([(box["from"], box["to"]) for box in self.data["food"]["boxes"]], [("2026-04", "2026-06"), ("2026-09", "2026-11")])
        self.assertIn("30 t one way 1.9, 14 t one way 2.7, 14 t round trip 5.5", read(RESULT))
        self.assertEqual(self.data["food"]["all_the_fuel"], [1.9, 5.5])

    def test_the_centre_of_a_range_is_not_in_the_data(self):
        self.assertNotIn("centre", read(DATA))
        for box in self.data["food"]["boxes"]:
            self.assertEqual(set(box), {"from", "to", "low", "high", "test"})

    def test_a_lane_wakes_at_the_first_of_three_values_outside_its_range(self):
        for lane in self.data["lanes"]:
            low, high = lane["normal"]["low"], lane["normal"]["high"]
            values = list(lane["series"].items())
            side = [(value > high) - (value < low) for _, value in values]
            first = next(i for i in range(len(side)) if side[i] and side[i] == side[i + 1] == side[i + 2])
            self.assertEqual(values[first][0], lane["woke"], lane["id"])
            self.assertFalse(any(side[:first]), lane["id"])

    def test_the_series_match_the_chain_in_the_frozen_plan(self):
        text = plan()
        value = {name: lane["series"] for name, lane in self.lanes.items()}
        self.assertIn("R$ 6.89 a litre, after 6.02 to 6.43. Peak 7.58 on 29 March and 5 April", text)
        self.assertEqual(value["diesel"]["2026-03-08"], 6.89)
        self.assertEqual([week for week, v in value["diesel"].items() if v == max(value["diesel"].values())], ["2026-03-29", "2026-04-05"])
        self.assertEqual((self.lanes["diesel"]["normal"]["low"], self.lanes["diesel"]["normal"]["high"]), (6.02, 6.43))
        self.assertIn("US$ 104, after a year between 63 and 73", text)
        self.assertEqual([round(self.lanes["oil"][k][m]) for k, m in (("series", "2026-03"), ("normal", "low"), ("normal", "high"))], [104, 63, 73])
        self.assertIn("US$ 492 a tonne, after 369 to 434. Then 575 in April, 586 in June, 418 in July", text)
        self.assertEqual([round(value["fertilizer"][f"2026-0{m}"]) for m in (3, 4, 6, 7)], [492, 575, 586, 418])
        self.assertIn("3.2 a day. The lowest month of the year before was 55.5", text)
        self.assertEqual(self.lanes["ships"]["month_means"], {"2026-02": 78.2, "2026-03": 3.2})

    def test_weeks_start_on_sunday_and_none_is_missing(self):
        for name in ("ships", "diesel"):
            weeks = [date.fromisoformat(week) for week in self.lanes[name]["series"]]
            self.assertEqual((weeks[0], weeks[-1]), (date(2025, 11, 30), date(2026, 12, 20)))
            self.assertEqual({b - a for a, b in zip(weeks, weeks[1:])}, {timedelta(7)})

    def test_every_source_has_a_credit_and_an_address(self):
        for lane in self.data["lanes"]:
            self.assertTrue(lane["source"] and lane["url"].startswith("https://") and lane["terms"], lane["id"])


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(read(DATA))
        cls.html = read(PAGE)
        cls.lanes = {lane["id"]: lane for lane in cls.data["lanes"]}

    def test_the_committed_page_is_the_one_its_numbers_make(self):
        self.assertTrue(self.html == picture.page(picture.load()), "run tools/war_page.py")

    def test_a_line_is_coloured_only_outside_the_normal_range(self):
        # Counted by hand from docs/war-to-plate.json.
        self.assertEqual(picture.awake(self.lanes["fertilizer"]), ["2026-03", "2026-04", "2026-05", "2026-06"])
        self.assertEqual(picture.awake(self.lanes["oil"]), [f"2026-{m:02}" for m in range(3, 12)])
        for name, first, count in (("ships", "2026-03-01", 43), ("diesel", "2026-03-08", 42)):
            self.assertEqual((picture.awake(self.lanes[name])[0], len(picture.awake(self.lanes[name]))), (first, count))

    def test_a_step_fills_its_whole_month_or_week(self):
        # 1 December 2025 is day 0 and 31 December 2026 is day 395.
        self.assertEqual(picture.span("2026-03"), (90, 121))
        self.assertEqual(picture.span("2026-03-01"), (90, 97))
        self.assertEqual(picture.span("2025-11-30"), (0, 6))
        self.assertEqual(picture.span("2026-12"), (365, 396))

    def test_each_week_shows_the_values_of_that_week(self):
        weeks = picture.weeks(self.data)
        self.assertEqual(len(weeks), 56)
        found = {week["start"]: week for week in weeks}
        middle = found["2026-03-15"]
        self.assertEqual(middle["date"], "15 to 21 March 2026")
        self.assertEqual([lane["value"] for lane in middle["lanes"]], ["2.1", "US$ 103.7", "R$ 7.35", "US$ 491.8", "We cannot tell"])
        # The week of 29 March has its middle day in April, so it shows the April averages.
        self.assertEqual([found["2026-03-29"]["lanes"][i]["value"] for i in (1, 3)], ["US$ 120.4", "US$ 574.7"])
        self.assertEqual(found["2026-12-06"]["lanes"][1]["value"], "Not published yet")

    def test_the_food_lane_says_what_was_tested_in_each_week(self):
        food = {week["start"]: (week["lanes"][-1]["value"], week["lanes"][-1]["rest"]) for week in picture.weeks(self.data)}
        self.assertEqual({food[week] for week in food if week < "2026-03-01"}, {("Before the shock", "")})
        self.assertEqual({value for week, (value, _) in food.items() if week >= "2026-03-01"}, {"We cannot tell"})
        for week, rest in (("2026-03-15", "not tested in these weeks"), ("2026-05-10", "-3.1 to +7.9 "), ("2026-07-19", "not tested in these weeks"), ("2026-10-11", "-4.4 to +10.7 ")):
            self.assertTrue(food[week][1].startswith(rest), week)

    def test_each_lane_shows_its_normal_range(self):
        # Lowest and highest of the 52 weeks or 12 months before, from the finished analysis.
        for name, shown in (("ships", "48 to 112"), ("oil", "63 to 73"), ("diesel", "6.02 to 6.43"), ("fertilizer", "369 to 434")):
            lane = re.search(rf'<section class="lane[^"]*" id="{name}">.*?</section>', self.html, re.S)[0]
            self.assertIn(shown, words(lane), name)

    def test_the_food_lane_has_boxes_and_no_line(self):
        lane = re.search(r'<section class="lane[^"]*" id="food">.*?</section>', self.html, re.S)[0]
        self.assertNotRegex(lane, r"<(path|polyline)[^>]*class=\"(asleep|awake)")
        self.assertNotIn('class="wake"', lane)
        self.assertEqual(len(re.findall(r">\?<", lane)), 2)
        text = words(lane)
        for number in ("-3.1", "+7.9", "-4.4", "+10.7", "if nothing arrived", "if all the fuel cost arrived"):
            self.assertIn(number, text)

    def test_the_tables_hold_every_number_in_the_data(self):
        cells = re.findall(r"<t[dh][^>]*>([^<]*)</t[dh]>", self.html)
        for lane in self.data["lanes"]:
            digits = 2 if lane["id"] == "diesel" else 1
            for value in (*lane["series"].values(), lane["normal"]["low"], lane["normal"]["high"]):
                self.assertTrue(any(f"{value:.{digits}f}" in cell for cell in cells), (lane["id"], value))
        rows = dict(re.findall(r'<tr><th scope="row">([^<]*)</th>((?:<td>[^<]*</td>)+)</tr>', self.html))
        self.assertEqual(rows["8 March 2026"], "<td>1.4</td><td>6.89</td>")
        self.assertEqual(rows["July 2026"], "<td>83.4</td><td>418.3</td>")
        self.assertEqual(rows["April to June 2026, main test"], "<td>-3.1 to +7.9</td>")
        self.assertEqual(rows["September to November 2026, second test"], "<td>-4.4 to +10.7</td>")

    def test_the_page_asks_the_network_for_nothing(self):
        outside = re.sub(r"<a [^>]*>", "", self.html)
        self.assertEqual(re.findall(r"https?://[^\s\"'<]+", outside), [])
        self.assertNotRegex(self.html, r"@import|url\((?!#)|\bfetch\(|XMLHttpRequest|sendBeacon|WebSocket|<(iframe|object|embed|link)\b")

    def test_blue_only_marks_a_value_outside_its_normal_range(self):
        for name, tokens in picture.THEMES.items():
            blue = {key for key, colour in tokens.items() if int(colour[5:7], 16) - int(colour[1:3], 16) > 24}
            self.assertEqual(blue, {"awake"}, name)

    def test_lines_and_words_keep_enough_contrast_in_both_themes(self):
        for name, tokens in picture.THEMES.items():
            for mark, behind, least in (
                ("ink", "back", 7), ("soft", "back", 4.5), ("soft", "band", 4.5), ("asleep", "band", 3), ("asleep", "back", 3),
                ("awake", "back", 3), ("awake", "band", 3), ("ink", "fuel", 7),
            ):
                self.assertGreaterEqual(contrast(tokens[mark], tokens[behind]), least, (name, mark, behind))


def contrast(one, other):
    def light(colour):
        parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    high, low = sorted((light(one), light(other)), reverse=True)
    return (high + 0.05) / (low + 0.05)


class Claims(unittest.TestCase):
    """The result is "we cannot tell". Nothing here may turn it into an arrival or a non-arrival."""

    FORBIDDEN = {
        "the war raised food prices": r"\bwar\b[^.|]{0,40}\b(made|raised|pushed|drove|caused)\b[^.|]{0,40}\b(food|groceries|milk|rice)\b",
        "a food rose because of the war": r"\b(food|groceries|milk|rice|prices?)\b[^.|]{0,60}\bbecause of the war\b",
        "the war did not reach the plate": r"\bwar\b[^.|]{0,30}\b(never|did not|didn't|has not)\b[^.|]{0,20}\breach",
        "it did not arrive": r"\b(nothing|none of it|it did not) (has )?(reached|arrived?|arrive at) (the|your) (plate|shop)",
        "food got cheaper, so nothing arrived": r"\bcheaper, so\b",
        "a centre alone": r"(?<!-)\b(3\.1|3|9\.0|2\.9) (cents|centavos)\b|\bcentre (is|of the main test is|was)\b",
        "a limit without its unit": r"\bat most (8|7\.9) cents\b|\b8 cents reached\b",
        "fertilizer will not matter": r"\bfertilizer will not\b",
        "deaths beside prices": r"\b(deaths?|dead|killed|casualt\w+|fatalit\w+)\b",
    }

    def texts(self):
        return {"page": words(read(PAGE)), "study": read(TEXT), "readme": readme_entry(), "data": read(DATA), "folder": read(FROZEN / "README.md")}

    def test_the_forbidden_sentences_do_not_appear(self):
        for where, text in self.texts().items():
            for name, pattern in self.FORBIDDEN.items():
                self.assertNotRegex(" ".join(text.split()), re.compile(pattern, re.I), f"{where}: {name}")

    def test_the_patterns_do_catch_those_sentences(self):
        said = {
            "the war raised food prices": "The war made food dearer in Brazil.",
            "a food rose because of the war": "Milk rose 17% because of the war.",
            "the war did not reach the plate": "The war never reached the plate.",
            "it did not arrive": "Nothing reached the plate.",
            "food got cheaper, so nothing arrived": "Food got cheaper, so nothing arrived.",
            "a centre alone": "Food rose 3 cents per 1,000 km.",
            "a limit without its unit": "At most 8 cents reached your plate.",
            "fertilizer will not matter": "Fertilizer will not matter.",
            "deaths beside prices": "Diesel rose while 100 people were killed.",
        }
        self.assertEqual(set(said), set(self.FORBIDDEN))
        for name, sentence in said.items():
            self.assertRegex(sentence, re.compile(self.FORBIDDEN[name], re.I))

    def test_the_limit_always_comes_with_its_unit_and_the_warning(self):
        for where in ("page", "study", "readme"):
            text = self.texts()[where]
            self.assertIn("7.9 cents", text, where)
            self.assertIn("A slow arrival would look like no arrival", text, where)
            for paragraph in ([text] if where != "study" else text.split("\n\n")):
                if "7.9 cents" in paragraph:
                    self.assertIn("1,000 km", paragraph, where)

    def test_the_study_says_what_the_test_could_not_see(self):
        text = " ".join(read(TEXT).split())
        for needed in (
            PLAN_HASH, RESULT_HASH, "15:55:28 UTC", "29 times in 100", "-3.1 to +7.9", "salt", "national price moves",
            "not a blind test", "No person has checked these results yet", "one-sided 95% limit",
            "already on disk 20 minutes before the freeze", "had opened files with 2026 food prices",
        ):
            self.assertIn(needed, text)

    def test_the_page_says_how_to_read_a_box(self):
        text = words(read(PAGE))
        for needed in (
            "Strait of Hormuz", "Iran war", "A taller box means we know less, not that prices rose more", "Each lane has its own scale",
            "one-sided 95% limit", "September to November is a second test and cannot change the answer", "29 times in 100", "own account",
        ):
            self.assertIn(needed, text)

    def test_the_second_tests_use_the_words_of_the_plan(self):
        shown, output = read(TEXT), read(RESULT)
        limits = re.findall(r"\| X ([+.\d]+) \| fuel", output) + re.findall(r"^all diesel moves, .* range \S+ to ([+.\d]+) \|", output, re.M)
        for name, letter, limit in zip(("Later months", "Second survey", "All diesel moves, 2013 to November 2026"), "XXU", limits, strict=True):
            row = re.search(rf"^\| \*\*{name}\*\* \|.*\| \"([^\"]+)\" \|$", plan(), re.M)
            self.assertIn(row[1].replace(f"less than {letter} ", f"less than {limit.strip('+')} "), shown, name)

    def test_the_odds_are_the_two_columns_of_the_plan(self):
        shown = section("What the test could and could not see")
        odds = re.findall(r"^\| ([\d.]+)(?:, [^|]+)? \| (\d+%) \((\d+%)\) \|", plan(), re.M)
        self.assertEqual(len(odds), 5)
        for size, every, quiet in odds:
            self.assertRegex(shown, rf"(?m)^\| {re.escape(size)}[^|]*\| {every} \| {quiet} \|$")

    def test_what_was_seen_after_the_result_stays_in_its_section(self):
        after = section("Exploration, after seeing the result")
        rest = read(TEXT).replace(after, "")
        for found in ("0.21", "mid-2025", "4.8%", "+0.6 to +12.4", "7.0 to 8.4"):
            self.assertIn(found, after)
            self.assertNotIn(found, rest)
        self.assertIn("you cannot repeat it from here", after)

    def test_source_notes_distinguish_portal_terms_from_trade_data(self):
        for text in (section("Sources"), read(DATA)):
            self.assertIn("CC BY-ND 3.0", text)  # ANP portal footer.
            self.assertIn("MDIC FAQ", text)
            self.assertIn("perguntas-frequentes-faq/", text)
            self.assertIn("CC BY 4.0 by default", text)
            self.assertIn("Decree 8,777", text)

    def test_no_local_path_or_mail_address_is_published(self):
        kept = [PLAN, TEXT, PAGE, DATA, *(p for p in FROZEN.rglob("*") if p.is_file() and p.suffix != ".pyc"), ROOT / "tools/war_page.py", ROOT / "tools/war_to_plate.py", ROOT / "tools/war_page_template.html"]
        for path in kept:
            self.assertNotRegex(read(path), r"/Users/|/home/\w|[\w.]+@\w+\.(com|br|org)", path.name)


# Words that touch each other or leave the screen.
COLLISIONS = """() => {
  const found = [], own = e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim());
  const box = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };
  const seen = e => { for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); if (s.visibility === 'hidden' || s.display === 'none' || s.opacity === '0') return false; } return true; };
  const parts = [...document.querySelectorAll('h1, header p, figure *, .notes *')].filter(e => own(e) && !e.closest('details, .sr, script, style') && seen(e))
    .map(e => ({name: e.textContent.trim().slice(0, 30), e, b: box(e)})).filter(p => p.b.width);
  for (const [i, p] of parts.entries()) {
    if (p.b.left < -.5 || p.b.right > innerWidth + .5) found.push('off screen: ' + p.name);
    for (const q of parts.slice(i + 1))
      if (!p.e.contains(q.e) && !q.e.contains(p.e) && Math.min(p.b.right, q.b.right) - Math.max(p.b.left, q.b.left) > 1 && Math.min(p.b.bottom, q.b.bottom) - Math.max(p.b.top, q.b.top) > 2)
        found.push(p.name + ' over ' + q.name);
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

    def open(self, width=1280, height=860, place="", **options):
        context = self.browser.new_context(viewport={"width": width, "height": height}, **{"reduced_motion": "reduce", **options})
        self.addCleanup(context.close)
        page = context.new_page()
        page.set_default_timeout(5000)
        self.errors, self.loaded = [], []
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on("console", lambda message: message.type == "error" and self.errors.append(message.text))
        page.on("request", lambda request: self.loaded.append(request.url))
        page.goto(PAGE.as_uri() + place)
        return page

    def values(self, page):
        """What the reader sees beside the five names."""
        return page.locator(".lane .live b").all_inner_texts()

    def slider(self, page):
        return page.get_by_role("slider", name="Week")

    def test_it_opens_on_the_whole_year_and_loads_nothing_else(self):
        page = self.open()
        self.assertEqual(self.errors, [])
        self.assertEqual([url for url in self.loaded if not url.startswith(("file:", "data:"))], [])
        self.assertTrue(page.get_by_text("December 2025 to December 2026", exact=True).is_visible())
        self.assertEqual(self.slider(page).get_attribute("aria-valuetext"), "December 2025 to December 2026")
        self.assertEqual(page.locator(".wake").count(), 4)

    def test_the_whole_picture_fits_the_first_screen(self):
        page = self.open(1280, 860)
        box = page.locator("figure .axis").bounding_box()
        self.assertLessEqual(box["y"] + box["height"], 860)

    def test_the_keyboard_walks_the_shock_from_lane_to_lane(self):
        page = self.open(place="#2026-02-22")
        self.assertEqual(self.values(page), ["92.7", "US$ 71.1", "R$ 6.09", "US$ 406.9", "Before the shock"])
        self.assertEqual(page.locator(".lane.up").count(), 0)
        slider = self.slider(page)
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate("document.activeElement.getAttribute('aria-label')"), "Play the year")
        page.keyboard.press("Tab")
        self.assertTrue(slider.evaluate("e => e === document.activeElement"))
        page.keyboard.press("ArrowRight")
        self.assertEqual(self.values(page), ["5.1", "US$ 103.7", "R$ 6.15", "US$ 491.8", "We cannot tell"])
        self.assertEqual(page.locator(".lane.up").evaluate_all("all => all.map(e => e.id)"), ["ships", "oil", "fertilizer"])
        page.keyboard.press("ArrowRight")
        self.assertEqual(page.locator(".lane.up").count(), 4)
        spoken = slider.get_attribute("aria-valuetext")
        for part in ("8 to 14 March 2026", "Ships through Hormuz: 1.4 a day", "Diesel at the pump in Brazil: R$ 6.89 a litre", "Food in the shop: We cannot tell, not tested in these weeks"):
            self.assertIn(part, spoken)
        page.keyboard.press("End")
        self.assertTrue(page.get_by_text("December 2025 to December 2026", exact=True).is_visible())
        page.keyboard.press("Home")
        self.assertTrue(page.get_by_text("30 November to 6 December 2025", exact=True).is_visible())
        self.assertTrue(slider.get_attribute("aria-valuetext").endswith("Food in the shop: Before the shock"))

    def test_dragging_across_the_lanes_scrubs(self):
        page = self.open()
        plot = page.locator("#diesel .plot").bounding_box()
        at = lambda day: plot["x"] + plot["width"] * day / 396
        page.mouse.move(at(200), plot["y"] + 20)
        page.mouse.down()
        page.mouse.move(at(108.5), plot["y"] + 20, steps=4)  # 19 March 2026
        page.mouse.up()
        page.mouse.move(5, 5)
        self.assertEqual(self.values(page)[2], "R$ 7.35")
        self.assertEqual(page.evaluate("location.hash"), "#2026-03-15")

    def test_touch_scrubs_sideways_and_still_scrolls_the_page(self):
        page = self.open(390, 700, has_touch=True, is_mobile=True)
        plot = page.locator("#oil .plot").bounding_box()
        touch = page.context.new_cdp_session(page)
        touch.send("Input.synthesizeScrollGesture", {"x": plot["x"] + 100, "y": plot["y"] + 20, "yDistance": -200, "gestureSourceType": "touch"})
        self.assertGreater(page.evaluate("scrollY"), 100)
        self.assertTrue(page.get_by_text("December 2025 to December 2026", exact=True).is_visible())
        page.evaluate("scrollTo(0, 0)")
        x, y = plot["x"] + plot["width"] * 0.6, plot["y"] + 20
        touch.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        for step in range(1, 6):
            touch.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x - step * plot["width"] * 0.06, "y": y}]})
        touch.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        self.assertEqual(self.values(page)[1], "US$ 120.4")  # 30% of the axis is 29 March to 4 April.

    def test_play_runs_through_the_year_and_can_be_paused(self):
        page = self.open()
        page.clock.install()
        page.get_by_role("button", name="Play the year").click()
        page.clock.run_for(1500)
        pause = page.get_by_role("button", name="Pause")
        self.assertTrue(pause.is_visible())
        pause.click()
        held = page.evaluate("location.hash")
        page.clock.run_for(3000)
        self.assertEqual(page.evaluate("location.hash"), held)
        page.get_by_role("button", name="Play the year").click()
        page.clock.run_for(40000)
        self.assertTrue(page.get_by_text("December 2025 to December 2026", exact=True).is_visible())
        self.assertTrue(page.get_by_role("button", name="Play the year").is_visible())
        self.assertEqual(self.errors, [])

    def test_reduced_motion_moves_nothing_by_itself(self):
        page = self.open()
        moving = "() => [...document.querySelectorAll('body *')].filter(e => ['', '::before', '::after'].some(p => { const s = getComputedStyle(e, p || null); return s.transitionDuration.split(', ').some(d => d !== '0s') || s.animationName !== 'none'; })).length"
        self.assertEqual(page.evaluate(moving), 0)
        self.assertGreater(self.open(reduced_motion="no-preference").evaluate(moving), 0)

    def test_the_needle_stands_on_the_week_it_shows(self):
        for width in (390, 1280):
            page = self.open(width, place="#2026-03-15")
            plot, needle = (page.locator(f"#ships .{name}").bounding_box() for name in ("plot", "needle"))
            day = 396 * (needle["x"] + needle["width"] / 2 - plot["x"]) / plot["width"]
            self.assertAlmostEqual(day, 107.5, delta=1)  # The middle of 15 to 21 March.
            thumb = self.slider(page).evaluate("e => { const b = e.getBoundingClientRect(), t = parseFloat(getComputedStyle(e).getPropertyValue('--thumb')); return b.left + t / 2 + (b.width - t) * e.value / e.max; }")
            self.assertAlmostEqual(thumb, needle["x"] + needle["width"] / 2, delta=1.5)

    def test_a_phone_keeps_the_date_on_screen_while_the_slider_moves(self):
        for width, height in ((390, 664), (320, 568)):
            page = self.open(width, height)
            slider = self.slider(page)
            slider.evaluate("e => e.scrollIntoView({block: 'end'})")
            slider.press("Home")
            date, track = page.locator("#date").bounding_box(), slider.bounding_box()
            self.assertGreaterEqual(date["y"], 0, width)
            self.assertLess(date["y"] + date["height"], track["y"], width)
            self.assertGreaterEqual(width - track["x"] - track["width"], 8, width)  # Some phones use the edge to go back.
            on_top = page.evaluate("([x, y]) => document.elementFromPoint(x, y).id", [date["x"] + 20, date["y"] + date["height"] / 2])
            self.assertEqual(on_top, "date", width)

    def test_every_width_shows_the_scale_of_each_lane(self):
        for width in (320, 390, 768, 1280):
            page = self.open(width)
            for name, shown in (("ships", "48 to 112"), ("oil", "63 to 73"), ("diesel", "6.02 to 6.43"), ("fertilizer", "369 to 434")):
                self.assertEqual([shown in text for text in page.locator(f"#{name} .note:visible").all_inner_texts()].count(True), 1, (width, name))

    def test_nothing_collides_at_any_width(self):
        for width in (320, 360, 390, 768, 1000, 1280, 1920):
            for place in ("", "#2026-03-15", "#2026-05-10", "#2026-10-11", "#2026-12-13"):
                page = self.open(width, place=place)
                with self.subTest(width=width, place=place):
                    self.assertEqual(page.evaluate(COLLISIONS), [])
                page.context.close()

    def test_it_is_a_still_picture_with_all_the_numbers_without_scripts(self):
        for width in (390, 1280):
            page = self.open(width, java_script_enabled=False)
            self.assertEqual(page.get_by_role("button").count() + page.get_by_role("slider").count(), 0)
            self.assertTrue(page.get_by_text("R$ 6.15 a litre, a week later 6.89").is_visible())
            self.assertTrue(page.get_by_text("December 2025 to December 2026", exact=True).is_visible())
            self.assertEqual(page.locator(".wake").count(), 4)
            page.get_by_text("All the numbers").click()
            self.assertEqual([page.locator("table").nth(i).locator("tbody tr").count() for i in range(3)], [56, 12, 2])

    def test_a_screen_reader_gets_the_story_and_the_tables(self):
        page = self.open()
        figure = page.get_by_role("figure")
        label = figure.get_attribute("aria-label") or page.locator("#" + figure.get_attribute("aria-describedby")).inner_text()
        for part in ("1 March 2026", "8 March 2026", "cannot tell"):
            self.assertIn(part, label)
        self.assertEqual(page.locator("svg:not([aria-hidden=true], [aria-hidden=true] svg)").count(), 0)
        self.assertEqual(page.locator("table caption").count(), 3)
        self.assertEqual(page.get_by_role("heading", level=2).count(), 8)  # Five lanes and three notes, all under the title.


if __name__ == "__main__":
    unittest.main()

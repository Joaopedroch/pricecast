"""Write docs/war-to-plate.html, one time line from the ships at Hormuz to the food in Brazilian shops.

    python tools/war_page.py
    python tools/war_page.py --images    also takes the README images

Reads only docs/war-to-plate.json. Standard library only. See docs/war-to-plate.md.
"""

import argparse
import json
import re
from calendar import month_name
from datetime import date, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "war-to-plate.json"
TEMPLATE = Path(__file__).with_name("war_page_template.html")
OUT = ROOT / "docs" / "war-to-plate.html"
REPO = "https://github.com/Tokens4Humanity/pricecast/blob/main/"  # The page also works as a lone file.
IMAGES = {"war-to-plate.png": 1000, "war-to-plate-phone.png": 390}  # GitHub shows them about 830 and 390 wide.
START, END = date(2025, 12, 1), date(2027, 1, 1)
DAYS = (END - START).days
YEAR = "December 2025 to December 2026"
CENTS = "cents a kilo for each 1,000 km"
NOTHING, ALL = "if nothing arrived", "if all the fuel cost arrived"  # Never without the "if": nobody knows which.
SHOCK = date(2026, 3, 1)  # The first day outside the normal range in the first lane.
THEMES = {
    "light": {
        "back": "#ffffff", "ink": "#14181d", "soft": "#5a626b", "hair": "#e6e9ec", "band": "#e8ebee",
        "asleep": "#767e87", "awake": "#1a66d0", "fuel": "#f4e9d3",
    },
    "dark": {
        "back": "#14171b", "ink": "#eef0f2", "soft": "#a5adb6", "hair": "#262b31", "band": "#2a2f36",
        "asleep": "#939ba5", "awake": "#62a4ff", "fuel": "#40361f",
    },
}


def load(path=DATA):
    return json.loads(path.read_text(encoding="utf-8"))


# --- Time -------------------------------------------------------------------


def span(key):
    """First day and the day after the last one of a month (2026-03) or a week (2026-03-01), from 1 December 2025."""
    if len(key) == 7:
        first = date.fromisoformat(key + "-01")
        last = (first + timedelta(31)).replace(day=1)
    else:
        first = date.fromisoformat(key)
        last = first + timedelta(7)
    return max(0, (first - START).days), min(DAYS, (last - START).days)


def month(key):
    return f"{month_name[int(key[5:7])]} {key[:4]}"


def months(first, last):
    return f"{month_name[int(first[5:7])]} to {month(last)}"


def day(key):
    when = date.fromisoformat(key)
    return f"{when.day} {when:%B %Y}"


def week(key):
    first = date.fromisoformat(key)
    last = first + timedelta(6)
    start = f"{first.day}" if first.month == last.month else f"{first.day} {first:%B}"
    return f"{start} to {last.day} {last:%B %Y}"


# --- Lanes ------------------------------------------------------------------


def outside(lane, value):
    return value > lane["normal"]["high"] or value < lane["normal"]["low"]


def awake(lane):
    """The weeks or months outside the normal range."""
    return [key for key, value in lane["series"].items() if outside(lane, value)]


def height(lane):
    """Return the function that turns a value into % from the top of the lane."""
    if "boxes" in lane:
        values, room = [box[end] for box in lane["boxes"] for end in ("low", "high")], 13
    else:
        values, room = [*lane["series"].values(), *(lane["normal"][end] for end in ("low", "high"))], 13
        if lane["id"] == "ships":
            values.append(0)
    low, high = min(values), max(values)
    return lambda value: round(room + (100 - 2 * room) * (high - value) / (high - low), 2)


def steps(lane):
    """The line as steps, in two paths: inside the normal range and outside it."""
    y, paths, before = height(lane), {False: [], True: []}, None
    for key, value in lane["series"].items():
        first, last = span(key)
        up = outside(lane, value)
        if before and before[0] == up:
            paths[up].append(f"V{y(value)}H{last}")
        else:  # The jump takes the colour of the side where it lands.
            paths[up].append(f"M{first} {y(before[1]) if before else y(value)}V{y(value)}H{last}")
        before = up, value
    return "".join(
        f'<path class="{name}" d="{"".join(paths[up])}"/>' for up, name in ((False, "asleep"), (True, "awake")) if paths[up]
    )


def percent(days):
    return round(100 * days / DAYS, 3)


def grid():
    lines = "".join(f"M{span(f'{year}-{number:02}')[0]} 0V100" for year, number in [(2026, m) for m in range(1, 13)])
    return f'<path class="month" d="{lines}"/><path class="start" d="M{span("2026-03-01")[0]} 0V100"/>'


def stretched(inside):
    """Time runs along x in days and stretches with the page. Lines keep their thickness."""
    return f'<svg viewBox="0 0 {DAYS} 100" preserveAspectRatio="none" width="100%" height="100%">{inside}</svg>'


def drawing(lane):
    y = height(lane)
    top, bottom = y(lane["normal"]["high"]), y(lane["normal"]["low"])
    band = f'<rect class="band" width="100%" y="{top}%" height="{bottom - top:.2f}%"/>'
    x, dot = percent(span(lane["woke"])[0]), y(lane["series"][lane["woke"]])
    gap = f'<path class="gap" d="M{span("2026-03-01")[0]} {dot}H{span(lane["woke"])[0]}"/>' if lane["id"] == "diesel" else ""
    circles = "".join(f'<circle class="{name}" cx="{x}%" cy="{dot}%" r="5.5"/>' for name in ("ring", "wake"))
    notes = {
        "ships": f'<span class="note before" style="right:{100 - x}%;top:{dot}%">1 March</span><span class="note right" style="top:{(top + bottom) / 2:.1f}%">normal, the year before<span class="narrow">: {lane["normal"]["low"]:.0f} to {lane["normal"]["high"]:.0f}</span></span>',
        "diesel": f'<span class="note before" style="right:{100 - percent(span("2026-03-01")[0])}%;top:{dot}%">1 week</span>',
    }
    return f'<svg aria-hidden="true">{band}{stretched(grid() + steps(lane) + gap)}{circles}</svg>{notes.get(lane["id"], "")}'


def signed(value):
    return f"{value:+.1f}"


def boxes(food):
    """No line, no dot and no centre: only what each range leaves open."""
    y = height(food)
    low, high = food["all_the_fuel"]
    parts = [
        '<defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        '<path class="hatch" d="M0 0V7"/></pattern></defs>'
        f'<rect class="fuel" width="100%" y="{y(high)}%" height="{y(low) - y(high):.2f}%"/>{stretched(grid())}'
        f'<line class="zero" x2="100%" y1="{y(0)}%" y2="{y(0)}%"/>'
    ]
    notes = [
        f'<span class="note left" style="top:{(y(low) + y(high)) / 2:.1f}%">{ALL}</span>',
        f'<span class="note left under" style="top:{y(0)}%">{NOTHING}</span>',
    ]
    for box in food["boxes"]:
        first, last = percent(span(box["from"])[0]), percent(span(box["to"])[1])
        top, bottom = y(box["high"]), y(box["low"])
        parts.append(
            f'<rect class="box" x="{first}%" y="{top}%" width="{last - first:.3f}%" height="{bottom - top:.2f}%"/>'
            f'<text class="unknown" x="{(first + last) / 2:.3f}%" y="{(top + bottom) / 2:.2f}%">?</text>'
        )
        notes += [
            f'<span class="note end over" style="left:{first}%;top:{top}%">{signed(box["high"])}</span>',
            f'<span class="note end under" style="left:{first}%;top:{bottom}%">{signed(box["low"])}</span>',
        ]
    return f'<svg aria-hidden="true">{"".join(parts)}</svg>{"".join(notes)}'


# --- Words ------------------------------------------------------------------


MONEY = {"ships": ("", 1, ""), "oil": ("US$ ", 1, " a barrel"), "diesel": ("R$ ", 2, " a litre"), "fertilizer": ("US$ ", 1, " a tonne of urea")}


def still(lane):
    """The move in one line, for the whole year."""
    if lane["id"] == "ships":
        before, after = (lane["month_means"][key] for key in ("2026-02", "2026-03"))
        return f"{before:.0f} a day in February, {after:.0f} in March"
    if lane["id"] == "diesel":
        return f"R$ {lane['series']['2026-03-01']:.2f} a litre, a week later {lane['series']['2026-03-08']:.2f}"
    sign, _, unit = MONEY[lane["id"]]
    return f"{sign}{lane['series']['2026-02']:.0f}{unit} in February, {lane['series']['2026-03']:.0f} in March"


def moment(lane, start):
    """What one lane shows in one week. A month's average belongs to the week whose middle day falls in it."""
    middle = date.fromisoformat(start) + timedelta(3)
    if "boxes" in lane:
        if middle < SHOCK:
            return {"value": "Before the shock", "rest": "", "up": False}
        now = next((box for box in lane["boxes"] if box["from"] <= f"{middle:%Y-%m}" <= box["to"]), None)
        rest = f"{signed(now['low'])} to {signed(now['high'])} {CENTS}" if now else "not tested in these weeks"
        return {"value": "We cannot tell", "rest": rest, "up": False}
    key = start if lane["every"] == "week" else f"{middle:%Y-%m}"
    if key not in lane["series"]:
        return {"value": "Not published yet", "rest": "", "up": False}
    value, (sign, digits, unit) = lane["series"][key], MONEY[lane["id"]]
    rest = " a day" if lane["id"] == "ships" else unit + (f", {middle:%B} average" if lane["every"] == "month" else "")
    return {"value": f"{sign}{value:.{digits}f}", "rest": rest.strip(), "up": outside(lane, value), "y": height(lane)(value)}


def weeks(data):
    lanes = [*data["lanes"], data["food"]]
    return [
        {"start": start, "date": week(start), "lanes": [moment(lane, start) for lane in lanes]}
        for start in data["lanes"][0]["series"]
    ]


def head(lane, value, line):
    value = f"<b>{value}</b> " if value else ""
    line = escape(line).replace(", ", ",</i> <i>")  # Breaks after the comma.
    return (
        f'<div class="head"><h2>{escape(lane["name"])}</h2><div class="says"><p class="still">{value}<span><i>{line}</i></span></p>'
        '<p class="live"><b></b> <span></span></p></div></div>'
    )


def rows(data):
    marks = '<i class="veil"></i><i class="needle"></i><i class="now"></i>'
    lanes = []
    for lane in data["lanes"]:
        low, high = (f"{lane['normal'][end]:.{2 if lane['id'] == 'diesel' else 0}f}" for end in ("low", "high"))
        y = height(lane)
        top, bottom = y(lane["normal"]["high"]), y(lane["normal"]["low"])
        lanes.append(
            f'<section class="lane" id="{lane["id"]}">{head(lane, "", still(lane))}\n<div class="plot">{drawing(lane)}{marks}'
            f'<span class="note scale" style="--middle:{(top + bottom) / 2:.1f}%;--below:{bottom}%">{low} to {high}</span></div></section>'
        )
    food = data["food"]
    lanes.append(f'<section class="lane" id="food">{head(food, "We cannot tell", CENTS + " of road")}\n<div class="plot">{boxes(food)}{marks}</div></section>')
    return "\n".join(lanes)


def ticks():
    names = []
    for i in range(13):
        key = f"{2025 + (i + 11) // 12}-{(i + 11) % 12 + 1:02}"
        first, last = span(key)
        year = f'<small class="y{key[:4]}">{key[:4]}</small>' if i < 2 else ""
        names.append(f'<span style="left:{percent((first + last) / 2)}%"><b>{month(key)[0]}</b><b>{month(key)[:3]}</b>{year}</span>')
    return "".join(names)


def table(caption, head, normal, body):
    row = lambda name, cells: f'<tr><th scope="row">{escape(name)}</th>' + "".join(f"<td>{escape(cell)}</td>" for cell in cells) + "</tr>"
    columns = "".join(f'<th scope="col">{escape(name)}</th>' for name in head)
    lines = [f"<table><caption>{escape(caption)}</caption>", f"<thead><tr>{columns}</tr>{row(*normal)}</thead>", "<tbody>"]
    return "\n".join([*lines, *(row(name, cells) for name, cells in body), "</tbody>", "</table>"])


def tables(data):
    """Every number of the picture as text."""
    lane = {one["id"]: one for one in data["lanes"]}

    def pair(caption, first, one, other, name, digits):
        ends = [f"{lane[k]['normal']['low']:.{n}f} to {lane[k]['normal']['high']:.{n}f}" for k, n in zip((one, other), digits)]
        shown = lambda k, key, n: f"{lane[k]['series'][key]:.{n}f}"
        body = [(name(key), [shown(k, key, n) for k, n in zip((one, other), digits)]) for key in lane[one]["series"]]
        return table(caption, first, ("Normal, the year before", ends), body)

    food = data["food"]
    nothing, (low, high) = food["nothing"], food["all_the_fuel"]
    return "\n".join([
        pair("By week", ["Week from", "Ships through Hormuz a day", "Diesel, R$ a litre"], "ships", "diesel", day, (1, 2)),
        pair("By month", ["Month", "Brent oil, US$ a barrel", "Urea bought by Brazil, US$ a tonne"], "oil", "fertilizer", month, (1, 1)),
        table(
            "Food in the shop", ["Months", "Range, " + CENTS + " of road"],
            (f"{NOTHING}, and {ALL}".capitalize(), [f"{nothing}, and {low} to {high}"]),
            [(f"{months(box['from'], box['to'])}, {box['test'].split(',')[0]}", [f"{signed(box['low'])} to {signed(box['high'])}"]) for box in food["boxes"]],
        ),
    ])


def story(data):
    """The picture in words, for a reader who cannot see it."""
    lane = {one["id"]: one for one in data["lanes"]}
    ranges = " and ".join(f"{signed(box['low'])} to {signed(box['high'])} for {months(box['from'], box['to'])}" for box in data["food"]["boxes"])
    low, high = data["food"]["all_the_fuel"]
    return (
        f"Five lanes share one time line, {YEAR}. Ships through Hormuz leave their normal range in the week of "
        f"{day(lane['ships']['woke'])}. Oil and fertilizer leave theirs in {month(lane['oil']['woke'])}, and fertilizer is back "
        f"inside from July. Diesel at the pump in Brazil leaves its range in the week of {day(lane['diesel']['woke'])}. "
        f"Food in the shop has no line, only two ranges: {ranges}, in {CENTS} of road. The second is a "
        f"second test and cannot change the answer. Zero, {NOTHING}, and {low} to {high}, {ALL}, are inside both. So we cannot tell."
    )


def sources(data):
    def link(one):
        name, rest = one["source"].split(",", 1)
        return f'<a href="{escape(one["url"])}">{escape(name)}</a>,{escape(rest)}'

    names = {"ships": "Ships", "oil": "Oil", "diesel": "Diesel", "fertilizer": "Fertilizer"}
    return " ".join([*(f"{names[lane['id']]}: {link(lane)}." for lane in data["lanes"]), f"Food: {link(data['food'])}."])


def page(data):
    food = data["food"]
    fits = all(box["low"] <= food["nothing"] and food["all_the_fuel"][1] <= box["high"] for box in food["boxes"])
    if not fits:
        raise ValueError("The page says that both answers fit inside the boxes, and they do not.")
    tokens = {name: "".join(f"--{key}:{value};" for key, value in theme.items()) for name, theme in THEMES.items()}
    slim = [[one["start"], one["date"], [[x["value"], x["rest"], x["up"], x.get("y")] for x in one["lanes"]]] for one in weeks(data)]
    parts = {
        "LIGHT": tokens["light"], "DARK": tokens["dark"], "YEAR": YEAR, "LIMIT": f"{food['boxes'][0]['high']} {CENTS.replace('cents', 'cents (centavos of a real)')}",
        "STORY": escape(story(data)), "LANES": rows(data), "TICKS": ticks(), "TABLES": tables(data), "SOURCES": sources(data),
        "LOW": str(food["all_the_fuel"][0]), "HIGH": str(food["all_the_fuel"][1]), "REPO": REPO, "DAYS": str(DAYS),
        "WEEKS": json.dumps(slim, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda match: parts[match[1]], TEMPLATE.read_text(encoding="utf-8"))


def take_images():
    """Photograph the still picture for the README. Needs `pip install playwright`."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for name, width in IMAGES.items():
            shot = browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=2, java_script_enabled=False)
            shot.goto(OUT.as_uri())
            shot.locator("header p").evaluate("words => words.remove()")  # The README says it in its own text.
            box = shot.locator("figure").bounding_box()
            clip = {"x": 0, "y": 0, "width": width, "height": round(box["y"] + box["height"]) + 16}
            shot.screenshot(path=ROOT / "assets" / name, full_page=True, clip=clip)
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--images", action="store_true", help="also take the two README images, with Playwright")
    args = parser.parse_args()
    data = load()
    OUT.write_text(page(data), encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(weeks(data))} weeks, {OUT.stat().st_size:,} bytes")
    if args.images:
        take_images()


if __name__ == "__main__":
    main()

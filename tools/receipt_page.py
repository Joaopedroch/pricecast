"""Write docs/february-receipt.html, the February 2027 forecasts as one receipt per capital.

    python tools/receipt_page.py
    python tools/receipt_page.py --images    also takes the README images

Reads only files committed here: the frozen forecasts, the tables in docs/ and the prices in
docs/february-receipt-prices.csv, which is empty until DIEESE publishes February.
Standard library only. See docs/whole-basket.md.
"""

import argparse
import json
import math
import re
import sys
from base64 import b64encode
from datetime import date
from decimal import Decimal
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import basket_forecast as basket  # noqa: E402
import dieese_forecast as v2  # noqa: E402
import score_forecasts as score  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(__file__).with_name("receipt_page_template.html")
LOGO = ROOT / "assets" / "pricecast-small.png"
OUT = ROOT / "docs" / "february-receipt.html"
MONTH = "2027-02"
LOW, MIDDLE, HIGH = 0.1, 0.5, 0.9  # Chance that the price is below q10, the forecast and q90.
FOODS = ["Carne", "Café", "Arroz", "Açúcar", "Óleo"]  # The order on the receipt.
REPO = "https://github.com/Tokens4Humanity/pricecast/blob/main/"  # The page also works as a lone file.
IMAGES = {"february-receipt.png": (1000, 866, "#past"), "february-receipt-phone.png": (390, 800, "#past")}


# --- Chances ----------------------------------------------------------------


def digit_chances(points, shown):
    """Chance that each digit of `shown` is right, from the first digit to the last cent.

    `points` are (price, chance that the real price is below it). Between two points the
    chance is spread evenly. What lies outside them is not counted.
    """
    text = f"{shown:.2f}".replace(".", "")
    chances = []
    for place, digit in enumerate(text):
        unit = 10 ** (len(text) - place - 3)
        total = 0
        for (start, before), (end, after) in zip(points, points[1:]):
            covered = 0
            for turn in range(math.floor(start / unit / 10), math.floor(end / unit / 10) + 1):
                low = (10 * turn + int(digit)) * unit
                covered += max(0, min(end, low + unit) - max(start, low))
            total += (after - before) * covered / (end - start)
        chances.append(total)
    return chances


def basket_points(low, price, high, november, rise):
    """The published points of a basket's range, with the forecast in the middle.

    `rise` is the chance of a 5% rise. It adds a point when it falls between the forecast and q90.
    """
    points = [(low, LOW), (price, MIDDLE), (high, HIGH)]
    limit = round(1.05 * november, 4)
    if price < limit < high and MIDDLE < 1 - rise < HIGH:
        points.insert(2, (limit, 1 - rise))
    return points


# --- Files ------------------------------------------------------------------


def table(path, header):
    """Return the cells of the Markdown table whose first line starts with `header`."""
    lines = iter(path.read_text(encoding="utf-8").splitlines())
    if not any(line.startswith(header) for line in lines):
        raise ValueError(f"{path}: no table that starts with {header!r}")
    next(lines)
    rows = []
    for line in lines:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


def found(pattern, path):
    match = re.search(pattern, path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path}: cannot find {pattern!r}")
    return match


def forecasts(path, columns):
    """Return {product: row} for the target month."""
    rows = {}
    for where, row in score.read(path, ["made", "month", "product", "price", *columns]):
        if row["month"] != MONTH:
            raise ValueError(f"{where}: not a forecast for {MONTH}")
        rows[row["product"]] = {**row, **{name: score.number(row[name], where) for name in ("price", *columns)}}
    return rows


def first_published(path, products, made):
    """Return {product: first published price for the target month}. A revision never replaces it."""
    first = {}
    for product, months in score.read_prices(path).items():
        if MONTH not in months:
            continue
        if product not in products:
            raise ValueError(f"{path}: no forecast for {product!r}")
        released, first[product] = months[MONTH][0]
        if str(released) <= made:
            raise ValueError(f"{path}: {product} for {MONTH} is dated {released}, not after the forecast of {made}")
    return first


def load(root=ROOT):
    """Collect everything the page shows. Stop if two files disagree."""
    docs, folder = root / "docs", root / "forecasts"
    baskets = forecasts(folder / "brazil-2027-02-basket.csv", ["q10", "q90"])
    made = max(row["made"] for row in baskets.values())
    february = first_published(docs / "february-receipt-prices.csv", baskets, made)
    published = {row[0]: row[1:] for row in table(docs / "whole-basket.md", "| City | Nov 2026")}
    held = {row[0]: row[-1].rstrip("%") for row in table(docs / "brazil-capitals-v2.md", "| Capital | Today (all)")}
    held["São Paulo"] = found(r"80% price range covered ([\d.]+)% of 595 prices", docs / "sao-paulo-v2.md")[1]
    past = found(r"warnings, (\d+ to \d+)\.\*\* The 80% range covered ([\d.]+)% of ([\d,]+) baskets", docs / "whole-basket.md")
    cities = []
    for product, row in baskets.items():
        name = product.removeprefix("Basic basket, ")
        slug = v2.slugify(name)
        november, *numbers = published[name]
        if numbers[:2] != [f"{row['price']}", f"{row['q10']} to {row['q90']}"]:
            raise ValueError(f"{name}: docs/whole-basket.md and the forecast file disagree")
        file = "sao-paulo-2027-02-v2.csv" if slug == "sao-paulo" else f"brazil-2027-02/{slug}.csv"
        prices = forecasts(folder / file, ["q10", "q50", "q90"])
        quantity = basket.quantities(slug)
        nov, price, low, high = (float(n) for n in (november, row["price"], row["q10"], row["q90"]))
        points = basket_points(low, price, high, nov, float(row["prob_rise_5pct"]))
        cities.append({
            "id": slug, "name": name, "held": held[name],
            "north": basket.CITIES[slug][1] == "northeast",  # Has the basket of the North and Northeast.
            "november": nov, "february": float(february[product]) if product in february else None,
            "price": price, "low": low, "high": high, "rise": float(row["prob_rise_5pct"]),
            "points": points, "chances": digit_chances(points, price),
            "foods": [food(prices[v2.ENGLISH[f]], quantity[f]) for f in FOODS],
            "others": len(quantity) - len(FOODS),
        })
    cities.sort(key=lambda city: -city["price"])
    return {"made": made, "years": past[1], "held": past[2], "tests": past[3], "cities": cities}


def food(row, quantity):
    """One line of the receipt: a monthly quantity times the forecast price of one unit."""
    low, middle, high = (round(quantity * float(row[name]), 4) for name in ("q10", "q50", "q90"))
    price = float(round(Decimal(str(quantity)) * row["price"], 2))
    points = [(low, LOW), (middle, MIDDLE), (high, HIGH)]
    unit = ("bottle" if quantity == 1 else "bottles") if row["product"] == "Soybean oil" else "kg"
    return {
        "name": row["product"], "quantity": f"{quantity:g} {unit}", "unit": row["price"],
        "unit_low": row["q10"], "unit_high": row["q90"], "price": price, "points": points,
        "chances": digit_chances(points, price),
        "jump": float(row["prob_jump_10pct"]), "warning": row["warning"] == "yes",
    }


# --- Words ------------------------------------------------------------------


def percent(chance):
    return "under 1%" if chance < 0.01 else f"{100 * chance:.0f}%"


def opening(data):
    """The title and the finding. Both change once a February price is published."""
    cities, out = data["cities"], [c for c in data["cities"] if c["february"]]
    together = "Cities move together, so"
    if not out:
        title = "February's receipt, before the prices exist"
        cheaper = sum(c["price"] < c["november"] for c in cities)
        inside = sum(c["low"] <= c["november"] <= c["high"] for c in cities)
        ranges = "every range" if inside == len(cities) else f"{inside} of {len(cities)} ranges"
        finding = (
            f"{cheaper} of {len(cities)} baskets are forecast cheaper than in November. {together} these are not "
            f"{cheaper} separate signs, and November's price is still inside {ranges}."
        )
    else:
        title = "February's receipt: the forecast and the price"
        inside = sum(c["low"] <= c["february"] <= c["high"] for c in out)
        forecast, november = (
            sum(abs(c[name] / c["february"] - 1) for c in out) / len(out) for name in ("price", "november")
        )
        finding = (
            f"The published price is inside the likely range in {inside} of {len(out)} capitals. The forecast missed "
            f"by {100 * forecast:.1f}% on average. Assuming November's price missed by {100 * november:.1f}%. "
            f"{together} these are not {len(out)} separate tests."
        )
    return title, finding


def tables(data):
    """Every number on the page as text, for screen readers and for a page without scripts."""
    published = any(c["february"] for c in data["cities"])
    head = ["R$, one adult, one month", "Nov 2026", "Feb 2027 forecast", "80% range", "Chance of a 5% rise"]
    baskets = [
        [
            c["name"], f"{c['november']:.2f}", f"{c['price']:.2f}", f"{c['low']:.2f} to {c['high']:.2f}",
            percent(c["rise"]), *([f"{c['february']:.2f}" if c["february"] else "not published"] if published else []),
        ]
        for c in data["cities"]
    ]
    foods = [
        [
            f"{c['name']}, {f['name'].lower()}", f["unit"], f"{f['unit_low']} to {f['unit_high']}", percent(f["jump"]),
        ]
        for c in data["cities"] for f in c["foods"]
    ]
    return "\n".join([
        lay_out(head + (["Feb 2027 published"] if published else []), baskets),
        lay_out(["R$ for one kg or bottle", "Feb 2027 forecast", "80% range", "Chance of a 10% rise"], foods),
    ])


def lay_out(head, rows):
    lines = ["<table>", "<thead><tr>", *(f"<th>{escape(cell)}</th>" for cell in head), "</tr></thead>", "<tbody>"]
    lines += ["<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>" for row in rows]
    return "\n".join([*lines, "</tbody>", "</table>"])


def first_digit_shift(data):
    """How far a first digit's chance moves if the forecast is not taken as the middle of the range."""
    return max(
        abs(c["chances"][0] - digit_chances([p for p in c["points"] if p[1] != MIDDLE], c["price"])[0])
        for c in data["cities"]
    )


def page(data):
    title, finding = opening(data)
    published = any(c["february"] for c in data["cities"])
    made = date.fromisoformat(data["made"])
    slim = {
        "cities": [
            {
                **{name: c[name] for name in ("id", "name", "held", "north", "november", "february", "low", "high")},
                **drawing(c), "others": c["others"],
                "foods": [
                    {
                        "name": f["name"], "each": f"{f['quantity']} × {f['unit_low']}-{f['unit_high']}",
                        **drawing(f), "warning": percent(f["jump"]) if f["warning"] else "",
                    }
                    for f in c["foods"]
                ],
            }
            for c in data["cities"]
        ],
        "held": data["held"], "published": published,
    }
    parts = {
        "SELECT": TEMPLATE.with_name("searchable_select.html").read_text(encoding="utf-8"),
        "TITLE": escape(title), "FINDING": escape(finding, quote=False), "YEARS": data["years"],
        "HELD": data["held"], "TESTS": data["tests"],
        "MADE": f"{made.day} {made:%B %Y}",
        "SOURCE": f'February comes from the first price in <a href="{REPO}docs/february-receipt-prices.csv">this file</a>.'
        if published else "DIEESE should publish February in early March 2027.",
        "SHIFT": f"{100 * first_digit_shift(data):.0f}", "TABLES": tables(data),
        "LOGO": b64encode(LOGO.read_bytes()).decode(),
        "DATA": json.dumps(slim, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }
    return re.sub(r"\{\{([A-Z]+)\}\}", lambda match: parts[match[1]], TEMPLATE.read_text(encoding="utf-8"))


def drawing(amount):
    return {
        "price": f"{amount['price']:.2f}", "chances": [round(c, 4) for c in amount["chances"]],
        "points": [[round(price, 4), round(chance, 4)] for price, chance in amount["points"]],
    }


def take_images():
    """Photograph the page for the README. Needs `pip install playwright`."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for name, (width, height, last) in IMAGES.items():
            shot = browser.new_page(
                viewport={"width": width, "height": height}, device_scale_factor=2, reduced_motion="reduce"
            )
            shot.goto(OUT.as_uri())
            box = shot.locator(last).bounding_box()
            clip = {"x": 0, "y": 0, "width": width, "height": round(box["y"] + box["height"]) + 12}
            shot.screenshot(path=ROOT / "assets" / name, full_page=True, clip=clip)
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--images", action="store_true", help="also take the two README images, with Playwright")
    args = parser.parse_args()
    try:
        data = load()
    except ValueError as problem:
        raise SystemExit(f"error: {problem}")
    OUT.write_text(page(data), encoding="utf-8")
    published = sum(city["february"] is not None for city in data["cities"])
    print(f"{OUT.relative_to(ROOT)}: {len(data['cities'])} capitals, {published} with a published February price")
    if args.images:
        take_images()


if __name__ == "__main__":
    main()

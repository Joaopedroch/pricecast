"""How much of a family's budget a change in the basic basket's cost moves, by region and income.

Combines the February 2027 basket forecast with the IBGE family budget survey (POF 2017-2018).
Standard library only. See docs/regional-impact.md.

    python tools/regional_impact.py fetch
    python tools/regional_impact.py build > regional-impact.csv
    python tools/regional_impact.py page > regional-impact.html
    python tools/regional_impact.py map > regional-impact-map.html
"""

import argparse
import csv
import html
import json
import math
import re
import statistics
import sys
import unicodedata
import urllib.request
import zipfile
from pathlib import Path
from xml.etree import ElementTree

POF_URL = (
    "https://ftp.ibge.gov.br/Orcamentos_Familiares/Pesquisa_de_Orcamentos_Familiares_2017_2018/"
    "Primeiros_resultados/tabelas_despesas/tabelas_despesas_xls_20191108.zip"
)
# IBGE's map of the five regions, lowest detail. Area codes 1 to 5 follow the order of REGIONS.
GEO_URL = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
    "?intrarregiao=regiao&qualidade=minima&formato=application/vnd.geo%2Bjson"
)
ROOT = Path(__file__).resolve().parent.parent
CACHE = Path("pof")
BASKET_FORECAST = ROOT / "forecasts" / "brazil-2027-02-basket.csv"
BASKET_PAGE = ROOT / "docs" / "whole-basket.md"

# IBGE publishes four tables per region. Tables 1.2.N.1 (all spending) and 1.2.N.3 (food) are used.
REGIONS = {
    "North": "1.2.1",
    "Northeast": "1.2.2",
    "Southeast": "1.2.3",
    "South": "1.2.4",
    "Center-West": "1.2.5",
}
CAPITALS = {
    "North": ["Belém"],
    "Northeast": ["Aracaju", "Fortaleza", "João Pessoa", "Natal", "Recife", "Salvador"],
    "Southeast": ["Belo Horizonte", "Rio de Janeiro", "São Paulo", "Vitória"],
    "South": ["Curitiba", "Florianópolis", "Porto Alegre"],
    "Center-West": ["Brasília", "Goiânia"],
}
# Monthly family income, in reais of January 2018, as the survey groups it.
CLASSES = [
    "Up to 1,908",
    "1,908 to 2,862",
    "2,862 to 5,724",
    "5,724 to 9,540",
    "9,540 to 14,310",
    "14,310 to 23,850",
    "Over 23,850",
]
ALL = "All families"
RISE = 5  # percent, the rise the basket forecast warns about
COLUMNS = "BCDEFGHI"  # the total, then the seven classes
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def plain(text):
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip().lower()


def fetch():
    CACHE.mkdir(exist_ok=True)
    target = CACHE / "tabelas_despesas.zip"
    request = urllib.request.Request(POF_URL, headers={"User-Agent": "PriceCast"})
    with urllib.request.urlopen(request, timeout=120) as response:
        target.write_bytes(response.read())
    with zipfile.ZipFile(target) as archive:
        archive.extractall(CACHE)
    request = urllib.request.Request(GEO_URL, headers={"User-Agent": "PriceCast"})
    with urllib.request.urlopen(request, timeout=120) as response:
        (CACHE / "regions.geojson").write_bytes(response.read())
    print(f"Saved the IBGE tables in {CACHE}/", file=sys.stderr)


def sheet_rows(workbook, sheet):
    """Rows of one worksheet as {column letter: text or number}."""
    with zipfile.ZipFile(workbook) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            for item in ElementTree.fromstring(archive.read("xl/sharedStrings.xml")).iter(f"{NS}si"):
                shared.append("".join(t.text or "" for t in item.iter(f"{NS}t")))
        root = ElementTree.fromstring(archive.read(f"xl/worksheets/sheet{sheet}.xml"))
    rows = []
    for row in root.iter(f"{NS}row"):
        cells = {}
        for cell in row.iter(f"{NS}c"):
            value = cell.find(f"{NS}v")
            if value is None:
                continue
            column = re.match(r"[A-Z]+", cell.get("r")).group()
            cells[column] = shared[int(value.text)] if cell.get("t") == "s" else float(value.text)
        rows.append(cells)
    return rows


def workbook_for(prefix):
    matches = sorted(CACHE.glob(f"Tab {prefix}.*.xlsx"))
    if not matches:
        raise SystemExit(f"No IBGE table {prefix} in {CACHE}/. Run: python tools/regional_impact.py fetch")
    return matches[0]


def check_classes(rows, where):
    """The class columns must be in the order of CLASSES."""
    for cells in rows:
        if plain(cells.get("C")).startswith("ate 1 908"):
            if "23 850" in plain(cells.get("I")) and plain(cells.get("I")).startswith("mais de"):
                return
            break
    raise SystemExit(f"{where}: income classes are not in the expected columns")


def row_values(rows, label, where):
    for cells in rows:
        if plain(cells.get("A")) == label:
            numbers = [cells.get(c) for c in COLUMNS]
            if all(isinstance(n, float) and n > 0 for n in numbers):
                return numbers
    raise SystemExit(f"{where}: no row {label!r} with a total and seven classes")


def budgets():
    """Region -> list of (group, food at home, consumption spending), monthly reais of 2018."""
    result = {}
    for region, prefix in REGIONS.items():
        workbook = workbook_for(prefix)
        spending, food = sheet_rows(workbook, 1), sheet_rows(workbook, 3)
        check_classes(spending, f"Table {prefix}.1")
        check_classes(food, f"Table {prefix}.3")
        consumption = row_values(spending, "despesas de consumo", f"Table {prefix}.1")
        at_home = row_values(food, "alimentacao no domicilio", f"Table {prefix}.3")
        result[region] = list(zip([ALL] + CLASSES, at_home, consumption))
    return result


def basket_changes(forecast=BASKET_FORECAST, page=BASKET_PAGE):
    """Capital -> (November 2026 cost, forecast, low, high) of the basic basket."""
    capitals = {c for names in CAPITALS.values() for c in names}
    november = {}
    for line in page.read_text(encoding="utf-8").splitlines():
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) > 1 and parts[0] in capitals and re.fullmatch(r"\d+\.\d\d", parts[1]):
            november[parts[0]] = float(parts[1])
    result = {}
    with open(forecast, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            city = row["product"].removeprefix("Basic basket, ")
            if city in november:
                result[city] = (november[city], float(row["price"]), float(row["q10"]), float(row["q90"]))
    missing = capitals - set(result)
    if missing:
        raise SystemExit(f"No November cost or forecast for {', '.join(sorted(missing))}")
    return result


def region_change(region, changes):
    """Percent change of the basket averaged over a region's capitals: forecast, and the 80% range ends.

    Averaging the ends of each capital's range is not the 80% range of the average, which is usually narrower.
    """
    rows = [changes[c] for c in CAPITALS[region]]
    return tuple(statistics.fmean(100 * (r[i] / r[0] - 1) for r in rows) for i in (1, 2, 3))


def build_rows(data, changes):
    rows = []
    for region, groups in data.items():
        forecast, low, high = region_change(region, changes)
        for group, food, consumption in groups:
            share = 100 * food / consumption
            rows.append(
                {
                    "region": region,
                    "income": group,
                    "food_at_home_share_pct": round(share, 1),
                    "basket_change_pct": round(forecast, 1),
                    "basket_low_pct": round(low, 1),
                    "basket_high_pct": round(high, 1),
                    "budget_points": round(share * forecast / 100, 2),
                    "budget_points_low": round(share * low / 100, 2),
                    "budget_points_high": round(share * high / 100, 2),
                    f"budget_points_if_{RISE}pct_rise": round(share * RISE / 100, 2),
                }
            )
    return rows


def shade(value, top):
    level = min(max(value / top, 0), 1)
    return f"rgb({round(250 - 105 * level)},{round(240 - 150 * level)},{round(228 - 180 * level)})"


def page(rows):
    top = max(r["food_at_home_share_pct"] for r in rows)
    by_region = {region: [r for r in rows if r["region"] == region] for region in REGIONS}
    south_low = by_region["South"][1]
    e = html.escape
    out = [
        "<!doctype html><html lang=en><meta charset=utf-8>",
        "<meta name=viewport content='width=device-width,initial-scale=1'>",
        "<title>Who feels a food price rise most in Brazil</title>",
        "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:64rem;margin:2rem auto;padding:0 1rem;color:#222}"
        "table{border-collapse:collapse;width:100%;margin:1rem 0}th,td{padding:.4rem .5rem;text-align:right}"
        "th{font-weight:600;font-size:13px;vertical-align:bottom}th:first-child,td:first-child{text-align:left}"
        "td{font-variant-numeric:tabular-nums;white-space:nowrap}.wrap{overflow-x:auto}.note{color:#555;font-size:13px}</style>",
        "<h1>Who feels a food price rise most in Brazil</h1>",
        "<p>Share of a family's consumption spending that goes to food bought for the home, by region and monthly "
        "family income. Darker cells feel a price rise more.</p>",
        "<div class=wrap><table><tr><th>Region</th>"
        + "".join(f"<th>{e(c)}</th>" for c in [ALL] + CLASSES)
        + "</tr>",
    ]
    for region, chosen in by_region.items():
        cells = "".join(
            f"<td style='background:{shade(r['food_at_home_share_pct'], top)}'>{r['food_at_home_share_pct']:.1f}%</td>"
            for r in chosen
        )
        out.append(f"<tr><td>{e(region)}</td>{cells}</tr>")
    out.append("</table></div>")
    out.append(
        f"<p class=note>Income in reais of January 2018. Source: IBGE, POF 2017-2018, tables 1.2.1 to 1.2.5. "
        f"Example: a family in the South earning up to R$1,908 spends {south_low['food_at_home_share_pct']:.1f}% "
        f"of its budget on food at home, so a {RISE}% rise costs it "
        f"{south_low[f'budget_points_if_{RISE}pct_rise']:.2f} points of its budget.</p>"
    )
    out.append("<h2>The February 2027 forecast, as points of the budget</h2>")
    out.append(
        "<div class=wrap><table><tr><th>Region</th><th>Basket change, Nov 2026 to Feb 2027</th>"
        "<th>Capitals' 80% range, averaged</th><th>Lowest income</th><th>Its range</th><th>Highest income</th>"
        f"<th>Lowest income, if the basket rises {RISE}%</th></tr>"
    )
    for region, chosen in by_region.items():
        first, low, high = chosen[0], chosen[1], chosen[-1]
        out.append(
            f"<tr><td>{e(region)}</td><td>{first['basket_change_pct']:+.1f}%</td>"
            f"<td>{first['basket_low_pct']:+.1f}% to {first['basket_high_pct']:+.1f}%</td>"
            f"<td>{low['budget_points']:+.2f}</td>"
            f"<td>{low['budget_points_low']:+.2f} to {low['budget_points_high']:+.2f}</td>"
            f"<td>{high['budget_points']:+.2f}</td>"
            f"<td>{low[f'budget_points_if_{RISE}pct_rise']:+.2f}</td></tr>"
        )
    out.append("</table></div>")
    out.append(
        "<p class=note>The basket change is the average over each region's capitals in "
        "<a href='whole-basket.md'>the whole-basket forecast</a>. It assumes all food bought for the home moves "
        "like the basket's foods.</p></html>"
    )
    return "\n".join(out)


def region_shapes(path=None):
    """Region -> list of rings of (longitude, latitude), from the IBGE map saved by fetch."""
    path = path or CACHE / "regions.geojson"
    if not path.exists():
        raise SystemExit(f"No region map in {CACHE}/. Run: python tools/regional_impact.py fetch")
    names = dict(zip(map(str, range(1, 6)), REGIONS))
    shapes = {}
    for feature in json.loads(path.read_text(encoding="utf-8"))["features"]:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        shapes[names[str(feature["properties"]["codarea"])]] = [ring for polygon in polygons for ring in polygon]
    if set(shapes) != set(REGIONS):
        raise SystemExit("The region map does not have the five regions")
    return shapes


def svg_map(shapes, values, labels, top, width=380):
    """One map of Brazil. Per region, values set the colour, up to top, and labels are lines of text."""
    points = [p for rings in shapes.values() for ring in rings for p in ring]
    west, east = min(p[0] for p in points), max(p[0] for p in points)
    south, north = min(p[1] for p in points), max(p[1] for p in points)
    squeeze = math.cos(math.radians((north + south) / 2))
    scale = width / ((east - west) * squeeze)
    height = round((north - south) * scale)

    def xy(lon, lat):
        return (lon - west) * squeeze * scale, (north - lat) * scale

    out = [f"<svg viewBox='0 0 {width} {height}' width='{width}' height='{height}' role=img>"]
    for region, rings in shapes.items():
        path = " ".join("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in map(lambda p: xy(*p), ring)) + "Z" for ring in rings)
        out.append(
            f"<path d='{path}' fill='{shade(values[region], top)}' stroke='#fff' stroke-width='1.5'>"
            f"<title>{html.escape(region)}: {html.escape(', '.join(labels[region]))}</title></path>"
        )
    for region, rings in shapes.items():
        ring = max(rings, key=len)
        x = statistics.fmean(xy(*p)[0] for p in ring)
        y = statistics.fmean(xy(*p)[1] for p in ring)
        out.append(
            f"<text x='{x:.0f}' y='{y:.0f}' text-anchor=middle font-size=12>"
            f"<tspan x='{x:.0f}' font-weight=600>{html.escape(region)}</tspan>"
            + "".join(f"<tspan x='{x:.0f}' dy=14>{html.escape(line)}</tspan>" for line in labels[region])
            + "</text>"
        )
    out.append("</svg>")
    return "".join(out)


def map_page(rows, shapes):
    by_region = {region: [r for r in rows if r["region"] == region] for region in REGIONS}
    top = max(r["food_at_home_share_pct"] for r in rows)
    rise = f"budget_points_if_{RISE}pct_rise"
    panels = []
    for title, pick in (("Families earning up to R$1,908 a month", 1), ("Families earning over R$23,850", -1)):
        values = {region: chosen[pick]["food_at_home_share_pct"] for region, chosen in by_region.items()}
        labels = {region: (f"{chosen[pick]['food_at_home_share_pct']:.1f}%",) for region, chosen in by_region.items()}
        legend = "".join(
            f"<tr><td>{html.escape(region)}</td><td>{chosen[pick]['food_at_home_share_pct']:.1f}%</td>"
            f"<td>+{chosen[pick][rise]:.2f}</td></tr>"
            for region, chosen in by_region.items()
        )
        panels.append(
            f"<figure><figcaption>{html.escape(title)}</figcaption>{svg_map(shapes, values, labels, top)}"
            f"<table><tr><th>Region</th><th>Food at home</th><th>Points if +{RISE}%</th></tr>{legend}</table></figure>"
        )
    return "\n".join(
        [
            "<!doctype html><html lang=en><meta charset=utf-8>",
            "<meta name=viewport content='width=device-width,initial-scale=1'>",
            "<title>Who feels a food price rise most in Brazil</title>",
            "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:64rem;margin:2rem auto;padding:0 1rem;color:#222}"
            ".maps{display:flex;flex-wrap:wrap;gap:2.5rem}figure{margin:0}figcaption{font-weight:600;margin-bottom:.5rem}"
            "table{border-collapse:collapse;margin-top:.5rem;font-size:13px}th,td{padding:.15rem .6rem;text-align:right}"
            "th:first-child,td:first-child{text-align:left;padding-left:0}td{font-variant-numeric:tabular-nums}"
            "svg{max-width:100%;height:auto}text{paint-order:stroke;stroke:#fff;stroke-width:3px}"
            ".note{color:#555;font-size:13px}</style>",
            "<h1>Who feels a food price rise most in Brazil</h1>",
            f"<p>Share of the budget spent on food at home, and the points of budget a {RISE}% rise in food prices "
            "would cost. Same colour scale on both maps.</p>",
            f"<div class=maps>{''.join(panels)}</div>",
            "<p class=note>Income in reais of January 2018. Sources: IBGE, POF 2017-2018, tables 1.2.1 to 1.2.5, "
            "and the IBGE map of regions. See regional-impact.md for the limits.</p></html>",
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["fetch", "build", "page", "map"])
    command = parser.parse_args().command
    sys.stdout.reconfigure(encoding="utf-8")
    if command == "fetch":
        fetch()
        return
    rows = build_rows(budgets(), basket_changes())
    if command == "build":
        writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    elif command == "page":
        print(page(rows))
    else:
        print(map_page(rows, region_shapes()))


if __name__ == "__main__":
    main()

"""Write docs/world-warnings.html, one page that works offline and on a phone.

Reads the forecasts in forecasts/world-YYYY-MM/ and the results in docs/world-warnings-results/.
Needs only pandas. The map comes from Natural Earth (public domain), packed by world-atlas.
"""

import csv
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from world_inputs import M49  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "world-warnings-results"
TEMPLATE = Path(__file__).with_name("world_page_template.html")
OUT = ROOT / "docs" / "world-warnings.html"
WIDTH = 720
NAMES = {
    "CAF": "Central African Republic", "COD": "DR Congo", "COG": "Congo", "SSD": "South Sudan",
    "SWZ": "Eswatini", "DOM": "Dominican Republic", "CPV": "Cabo Verde", "MMR": "Myanmar",
    "GMB": "Gambia", "TUR": "Türkiye", "LAO": "Laos", "PSE": "Palestine",
}
BOX = (-93, 150, -36, 57)  # west, east, south, north


def project(lon, lat):
    """Equal Earth, so no country looks larger than it is. Savric, Patterson and Jenny, 2018."""
    a = (1.340264, -0.081106, 0.000893, 0.003796)
    p = math.asin(math.sqrt(3) / 2 * math.sin(math.radians(lat)))
    q = p * p
    scale = a[0] + 3 * a[1] * q + q**3 * (7 * a[2] + 9 * a[3] * q)
    x = 2 * math.sqrt(3) * math.radians(lon - 25) * math.cos(p) / (3 * scale)
    return x, -p * (a[0] + a[1] * q + q**3 * (a[2] + a[3] * q))


def shapes(path):
    """Return ({number: (name, svg path)}, height) from a TopoJSON file."""
    atlas = json.loads(path.read_text(encoding="utf-8"))
    (sx, sy), (tx, ty) = atlas["transform"]["scale"], atlas["transform"]["translate"]
    arcs = []
    for arc in atlas["arcs"]:
        x = y = 0
        points = []
        for dx, dy in arc:
            x, y = x + dx, y + dy
            points.append((x * sx + tx, y * sy + ty))
        arcs.append(points)
    west, east, south, north = BOX
    left, right = project(west, 0)[0], project(east, 0)[0]
    top, bottom = project(25, north)[1], project(25, south)[1]
    size = WIDTH / (right - left)
    def place(lon, lat):
        x, y = project(lon, lat)
        return (x - left) * size, (y - top) * size
    found = {}
    for shape in atlas["objects"]["countries"]["geometries"]:
        polygons = shape.get("arcs", [])
        polygons = [polygons] if shape["type"] == "Polygon" else polygons
        text = []
        for polygon in polygons:
            for ring in polygon:
                line = []
                for k in ring:
                    part = arcs[k] if k >= 0 else arcs[~k][::-1]
                    line += part[1:] if line else part
                if max(p[0] for p in line) - min(p[0] for p in line) > 300:
                    continue  # a ring that crosses the edge of the map
                dots = [place(*p) for p in line]
                if max(d[0] for d in dots) < 0 or min(d[0] for d in dots) > WIDTH:
                    continue
                text.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in dots) + "Z")
        if text:
            found[int(shape.get("id", 0))] = shape["properties"]["name"], "".join(text)
    return found, round((bottom - top) * size), place


def number(value, places=1):
    return None if value is None or pd.isna(value) else round(float(value), places)


def gather():
    countries = pd.read_csv(RESULTS / "countries.csv").set_index("iso3")
    buyers = pd.read_csv(RESULTS / "buyers.csv").set_index("iso3")
    foods = pd.read_csv(RESULTS / "foods.csv", keep_default_na=False, na_values=[""])
    centres = json.loads((RESULTS / "centres.json").read_text())
    land, height, place = shapes(ROOT / "assets" / "world-110m.json")
    folder = sorted((ROOT / "forecasts").glob("world-????-??"))[-1]
    data = {"width": WIDTH, "height": height, "countries": [], "foods": [], "land": [], "map": {}}
    numbers = {code: iso3 for iso3, code in M49.items()}
    for code, (name, path) in land.items():
        if code in numbers:
            data["map"][numbers[code]] = path
        elif name != "Antarctica":
            data["land"].append(path)
    data["land"] = "".join(data["land"])
    rows = {}
    for path in sorted(folder.glob("*.csv")):
        with open(path, encoding="utf-8", newline="") as file:
            rows[path.stem.upper()] = list(csv.DictReader(file))
    some = next(iter(rows.values()))[0]
    data["made"], data["month"] = some["made"], some["month"]
    for iso3, c in countries.iterrows():
        b = buyers.loc[iso3]
        x, y = place(*centres.get(iso3, (0, -89)))  # no coordinates: off the map, the outline still shows
        name = NAMES.get(iso3) or land[M49[iso3]][0]
        data["countries"].append({
            "id": iso3, "name": name, "x": round(x, 1), "y": round(y, 1), "ahead": int(c["ahead"]), "live": iso3 in rows,
            "chance": {"v": c["verdict_10"], "g": number(c["gain_10"]), "l": number(c["low_10"]), "h": number(c["high_10"]),
                       "m": int(c["months_10"]), "real": c["verdict_10_real"], "before": number(c["before_10"])},
            "middle": {"v": c["verdict_middle"], "g": number(c["gain_middle"]), "l": number(c["low_middle"]),
                       "h": number(c["high_middle"]), "m": int(c["months_middle"])},
            "buyer": {"v": b["verdict"], "g": number(b["gain"]), "l": number(b["low"]), "h": number(b["high"]),
                      "always": number(b["always"]), "perfect": number(b["perfect"]), "m": int(b["months"])}})
    record = {(f.iso3, f.commodity): f for f in foods.itertuples()}
    names = sorted({f.commodity for f in foods.itertuples()}, key=len, reverse=True)
    grouped = {}
    for iso3, lines in rows.items():
        for r in lines:
            food = next((n for n in names if r["product"].startswith(re.sub(r"\s+", " ", n) + ", ")), r["product"].split(", ")[0])
            rest = r["product"][len(re.sub(r"\s+", " ", food)) + 2:]
            unit, market = rest.split(", ", 1)
            grouped.setdefault((iso3, food), []).append([
                market, unit, r["currency"], r["latest_month"], *(float(r[k]) for k in ("latest_price", "q05", "q25", "price", "q75", "q95")),
                *(round(100 * float(r[k]), 1) for k in ("prob_jump_10pct", "usual_10pct", "prob_jump_25pct", "usual_25pct", "model_prob_10pct")),
                int(r["chance_from"] == "model"), int(r["price_from"] == "model"), int(r["warning"] == "yes")])
    for key in sorted(set(grouped) | set(record)):
        f = record.get(key)
        entry = {"c": key[0], "f": key[1], "r": grouped.get(key, [])}
        if f is not None:
            entry.update(m=int(f.months), j=number(f.jumps), g=number(f.gain_10), gm=number(f.gain_middle),
                         t=bool(f.trust_10), tm=bool(f.trust_middle), s=f.first, said=f.said, usual=f.usual, jump=f.happened)
        data["foods"].append(entry)
    data["calibration"] = pd.read_csv(RESULTS / "calibration-10.csv").to_dict("records")
    data["final"] = json.loads((RESULTS / "final.json").read_text())
    return data


def main():
    data = json.dumps(gather(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("{{SELECT}}", TEMPLATE.with_name("searchable_select.html").read_text(encoding="utf-8"))
    assert page.count("/*DATA*/null") == 1
    OUT.write_text(page.replace("/*DATA*/null", data), encoding="utf-8")
    print(OUT, f"{OUT.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()

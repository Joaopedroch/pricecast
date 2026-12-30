"""Measure how much of a state sales tax (ICMS) rise reaches shop prices in Brazil.

Compares the same item in the same month between areas whose state raised the
standard rate and areas whose state did not. Prices: IPCA, by IBGE.
Needs numpy. See docs/icms-pass-through.md for the plan, the rule and the limits.
"""

import argparse
import csv
import gzip
import json
import math
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

API = "https://servicodados.ibge.gov.br/api/v3/agregados/7060"
FIRST, LAST = "202201", "202611"
# IBGE area: state, then (month the tax started, old rate, new rate), in percent.
AREAS = {
    "1200401": ("AC", [("202304", 17, 19)]),
    "1501": ("PA", [("202303", 17, 19)]),
    "2111300": ("MA", [("202304", 18, 20), ("202402", 20, 22), ("202502", 22, 23)]),
    "2301": ("CE", [("202401", 18, 20)]),
    "2601": ("PE", [("202401", 18, 20.5)]),
    # 22% from 20 to 31 March 2023, then 19%.
    "2800308": ("SE", [("202304", 18, 19)]),
    "2901": ("BA", [("202303", 18, 19), ("202402", 19, 20.5)]),
    "3101": ("MG", []),
    "3201": ("ES", []),
    # Both rates include 2 points for the state poverty fund.
    "3301": ("RJ", [("202403", 20, 22)]),
    "3501": ("SP", []),
    "4101": ("PR", [("202303", 18, 19), ("202403", 19, 19.5)]),
    "4301": ("RS", []),
    "5002704": ("MS", []),
    "5208707": ("GO", [("202404", 17, 19)]),
    "5300108": ("DF", [("202401", 18, 20)]),
}
# First digits of the IPCA item codes, fixed before any result was seen.
GROUPS = {
    "Packaged groceries": (
        "1102029 1102061 1104018 1104023 1104032 1104052 1104060 1109002 1109007 1109008 1109010 "
        "1109012 1111008 1111011 1111019 1111021 1111031 1111038 1112003 1112018 1112019 1113014 "
        "1113040 1114001 1114023 1114083 1114090 1114091 1115 1116001 1116005 1116022 1116026 "
        "1116033 1116041 1116048 1116071 2104"
    ),
    "Basic foods": (
        "1101 1102001 1102006 1102008 1102010 1102012 1102023 1103 1104003 1104004 1104067 "
        "1105 1106 1107 1108 1110 1111004 1111009 1112015 1113013 1114022 1116010 1116013"
    ),
    "Services without ICMS": (
        "2101001 2101002 2103042 3301 5102011 5102013 5102037 6201002 6201003 6201007 6201010 "
        "6202003 6202004 6202006 7101001 7101005 7101010 7101011 7101014 7101144 7201006 7201015 "
        "7201256 8101 8104"
    ),
}
# Counts in the published study. A partial fetch must not redefine the sample.
ITEM_COUNTS = {"Packaged groceries": 56, "Basic foods": 103, "Services without ICMS": 41}
# The next rise: state, first month, old and new rate. It starts on 11 March 2027.
NEXT = ("MS", "202703", 17, 19)
LEADS, LAGS = 3, 4  # Three months before the tax starts, then that month and the next three.
STEPS = range(-LEADS, LAGS)
T_95 = 2.131  # Student t, 15 degrees of freedom.


def month_number(text):
    return int(text[:4]) * 12 + int(text[4:6]) - 1


MONTHS = range(month_number(FIRST), month_number(LAST) + 1)


def group_of(code):
    for group, starts in GROUPS.items():
        if any(code.startswith(start) for start in starts.split()):
            return group
    return None


def full_pass_through(old, new):
    """Log price change if a tax charged inside the price is passed on in full."""
    return math.log((1 - old / 100) / (1 - new / 100))


def read_url(url):
    request = urllib.request.Request(url, headers={"User-Agent": "PriceCast"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                data = response.read()
            return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
        except OSError:
            if attempt == 3:
                raise
            time.sleep(3)


def fetch(folder, last=LAST):
    """Save monthly changes (63) and weights (66) of every item in the three groups."""
    folder.mkdir(parents=True, exist_ok=True)
    about = json.loads(read_url(f"{API}/metadados"))
    items = {}
    for entry in about["classificacoes"][0]["categorias"]:
        code = entry["nome"].split(".")[0]
        if len(code) == 7 and group_of(code):
            items[str(entry["id"])] = code
    ids = list(items)
    for start in range(0, len(ids), 40):
        chosen = ",".join(ids[start : start + 40])
        query = urllib.parse.urlencode(
            {"localidades": "N7[all]|N6[all]", "classificacao": f"315[{chosen}]"}, safe="[],|"
        )
        data = read_url(f"{API}/periodos/{FIRST}-{last}/variaveis/63|66?{query}")
        json.loads(data)
        (folder / f"ipca-{start // 40}.json.gz").write_bytes(gzip.compress(data, mtime=0))
        print(f"{min(start + 40, len(ids))} of {len(ids)} items", file=sys.stderr)


def load(folder, months=MONTHS):
    """Return {group: {code: (changes, weights)}}, arrays of month by area with NaN for gaps."""
    names, groups = list(AREAS), {group: {} for group in GROUPS}
    files = sorted(folder.glob("ipca-*.json.gz"))
    if not files:
        raise ValueError(f"No saved prices in {folder}. Run fetch first.")
    for path in files:
        for variable in json.loads(gzip.decompress(path.read_bytes())):
            place = 0 if variable["id"] == "63" else 1
            for result in variable["resultados"]:
                name = next(iter(result["classificacoes"][0]["categoria"].values()))
                code = name.split(".")[0]
                empty = np.full((2, len(months), len(names)), np.nan)
                table = groups[group_of(code)].setdefault(code, empty)
                for series in result["series"]:
                    area = series["localidade"]["id"]
                    if area not in AREAS:
                        continue
                    for month, value in series["serie"].items():
                        row = month_number(month) - months[0]
                        if 0 <= row < len(months) and re.fullmatch(r"-?\d+(\.\d+)?", value):
                            number = float(value)
                            table[place, row, names.index(area)] = (
                                math.log(1 + number / 100) if place == 0 else number
                            )
    # The future score uses only price changes for packaged groceries.
    scoring = months != MONTHS
    for group, expected in ITEM_COUNTS.items():
        if scoring and group != "Packaged groceries":
            continue
        items = groups[group]
        if len(items) != expected:
            raise ValueError(
                f"{group} has {len(items)} items, expected {expected}. "
                "Run fetch again and check for changes to the IBGE item list."
            )
        # Individual cities may lack a price. A whole missing item-month is different.
        for code, table in items.items():
            required = table[:1] if scoring else table
            if not np.isfinite(required).any(axis=2).all():
                raise ValueError(f"Incomplete monthly data for {code}. Check the date range and rerun fetch.")
    return groups


def doses(history=None):
    """Return month by area by step: the full pass-through size of each tax rise."""
    history = history or [events for _, events in AREAS.values()]
    table = np.zeros((len(MONTHS), len(history), len(STEPS)))
    for area, events in enumerate(history):
        for month, old, new in events:
            for column, step in enumerate(STEPS):
                row = month_number(month) - MONTHS[0] + step
                if 0 <= row < len(MONTHS):
                    table[row, area, column] += full_pass_through(old, new)
    return table


def condense(items, areas=None, weighted=False, largest=None):
    """Take out each item's average of the month. What is left fits in two small tables."""
    size = len(AREAS)
    left = np.zeros((len(MONTHS), size, size))
    right = np.zeros((len(MONTHS), size))
    keep = np.ones(size, bool) if areas is None else np.isin(np.arange(size), areas)
    for changes, weights in items.values():
        share = np.nanmean(weights) if weighted and np.isfinite(weights).any() else 1.0
        good = np.isfinite(changes) & keep
        if largest:
            good &= np.abs(np.nan_to_num(changes)) <= largest
        for row in np.flatnonzero(good.sum(axis=1) >= 2):
            here = good[row].astype(float)
            count = here.sum()
            values = np.where(good[row], changes[row], 0)
            left[row] += share * (np.diag(here) - np.outer(here, here) / count)
            right[row] += share * here * (values - values.sum() / count)
    return left, right


def fit(tables, dose):
    """Least squares with one average per item and month and one per area."""
    left, right = tables
    size = len(AREAS)
    corner = np.einsum("tai,tab,tbj->ij", dose, left, dose, optimize=True)
    side = np.einsum("tab,tbj->aj", left, dose, optimize=True)
    table = np.block([[corner, side.T], [side, left.sum(axis=0)]])
    answer = np.concatenate([np.einsum("tai,ta->i", dose, right), right.sum(axis=0)])
    assert table.shape == (len(STEPS) + size,) * 2
    return np.linalg.lstsq(table, answer, rcond=1e-10)[0][: len(STEPS)]


def before(effects):
    return float(effects[:LEADS].sum())


def after(effects):
    return float(effects[LEADS:].sum())


def jackknife(items, dose, measures, **options):
    """Leave one area out at a time. Returns the spread of each measure and the estimates."""
    count = len(AREAS)
    found = []
    for gone in range(count):
        areas = [area for area in range(count) if area != gone]
        effects = fit(condense(items, areas, **options), dose)
        found.append([measure(effects) for measure in measures])
    found = np.array(found)
    spread = np.sqrt((count - 1) / count * ((found - found.mean(axis=0)) ** 2).sum(axis=0))
    return spread, found


def chance(tables, measure, draws, seed=7):
    """Hand each area's tax history to another area at random."""
    dice = random.Random(seed)
    history = [events for _, events in AREAS.values()]
    actual = measure(fit(tables, doses(history)))
    found = []
    for _ in range(draws):
        dice.shuffle(history)
        found.append(measure(fit(tables, doses(history))))
    hits = sum(abs(value) >= abs(actual) for value in found)
    return (hits + 1) / (draws + 1), sorted(found)


def show(title, rows):
    print("|", " | ".join(title), "|")
    print("|", " | ".join("---" for _ in title), "|")
    for row in rows:
        print("|", " | ".join(row), "|")
    print()


def ranged(value, spread):
    return f"{value:.2f}", f"{value - T_95 * spread:.2f} to {value + T_95 * spread:.2f}"


def report(folder, draws):
    groups, dose = load(folder), doses()
    rows, path = [], []
    for group, items in groups.items():
        tables = condense(items)
        effects = fit(tables, dose)
        spread, _ = jackknife(items, dose, [after, before])
        luck, _ = chance(tables, after, draws)
        cells = int(sum(np.isfinite(changes).sum() for changes, _ in items.values()))
        rows.append(
            [group, f"{len(items)}", f"{cells:,}", *ranged(after(effects), spread[0]), f"{luck:.3f}"]
            + list(ranged(before(effects), spread[1]))
        )
        path.append([group, *(f"{value:+.2f}" for value in effects)])
    title = ["Share of the tax rise", "Items", "Prices", "Four months", "95% range", "By chance"]
    show([*title, "Three months before", "95% range"], rows)
    show(["Month (0 is when the tax starts)", *(f"{step:+d}" for step in STEPS)], path)


def check(folder, draws):
    """Try to break the main result."""
    items, dose = load(folder)["Packaged groceries"], doses()
    rows = []

    def add(name, dose, **options):
        effects = fit(condense(items, **options), dose)
        spread, _ = jackknife(items, dose, [after], **options)
        rows.append([name, *ranged(after(effects), spread[0])])

    add("As planned", dose)
    add("Items weighted by their share in the index", dose, weighted=True)
    add("Without monthly moves above 20%", dose, largest=math.log(1.2))
    states = [state for state, _ in AREAS.values()]
    others = [area for area, state in enumerate(states) if state != "SE"]
    effects = fit(condense(items, others), dose)
    rows.append(["Without Sergipe", f"{after(effects):.2f}", ""])
    for year in ("2023", "2024"):
        history = [events for _, events in AREAS.values()]
        moved = [a for a, events in enumerate(history) if any(e[0][:4] != year for e in events)]
        rest = [area for area in range(len(states)) if area not in moved]
        effects = fit(condense(items, rest), dose)
        rows.append([f"Only states whose rises were all in {year}", f"{after(effects):.2f}", ""])
    show(["Packaged groceries", "Four months", "95% range"], rows)
    _, found = jackknife(items, dose, [after])
    order = sorted(zip(found[:, 0], states))
    print("Leaving one state out:", ", ".join(f"{state} {value:.2f}" for value, state in order))
    _, lucky = chance(condense(items), after, draws)
    low, high = lucky[int(0.025 * draws)], lucky[int(0.975 * draws)]
    print(f"With tax histories shuffled, 95% of results fall between {low:.2f} and {high:.2f}")


def lead_over_others(items, area, others):
    """Each month, how much more an area's items rose than the same items elsewhere."""
    gaps = []
    for changes, _ in items.values():
        rest = changes[:, others]
        count = np.isfinite(rest).sum(axis=1)
        average = np.where(count > 0, np.nansum(rest, axis=1) / np.maximum(count, 1), np.nan)
        gaps.append(changes[:, area] - average)
    gaps = np.array(gaps)
    count = np.isfinite(gaps).sum(axis=0)
    return np.where(count > 0, np.nansum(gaps, axis=0) / np.maximum(count, 1), np.nan)


def quiet_sums(items):
    """Four-month sums of that lead, away from any tax rise, around each area's own average."""
    size, found = len(AREAS), []
    busy = doses().any(axis=2)
    for area in range(size):
        lead = lead_over_others(items, area, [other for other in range(size) if other != area])
        lead = np.where(busy[:, area], np.nan, lead)
        lead = lead - np.nanmean(lead)
        sums = [lead[row : row + LAGS].sum() for row in range(len(lead) - LAGS + 1)]
        found += [value for value in sums if np.isfinite(value)]
    return found


def forecast(folder, made):
    """Turn the estimate into a dated forecast for the next tax rise."""
    items, dose = load(folder)["Packaged groceries"], doses()
    share = after(fit(condense(items), dose))
    spread, _ = jackknife(items, dose, [after])
    uf, first, old, new = NEXT
    area = [state for state, _ in AREAS.values()].index(uf)
    usual = np.nanmean(lead_over_others(items, area, [a for a in range(len(AREAS)) if a != area]))
    full = full_pass_through(old, new)
    noise = float(np.std(quiet_sums(items)))
    width = 1.96 * math.hypot(noise, spread[0] * full)
    values = [share * full, share * full - width, share * full + width, full, LAGS * usual]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("made,state,first_month,months,expected,low,high,full,usual_lead".split(","))
    writer.writerow([made, uf, first, LAGS, *(f"{100 * value:.2f}" for value in values)])


def score(folder, path, leave_out=()):
    """Compare a saved forecast with what happened. All numbers are in percent."""
    with open(path, encoding="utf-8", newline="") as source:
        plan = next(csv.DictReader(source))
    start = month_number(plan["first_month"])
    months = range(start, start + int(plan["months"]))
    states = [state for state, _ in AREAS.values()]
    area = states.index(plan["state"])
    others = [a for a, uf in enumerate(states) if a != area and uf not in leave_out]
    lead = lead_over_others(load(folder, months)["Packaged groceries"], area, others)
    if not np.isfinite(lead).all():
        raise ValueError("Some months of the forecast have no prices yet")
    actual = 100 * float(lead.sum()) - float(plan["usual_lead"])
    inside = float(plan["low"]) <= actual <= float(plan["high"])
    show(
        ["", "Extra rise, %", "Miss"],
        [
            ["What happened", f"{actual:.2f}", ""],
            *(
                [name, f"{guess:.2f}", f"{abs(actual - guess):.2f}"]
                for name, guess in (
                    ("Forecast", float(plan["expected"])),
                    ("No pass-through", 0.0),
                    ("Full pass-through", float(plan["full"])),
                )
            ),
        ],
    )
    print("Inside the forecast range:", "yes" if inside else "no")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch", "report", "check", "forecast", "score"])
    parser.add_argument("--folder", type=Path, default=Path("prices/ipca"))
    parser.add_argument("--draws", type=int, default=5000)
    parser.add_argument("--last", default=LAST, help="last month to fetch, such as 202706")
    parser.add_argument("--made", help="day the forecast is written down")
    parser.add_argument("--forecast", type=Path, default=Path("forecasts/icms-campo-grande.csv"))
    parser.add_argument("--leave-out", nargs="*", default=[], help="states with another change")
    options = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if options.command == "fetch":
        fetch(options.folder, options.last)
    elif options.command == "report":
        report(options.folder, options.draws)
    elif options.command == "check":
        check(options.folder, options.draws)
    elif options.command == "forecast":
        if not options.made:
            parser.error("forecast needs --made YYYY-MM-DD")
        forecast(options.folder, options.made)
    else:
        score(options.folder, options.forecast, options.leave_out)


if __name__ == "__main__":
    main()

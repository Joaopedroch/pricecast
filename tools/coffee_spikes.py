"""Measure how long coffee prices stay high after a jump of at least 10%.

Finds separate spikes in DIEESE shelf prices for 16 Brazilian capitals, times the return
to the old price, compares it with random price paths and tests a few warning signs.
Standard library only. See docs/coffee-spikes.md for the rules, results and limits.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import functools
from html import unescape
import json
import math
from pathlib import Path
import random
import re
import statistics
import sys
from urllib.request import Request, urlopen
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dieese_forecast as dieese  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
# The first study used two cities. The other 14 were kept unseen for the second one.
CITIES = {"sao-paulo": "São Paulo", "vitoria": "Vitória"}
NEW_CITIES = {
    "aracaju": "Aracaju",
    "belem": "Belém",
    "belo-horizonte": "Belo Horizonte",
    "brasilia": "Brasília",
    "curitiba": "Curitiba",
    "florianopolis": "Florianópolis",
    "fortaleza": "Fortaleza",
    "goiania": "Goiânia",
    "joao-pessoa": "João Pessoa",
    "natal": "Natal",
    "porto-alegre": "Porto Alegre",
    "recife": "Recife",
    "rio-de-janeiro": "Rio de Janeiro",
    "salvador": "Salvador",
}
FIRST, LAST, SPLIT = "1995-01", "2026-11", "2015-01"
HORIZONS = (3, 6)
ALL_CITIES = {**NEW_CITIES, **CITIES}
BCB_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados?formato=json&dataInicial=01/01/{}&dataFinal=31/12/{}"
WORLD_BANK_URL = "https://www.worldbank.org/en/research/commodity-markets"


@functools.lru_cache(None)
def month_number(month):
    return int(month[:4]) * 12 + int(month[5:]) - 1


def month_name(number):
    return f"{number // 12}-{number % 12 + 1:02}"


def download(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=90) as reply:
        return reply.read()


def fetch(folder, first=FIRST, last=LAST):
    """Download 16 price tables, inflation, the exchange rate and World Bank coffee prices."""
    cities, products = dieese.list_dieese_capitals()
    ids = {dieese.slugify(name): city for city, name, _ in cities}
    start, end = dieese.dieese_month(first), dieese.dieese_month(last)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda x: dieese.fetch_city_html(ids[x], products, folder / f"{x}.html", start, end), ALL_CITIES))
    for name, series in (("ipca", 433), ("usdbrl", 3698)):
        (folder / f"{name}.json").write_bytes(download(BCB_URL.format(series, first[:4], last[:4])))
    page = download(WORLD_BANK_URL).decode("utf-8", "replace")
    link = re.search(r'https://[^"]*CMO-Historical-Data-Monthly\.xlsx', page)
    if not link:
        raise ValueError(f"No monthly price file found on {WORLD_BANK_URL}")
    (folder / "worldbank.xlsx").write_bytes(download(link[0]))
    for slug in ALL_CITIES:
        load(folder, slug)
    deflate({}, folder)
    world_prices(folder)
    print(f"Saved 16 price tables, inflation, exchange rate and world prices in {folder}")


def complete(months, where, first=FIRST, last=LAST):
    """Stop if a month is missing, because a short download would change the answer."""
    expected = range(month_number(first), month_number(last) + 1)
    missing = [month_name(n) for n in expected if n not in months]
    if missing:
        raise ValueError(f"{where}: no value for {', '.join(missing[:5])}")
    return {n: months[n] for n in expected}


@functools.lru_cache(None)
def load(folder, slug):
    """Return {month number: price}. The 14 later cities may miss a few months, which stay empty."""
    path = folder / f"{slug}.html"
    table = dieese.parse_dieese_html(path.read_text(encoding="utf-8", errors="replace"))
    prices = {month_number(m): Decimal(str(row["Café"])) for m, row in table.items() if row["Café"]}
    if slug in CITIES:
        return complete(prices, path)
    months = month_number(LAST) - month_number(FIRST) + 1
    if month_number(LAST) not in prices or len(prices) < months - 12:
        raise ValueError(f"{path}: {len(prices)} of {months} months, the download looks incomplete")
    return prices


def deflate(prices, folder):
    """Put prices in reais of the last month, using IPCA."""
    path = folder / "ipca.json"
    changes = {}
    for row in json.loads(path.read_text(encoding="utf-8")):
        day, month, year = row["data"].split("/")
        changes[month_number(f"{year}-{month}")] = Decimal(str(float(row["valor"])))
    level, levels = Decimal(1), {}
    for number, change in complete(changes, path).items():
        level *= 1 + change / 100
        levels[number] = level
    return {n: price * level / levels[n] for n, price in prices.items()}


def follow(prices, start, tolerance):
    """Describe the spike that began in month `start`.

    `length` is the number of months to the first of two months in a row near the old price.
    `closed` is the second of those months. Both are None while the spike is open.
    """
    before, last = prices[start - 3], max(prices)
    limit = before * (100 + tolerance) / 100
    near = lambda n: n in prices and prices[n] <= limit  # noqa: E731
    end = next((n for n in range(start + 1, last) if near(n) and near(n + 1)), None)
    return {
        "start": start,
        "before": before,
        "rise": prices[start] / before - 1,
        "peak": max(p for n, p in prices.items() if start <= n <= start + 12) / before - 1,
        "length": end - start if end else None,
        "closed": end + 1 if end else None,
        "last": last,
        "prices": prices,
    }


def find_spikes(prices, tolerance=5, wait=12, jump=10):
    """Return separate spikes, oldest first."""

    def jumped(n):
        if n not in prices or n - 3 not in prices:
            return None
        return dieese.exact_jump(prices[n], prices[n - 3], jump)

    spikes, free_from = [], min(prices)
    for n in range(min(prices), max(prices) + 1):
        if n < free_from or not jumped(n) or jumped(n - 1) is not False:
            continue
        spike = follow(prices, n, tolerance)
        spikes.append(spike)
        free_from = min(spike["closed"] + 1 if spike["closed"] else n + wait, n + wait)
    return spikes


def recovered(spike, horizon):
    """True or False once the horizon has passed, None before that."""
    if spike["start"] + horizon > spike["last"]:
        return None
    return spike["closed"] is not None and spike["closed"] <= spike["start"] + horizon


def share(spikes, horizon):
    """Chance of recovery, pulled slightly towards one half so it is never 0 or 1."""
    return (sum(recovered(s, horizon) for s in spikes) + 1) / (len(spikes) + 2)


def forecast(history, spike, horizon):
    """Two chances of recovery, from earlier spikes whose result was known when this one began."""
    known = [s for s in history if s["start"] + horizon <= spike["start"]]
    middle = statistics.median(s["rise"] for s in known) if known else 0
    alike = [s for s in known if (s["rise"] >= middle) == (spike["rise"] >= middle)]
    return share(known, horizon), share(alike, horizon)


def score(history, spikes, horizon, split=SPLIT):
    """Return (spikes tested, Brier score of the average, Brier score of the size rule)."""
    misses = []
    for s in spikes:
        result = recovered(s, horizon)
        if s["start"] >= month_number(split) and result is not None:
            misses.append([(chance - result) ** 2 for chance in forecast(history, s, horizon)])
    if not misses:
        return 0, None, None
    return len(misses), *(statistics.fmean(column) for column in zip(*misses))


def wilson(hits, n, z=1.959964):
    """95% interval for a share."""
    if not n:
        return 0.0, 1.0
    p = hits / n
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / (1 + z * z / n)
    return max(0.0, middle - half), min(1.0, middle + half)


def tally(spikes, horizon):
    results = [r for s in spikes if (r := recovered(s, horizon)) is not None]
    return sum(results), len(results)


def report(folder):
    data = {slug: find_spikes(load(folder, slug)) for slug in CITIES}
    for slug, spikes in data.items():
        print(f"\n{CITIES[slug]}\n\n| Spike began | Before (R$/kg) | First rise | Highest in 12 months | First month back |")
        print("| --- | ---: | ---: | ---: | --- |")
        for s in spikes:
            length = s["length"] if s["length"] else f"open after {s['last'] - s['start']}"
            print(f"| {month_name(s['start'])} | {s['before']:.2f} | +{s['rise']:.1%} | +{s['peak']:.0%} | {length} |")
    print("\n| Recovered within | City | Before 2015 | 95% range | 2015 on |\n| --- | --- | --- | --- | --- |")
    for horizon in (*HORIZONS, 12):
        for slug, spikes in data.items():
            old = tally([s for s in spikes if s["start"] < month_number(SPLIT)], horizon)
            new = tally([s for s in spikes if s["start"] >= month_number(SPLIT)], horizon)
            low, high = wilson(*old)
            print(f"| {horizon} months | {CITIES[slug]} | {old[0]} of {old[1]} | {low:.0%} to {high:.0%} "
                  f"| {new[0]} of {new[1]} |")
    print("\n| Brier score | City | Spikes | Historical average | Size rule |\n| --- | --- | ---: | ---: | ---: |")
    for horizon in HORIZONS:
        for slug, spikes in data.items():
            n, average, size = score(data["sao-paulo"], spikes, horizon)
            print(f"| {horizon} months | {CITIES[slug]} | {n} | " + (f"{average:.3f} | {size:.3f} |" if n else "n/a | n/a |"))


def variants(folder, slugs):
    """Judge the planned spikes again under other rules, then change the rules that pick the spikes."""
    spikes = load_all(folder, slugs)
    real = {slug: deflate(load(folder, slug), folder) for slug in slugs}

    def again(**options):
        return [s for slug in slugs for s in find_spikes(load(folder, slug), **options)]

    rows = {
        "As planned": (spikes, 5),
        "Same spikes, within 2% of the old price": ([{**s, **follow(s["prices"], s["start"], 2)} for s in spikes], 2),
        "Same spikes, within 10% of the old price": ([{**s, **follow(s["prices"], s["start"], 10)} for s in spikes], 10),
        "Same spikes, corrected by inflation": ([{**s, **follow(real[s["city"]], s["start"], 5)} for s in spikes], 5),
        "Same spikes, only before 2020": ([s for s in spikes if s["start"] < month_number("2020-01")], 5),
        "Same spikes, only from 2005 on": ([s for s in spikes if s["start"] >= month_number("2005-01")], 5),
        "6 months before a new spike": (again(wait=6), 5),
        "24 months before a new spike": (again(wait=24), 5),
    }
    if slugs == ["sao-paulo"]:
        # DIEESE was changing its survey in March 2009, when only São Paulo's coffee fell by 16%.
        prices, step = load(folder, "sao-paulo"), month_number("2009-03")
        joined = {n: p * prices[step - 1] / prices[step] if n >= step else p for n, p in prices.items()}
        rows["Same spikes, without the fall of March 2009"] = ([follow(joined, s["start"], 5) for s in spikes], 5)
    return rows


def check(folder):
    for name, slugs in (*((name, [slug]) for slug, name in CITIES.items()), ("14 new cities", list(NEW_CITIES))):
        print(f"\n| {name} | Within 3 months | Within 6 months | Random paths, 6 months | Within 12 months | Still open |")
        print("| --- | --- | --- | ---: | --- | ---: |")
        for label, (spikes, tolerance) in variants(folder, slugs).items():
            cells = ["{} of {}".format(*tally(spikes, h)) for h in (*HORIZONS, 12)]
            cells.insert(2, f"{versus_chance(spikes, tolerance, 500)[6][1]:.0%}")
            print(f"| {label} | {' | '.join(cells)} | {sum(s['length'] is None for s in spikes)} |")


def svg(out, height, title, body):
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 {height}" role="img" font-size="14" '
        f'font-family="system-ui, sans-serif" fill="#191919"><title>{title}</title>'
        f'<rect width="420" height="{height}" fill="#ffffff"/>'
    )
    out.write_text("\n".join([head, *body, "</svg>"]) + "\n", encoding="utf-8")
    print(f"Saved {out}")


BLUE, GRAY, MUTED, GRID = "#257de0", "#898781", 'fill="#666666"', "#e1e0d9"


def line(points, color, more=""):
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" {more}/>'


def chart(folder, out):
    """Draw São Paulo's fastest and slowest finished spikes and the latest one, which is open."""
    prices = load(folder, "sao-paulo")
    spikes = find_spikes(prices)
    done = sorted((s for s in spikes if s["length"]), key=lambda s: s["length"])
    latest = [s for s in spikes if not s["length"]][-1]
    plots = [
        (done[0], f"Fastest: first back in month {done[0]['length']}"),
        (done[-1], f"Slowest to end: month {done[-1]['length']}"),
        (latest, f"Latest: open after {latest['last'] - latest['start']} months"),
    ]
    e = [
        '<text x="16" y="28" font-size="18" font-weight="600">Coffee is slow to come back down</text>',
        f'<text x="16" y="50" {MUTED}>São Paulo, change from the price before the jump</text>',
    ]
    span = done[-1]["length"] + 1
    for row, (s, label) in enumerate(plots):
        top = 96 + row * 196
        x = lambda k: 58 + (k + 3) / (span + 3) * 346  # noqa: E731
        y = lambda v, top=top: top + (90 - v) / 100 * 130  # noqa: E731
        e.append(f'<text x="16" y="{top - 12}" font-weight="600">{month_name(s["start"])}. {label}</text>')
        e.append(f'<rect x="58" y="{y(5):.1f}" width="346" height="{y(-10) - y(5):.1f}" fill="#e8f1fc"/>')
        for v in (0, 40, 80):
            e.append(f'<line x1="58" y1="{y(v):.1f}" x2="404" y2="{y(v):.1f}" stroke="{GRID}"/>')
            e.append(f'<text x="50" y="{y(v) + 5:.1f}" text-anchor="end" {MUTED}>{f"+{v}%" if v else "0%"}</text>')
        stop = s["start"] + s["length"] if s["length"] else min(s["last"], s["start"] + span)
        points = [(n - s["start"], float(prices[n] / s["before"] - 1) * 100) for n in range(s["start"] - 3, stop + 1)]
        e.append(line([(x(k), y(v)) for k, v in points], BLUE))
        k, v = points[-1]
        e.append(f'<circle cx="{x(k):.1f}" cy="{y(v):.1f}" r="5" fill="{BLUE}" stroke="#ffffff" stroke-width="2"/>')
        for other in spikes:
            k = other["start"] - s["start"]
            if 0 < k < stop - s["start"]:
                height = y(dict(points)[k])
                e.append(f'<text x="{x(k) + 6:.1f}" y="{height - 26:.1f}" text-anchor="middle" {MUTED}>new jump</text>')
        k = month_number("2009-03") - s["start"]
        if 0 < k < stop - s["start"]:
            e.append(f'<text x="{x(k):.1f}" y="{y(dict(points)[k - 1]) - 14:.1f}" text-anchor="middle" {MUTED}>survey changed</text>')
        for k in range(0, span, 12):
            e.append(f'<text x="{x(k):.1f}" y="{top + 148}" text-anchor="middle" {MUTED}>{k}</text>')
    e.append(f'<text x="16" y="{top + 172}" {MUTED}>Months since the jump. Dot: first month back or latest.</text>')
    e.append(f'<text x="16" y="{top + 192}" {MUTED}>Blue: at most 5% above the old price. Data: DIEESE.</text>')
    svg(out, 700, "Coffee in São Paulo: how long the price stayed high after three jumps", e)


def still_high(spikes, months=24):
    """Share of spikes not yet over by each month. Open spikes count only as long as we could watch them."""
    left = [1.0]
    for month in range(1, months + 1):
        watched = [s for s in spikes if s["start"] + month <= s["last"]
                   and (s["closed"] is None or s["closed"] - s["start"] >= month)]
        ended = sum(s["closed"] == s["start"] + month for s in watched)
        left.append(left[-1] * (1 - ended / len(watched)) if watched else left[-1])
    return left


def chart_capitals(folder, out):
    """Draw how many spikes were still high by month in the 14 new cities, next to random paths."""
    spikes = load_all(folder, NEW_CITIES)
    real = still_high(spikes)
    paths = [random_paths(s["prices"], s, months=24, paths=500) for s in spikes]
    chance = [1 - statistics.fmean(p[month] for p in paths) for month in range(25)]
    x = lambda k: 58 + k / 24 * 340  # noqa: E731
    y = lambda v: 80 + (1 - v) * 220  # noqa: E731
    e = [
        '<text x="16" y="28" font-size="18" font-weight="600">Most spikes outlast a year</text>',
        f'<text x="16" y="50" {MUTED}>Coffee spikes still above the old price, 14 capitals</text>',
    ]
    for v in (0, 0.25, 0.5, 0.75, 1):
        e.append(f'<line x1="58" y1="{y(v):.1f}" x2="398" y2="{y(v):.1f}" stroke="{GRID}"/>')
        e.append(f'<text x="50" y="{y(v) + 5:.1f}" text-anchor="end" {MUTED}>{v:.0%}</text>')
    e.append(line([(x(k), y(v)) for k, v in enumerate(chance)], GRAY, 'stroke-dasharray="5 4"'))
    e.append(line([(x(k), y(v)) for k, v in enumerate(real)], BLUE))
    e.append(f'<text x="{x(15):.1f}" y="{y(real[15]) - 14:.1f}" text-anchor="middle">Real prices</text>')
    e.append(f'<text x="{x(12):.1f}" y="{y(chance[12]) + 26:.1f}" text-anchor="end" {MUTED}>Prices moving at random</text>')
    for k in range(0, 25, 6):
        e.append(f'<text x="{x(k):.1f}" y="322" text-anchor="middle" {MUTED}>{k}</text>')
    e.append(f'<text x="16" y="348" {MUTED}>Months since the jump. {len(spikes)} spikes, 1995 to 2026.</text>')
    e.append(f'<text x="16" y="368" {MUTED}>The gap is within what luck can explain. Data: DIEESE.</text>')
    svg(out, 380, "Share of coffee spikes still above the old price, by month, next to random price paths", e)


@functools.lru_cache(None)
def world_prices(folder):
    """Return {month number: world coffee price in reais}, half Arabica and half Robusta."""
    with zipfile.ZipFile(folder / "worldbank.xlsx") as book:
        read = lambda name: book.read(name).decode("utf-8")  # noqa: E731
        sheet = re.search(r'<sheet [^>]*name="Monthly Prices"[^>]*r:id="([^"]+)"', read("xl/workbook.xml"))[1]
        links = re.findall(r"<Relationship [^>]*>", read("xl/_rels/workbook.xml.rels"))
        target = next(re.search(r'Target="([^"]+)"', x)[1] for x in links if f'Id="{sheet}"' in x)
        texts = [
            unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", item)))
            for item in re.findall(r"<si>(.*?)</si>", read("xl/sharedStrings.xml"), re.S)
        ]
        rows = []
        for row in re.findall(r"<row [^>]*>(.*?)</row>", read("xl/" + target.removeprefix("/xl/")), re.S):
            cells = re.findall(r'<c r="([A-Z]+)\d+"([^>]*)>(?:<f>[^<]*</f>)?<v>([^<]*)</v>', row)
            rows.append({c: texts[int(v)] if 't="s"' in more else v for c, more, v in cells})
    columns = []
    for name in ("Coffee, Arabica", "Coffee, Robusta"):
        found = {c for row in rows for c, v in row.items() if v.strip() == name}
        if len(found) != 1:
            raise ValueError(f"worldbank.xlsx: expected one column named {name}, found {len(found)}")
        columns += found
    dollars = {}
    for row in rows:
        if re.fullmatch(r"\d{4}M\d\d", row.get("A", "")):
            try:
                dollars[month_number(row["A"].replace("M", "-"))] = statistics.fmean(float(row[c]) for c in columns)
            except (KeyError, ValueError):
                continue
    rates = {}
    for row in json.loads((folder / "usdbrl.json").read_text(encoding="utf-8")):
        _, month, year = row["data"].split("/")
        rates[month_number(f"{year}-{month}")] = float(row["valor"])
    return complete({n: dollars[n] * rate for n, rate in rates.items() if n in dollars}, "World price")


def signs(spike, world):
    """What a shopper could have known when the spike began. Lower means a faster return, if the idea is right."""
    n = spike["start"]
    change = lambda months: world[n] / world[n - months] - 1 if n - months in world else None  # noqa: E731
    return {"size": float(spike["rise"]), "world6": change(6), "world3": change(3)}


def chance_by_sign(history, spike, horizon, name):
    """Chance from all earlier spikes, and from those on the same side of the sign."""
    known = [s for s in history if s["start"] + horizon <= spike["start"] and s["signs"][name] is not None]
    middle = 0 if name == "world3" else statistics.median(s["signs"][name] for s in known)
    side = lambda s: s["signs"][name] < middle  # noqa: E731
    return share(known, horizon), share([s for s in known if side(s) == side(spike)], horizon)


def by_year(rows, statistic=None, draws=5000, seed=0):
    """95% range from drawing whole calendar years of spikes again, because cities share shocks.

    `rows` holds (month number, value). The range is for the mean, or for another `statistic`.
    """
    years = {}
    for n, value in rows:
        years.setdefault(n // 12, []).append(value)
    groups = list(years.values())
    if statistic is None:
        # Adding up each year once is much faster than visiting every spike in every draw.
        groups = [(sum(group), len(group)) for group in groups]
    rng = random.Random(seed)
    results = []
    for _ in range(draws):
        drawn = rng.choices(groups, k=len(groups))
        if statistic is None:
            results.append(sum(total for total, _ in drawn) / sum(count for _, count in drawn))
        else:
            results.append(statistic([v for group in drawn for v in group]))
    results.sort()
    return results[int(0.025 * draws)], results[int(0.975 * draws) - 1]


def random_paths(prices, spike, tolerance=5, paths=2000, months=12, block=6, seed=0):
    """Share of random paths recovered by each month after this spike, from month 0 on.

    The next monthly changes are drawn from the whole history of the same city, in blocks.
    """
    changes = [math.log(prices[n] / prices[n - 1]) for n in sorted(prices) if n - 1 in prices]
    changes += changes[:block]
    limit = math.log(1 + tolerance / 100)
    start = math.log(1 + spike["rise"])
    rng = random.Random(f"{seed}-{spike['start']}")
    ended = [0] * (months + 1)
    for _ in range(paths):
        steps = []
        while len(steps) < months:
            first = rng.randrange(len(changes) - block)
            steps += changes[first : first + block]
        level, near = start, False
        for month, step in enumerate(steps[:months], 1):
            level += step
            if near and level <= limit:
                ended[month] += 1
                break
            near = level <= limit
    return [sum(ended[: month + 1]) / paths for month in range(months + 1)]


def load_all(folder, slugs):
    """Return every spike of the named cities with its warning signs."""
    world = world_prices(folder)
    return [
        {**s, "city": slug, "signs": signs(s, world)} for slug in slugs for s in find_spikes(load(folder, slug))
    ]


def how_rare(spikes):
    """Share recovered at each horizon, with its range."""
    rows = {}
    for horizon in (*HORIZONS, 12):
        results = [(s["start"], r) for s in spikes if (r := recovered(s, horizon)) is not None]
        rows[horizon] = sum(r for _, r in results), len(results), *by_year(results)
    return rows


def price_after(spikes, months):
    """Median change from the old price, its range, and how often the price fell below the spike month."""
    rows = []
    for s in spikes:
        later = s["prices"].get(s["start"] + months)
        if later:
            rows.append((s["start"], float(later / s["before"] - 1), later < s["prices"][s["start"]]))
    change = [(n, value) for n, value, _ in rows]
    lower = [(n, value) for n, _, value in rows]
    return (statistics.median(v for _, v in change), by_year(change, statistics.median),
            statistics.fmean(v for _, v in lower), by_year(lower))


def versus_chance(spikes, tolerance=5, paths=2000):
    """Observed share, share on random paths and the difference with its range."""
    expected = [random_paths(s["prices"], s, tolerance, paths) for s in spikes]
    rows = {}
    for horizon in (*HORIZONS, 12):
        pairs = [(s["start"], result, e[horizon]) for s, e in zip(spikes, expected)
                 if (result := recovered(s, horizon)) is not None]
        observed, chance = (statistics.fmean(p[i] for p in pairs) for i in (1, 2))
        rows[horizon] = observed, chance, observed - chance, by_year([(n, a - b) for n, a, b in pairs])
    return rows


def sign_gain(history, spikes, horizon, name, split=SPLIT):
    """Return (spikes, Brier of the average, Brier with the sign, range of the gain) for later spikes."""
    rows = []
    for s in spikes:
        result = recovered(s, horizon)
        if s["start"] >= month_number(split) and result is not None:
            rows.append((s["start"], [(c - result) ** 2 for c in chance_by_sign(history, s, horizon, name)]))
    average, sign = (statistics.fmean(v[i] for _, v in rows) for i in (0, 1))
    return len(rows), average, sign, by_year([(n, a - b) for n, (a, b) in rows])


def capitals(folder):
    """The second study: 14 cities that were not looked at in the first one."""
    new = load_all(folder, NEW_CITIES)
    everything = new + load_all(folder, CITIES)
    print(f"14 new cities: {len(new)} spikes in {len({s['start'] // 12 for s in new})} calendar years.\n")
    print("| Recovered within | Spikes | Share | 95% range | Random paths | Difference | 95% range |")
    print("| --- | --- | ---: | --- | ---: | ---: | --- |")
    rare, chance = how_rare(new), versus_chance(new)
    for horizon, (hits, n, low, high) in rare.items():
        _, expected, gap, (a, b) = chance[horizon]
        print(f"| {horizon} months | {hits} of {n} | {hits / n:.0%} | {low:.0%} to {high:.0%} | {expected:.0%} "
              f"| {100 * gap:+.0f} | {100 * a:+.0f} to {100 * b:+.0f} |")
    print("\n| After the spike | Median price against the old one | 95% range | Lower than in the spike month | 95% range |")
    print("| --- | ---: | --- | ---: | --- |")
    for months in (6, 12):
        middle, (a, b), lower, (c, d) = price_after(new, months)
        print(f"| {months} months | {middle:+.0%} | {a:+.0%} to {b:+.0%} | {lower:.0%} | {c:.0%} to {d:.0%} |")
    print("\n| Sign | Test | Within | Spikes | Average | With the sign | Gain | 95% range |")
    print("| --- | --- | --- | ---: | ---: | ---: | ---: | --- |")
    names = {"size": "Small first rise", "world6": "World price rose little in 6 months",
             "world3": "World price already falling"}
    for name, label in names.items():
        for split, horizon in ((SPLIT, 3), (SPLIT, 6), (SPLIT, 12), ("2005-01", 6)):
            n, average, sign, (a, b) = sign_gain(everything, new, horizon, name, split)
            print(f"| {label} | From {split[:4]} | {horizon} months | {n} | {average:.3f} | {sign:.3f} "
                  f"| {average - sign:+.3f} | {a:+.3f} to {b:+.3f} |")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch", "report", "check", "capitals", "chart"])
    parser.add_argument("--folder", type=Path, default=ROOT / "prices" / "coffee")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.command == "chart":
            chart(args.folder, ROOT / "assets" / "coffee-spikes.svg")
            chart_capitals(args.folder, ROOT / "assets" / "coffee-spikes-capitals.svg")
        else:
            {"fetch": fetch, "report": report, "check": check, "capitals": capitals}[args.command](args.folder)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    main()

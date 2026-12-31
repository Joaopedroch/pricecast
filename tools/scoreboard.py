"""Score every forecast on record and write one page that anyone can check.

Finds the files in forecasts/, takes the first committed version of each forecast,
gets the published prices and compares the forecast with simple guesses.
Standard library and git only. See docs/scoreboard-guide.md.
"""

import argparse
import csv
import fnmatch
import math
import os
import random
import re
import sys
import tempfile
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import conab_prices
import dieese_forecast
import forecast_history
import score_forecasts as score
import scoreboard_page as page

ROOT = Path(__file__).resolve().parents[1]
SOURCES = Path(__file__).with_name("scoreboard_sources.csv")
GUESSES = {"today": "Today's price", "seasonal": "Usual season", "year_ago": "Last year"}
LATE_DAYS = 2  # The limit of the COVID-19 Forecast Hub.
OVERDUE_DAYS = 45  # Days after the target month before a missing price is reported.
MIN_YEARS = 5  # Earlier years needed for the usual seasonal change.
MIN_PAST = 24  # Past changes needed before the price history can give a range.
MIN_MONTHS = 24  # Target months needed before any verdict.
BLOCK = 6  # Months resampled together, because three-month forecasts overlap.
# Day of the next month by which a price counts as published. See the guide.
RELEASE_DAY = {"dieese": 12, "conab": 28}
DIEESE = {
    **{name: name for name in dieese_forecast.COLS},
    **{english: name for name, english in dieese_forecast.ENGLISH.items()},
    "Basic basket": "Cesta",
}


# --- Prices -----------------------------------------------------------------


def shift(month, steps):
    index = int(month[:4]) * 12 + int(month[5:]) - 1 + steps
    return f"{index // 12:04}-{index % 12 + 1:02}"


def month_end(month):
    return date.fromisoformat(f"{shift(month, 1)}-01") - timedelta(days=1)


def released(month, source, seen):
    """Publication date: the estimate for the source, or the day we saw it if earlier."""
    return min(date.fromisoformat(f"{shift(month, 1)}-{RELEASE_DAY[source]:02}"), seen)


def write_atomic(path, text):
    """Replace a file in one step, so a crash cannot leave half of it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".new-")
    try:
        with open(handle, "w", encoding="utf-8", newline="") as file:
            file.write(text)
        os.chmod(name, 0o644)
        os.replace(name, path)
    except BaseException:
        os.unlink(name)
        raise


def store(path, found, source, today):
    """Add new prices and revisions to a saved series. Nothing is ever overwritten.

    `found` is {product: {month: price text}}.
    """
    path = Path(path)
    saved = score.read_prices(path) if path.exists() else {}
    rows = [
        (product, month, published.isoformat(), str(price))
        for product, months in saved.items()
        for month, versions in months.items()
        for published, price in versions
    ]
    for product, months in found.items():
        for month, text in months.items():
            price = score.number(text, f"{product}, {month}")
            versions = saved.get(product, {}).get(month)
            if versions and versions[-1][1] == price:
                continue
            published = today if versions else released(month, source, today)
            if versions and versions[-1][0] >= published:
                raise ValueError(f"{product}, {month}: two different prices on {published}")
            rows.append((product, month, published.isoformat(), str(price)))
    lines = [("product", "month", "published", "price"), *sorted(rows)]
    write_atomic(path, page.csv_text(lines))


def dieese_table(html):
    """Return {column: {month: price text}} for one downloaded page."""
    table = defaultdict(dict)
    for month, prices in dieese_forecast.parse_dieese_html(html).items():
        for name, price in prices.items():
            if price is not None:
                table[name][month] = f"{price:.2f}"
    if not table:
        raise ValueError("DIEESE sent a page without prices")
    return table


def attempt(action, tries=3, wait=5):
    """Repeat an action that uses the network, then give up with a plain error."""
    for left in range(tries - 1, -1, -1):
        try:
            return action()
        except Exception as error:  # A changed page can fail in many ways.
            if not left:
                raise ValueError(f"{error.__class__.__name__}: {error}") from error
            time.sleep(wait)


def refresh(needs, folder, today, wait=5):
    """Download the prices the forecasts need. Return the problems, one line each.

    One failed place never stops the others, and never removes prices saved before.
    """
    folder, problems = Path(folder), []
    places = sorted(place for source, place in needs if source == "dieese")
    waiting = []
    for place in places:
        path = folder / "dieese" / f"{place}.csv"
        if not path.exists() or date.fromtimestamp(path.stat().st_mtime) != date.today():
            waiting.append((place, path))
    if waiting:
        try:
            cities, products = attempt(
                lambda: dieese_forecast.list_dieese_capitals(only_pre2005=False), wait=wait
            )
        except ValueError as error:
            problems.append(f"DIEESE could not be reached ({error})")
            waiting = []
        for place, path in waiting:
            ids = [city for city, name, _ in cities if dieese_forecast.slugify(name) == place]
            if not ids:
                problems.append(f"DIEESE has no city called {place}")
                continue

            def download():
                with tempfile.TemporaryDirectory() as temporary:
                    html = dieese_forecast.fetch_city_html(
                        ids[0], products, Path(temporary) / "page.html", end=f"{today:%m%Y}"
                    )
                    return dieese_table(html.read_text(encoding="utf-8", errors="replace"))

            try:
                store(path, attempt(download, wait=wait), "dieese", today)
            except (OSError, ValueError) as error:
                problems.append(f"DIEESE prices for {place} were not updated ({error})")
    if any(source == "conab" for source, _ in needs):
        try:
            attempt(lambda: conab_prices.fetch(conab_prices.URL, folder / "conab"), wait=wait)
        except ValueError as error:
            problems.append(f"Conab prices were not updated ({error})")
    return problems


def conab_series(folder, place, products):
    copies = conab_prices.load(folder)
    ids, state = {}, None
    for _, rows in copies:
        for row in rows:
            city = row["city"].removesuffix("-" + row["uf"])  # Conab writes VITÓRIA-ES.
            if dieese_forecast.slugify(city) == place and row["product"] in products:
                ids[row["id"]], state = row["product"], row["uf"]
    prices = defaultdict(lambda: defaultdict(list))
    if ids:
        for row in conab_prices.series(copies, state, sorted(ids)):
            if row["price"]:
                seen = date.fromisoformat(row["published"])
                versions = prices[row["product"]][row["month"]]
                # Only the first version can be older than our first copy.
                day = seen if versions else released(row["month"], "conab", seen)
                versions.append((day, Decimal(row["price"])))
    return prices


def load_prices(needs, folder):
    """Return {(source, place): prices} and the problems found on the way."""
    folder, prices, problems = Path(folder), {}, []
    for (source, place), products in sorted(needs.items()):
        try:
            if source == "dieese":
                prices[source, place] = score.read_prices(folder / "dieese" / f"{place}.csv")
            elif source == "conab":
                prices[source, place] = conab_series(folder / "conab", place, products)
            elif source == "file":
                prices[source, place] = score.read_prices(place)
        except FileNotFoundError:
            problems.append(f"No saved prices for {place} ({source}). Run with --fetch")
        except (OSError, ValueError) as error:
            problems.append(f"Prices for {place} ({source}) could not be read: {error}")
    return prices, problems


# --- Forecasts --------------------------------------------------------------


@dataclass
class Entry:
    """One forecast with everything needed to judge it."""

    row: forecast_history.Row
    model: str
    source: str
    place: str
    product: str = ""  # The name used by the price source.
    state: str = "not counted"
    reason: str = ""
    notes: list = field(default_factory=list)
    f: dict = field(default_factory=dict)  # As returned by score_forecasts.match.
    jump: Decimal = Decimal(10)
    chance: Decimal | None = None
    usual_chance: Decimal | None = None
    ranges: list = field(default_factory=list)  # (level, low, high, usual low, usual high)


def read_sources(path=SOURCES):
    return [row for _, row in score.read(path, ["files", "model", "source", "place"])]


def locate(row, folder, sources):
    """Return (model, source, place, product) for one forecast, or None."""
    inside = Path(row.path).relative_to(folder)
    product = row.values.get("product", "")
    for rule in sources:
        if not fnmatch.fnmatchcase(inside.as_posix(), rule["files"]):
            continue
        place = rule["place"]
        if place == "{file}":
            place = re.sub(r"-\d{4}-\d{2}.*$", "", inside.stem)
        elif place == "{product}":
            product, _, city = product.rpartition(", ")
            place = dieese_forecast.slugify(city)
        if rule["source"] == "dieese":
            product = DIEESE.get(product, product)
        return rule["model"], rule["source"], place, product
    return None


def read_chance(values):
    """Return (threshold, chance) from a column such as prob_jump_10pct."""
    found = [
        (Decimal(match[1]), values[name])
        for name in values
        if (match := re.fullmatch(r"prob_(?:jump|rise)_(\d+)pct", name)) and values[name]
    ]
    if not found:
        return None
    if len(found) > 1:
        raise ValueError("more than one chance of a rise")
    limit, text = found[0]
    if not forecast_history.is_number(text) or not 0 <= Decimal(text) <= 1:
        raise ValueError(f"{text!r} is not a chance between 0 and 1")
    return limit, Decimal(text)


def read_ranges(values):
    """Return [(level, low, high)] from pairs of columns such as q10 and q90."""
    points = {
        int(name[1:]): score.number(text, name)
        for name, text in values.items()
        if re.fullmatch(r"q\d\d", name) and text
    }
    ordered = [points[q] for q in sorted(points)]
    if ordered != sorted(ordered):
        raise ValueError("the limits of the range are in the wrong order")
    return [(100 - 2 * q, points[q], points[100 - q]) for q in sorted(points) if q < 50 and 100 - q in points]


def seasonal(past, month, target):
    """Latest price plus the average change over the same months in earlier years."""
    changes = []
    for years in range(1, 100):
        first, last = past.get(shift(month, -12 * years)), past.get(shift(target, -12 * years))
        if first and last:
            changes.append(math.log(last / first))
    if len(changes) < MIN_YEARS:
        return None
    return past[month] * Decimal(repr(math.exp(sum(changes) / len(changes))))


def quantile(ordered, share):
    place = (len(ordered) - 1) * share
    low = int(place)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (place - low)


def past_changes(past, steps):
    return sorted(past[later] / past[m] for m in past if (later := shift(m, steps)) in past)


def interval_score(level, low, high, actual):
    """Width of the range plus a fine for a miss (Gneiting and Raftery 2007, equation 43)."""
    fine = Decimal(200) / (100 - level)
    return high - low + fine * max(low - actual, 0) + fine * max(actual - high, 0)


def read_row(values):
    """Read one original forecast with the reader of score_forecasts.py."""
    names = [name for name in ("made", "month", "product", "price", "warning") if name in values]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "forecast.csv"
        path.write_text(page.csv_text([names, [values[n] for n in names]]), encoding="utf-8")
        try:
            return score.read_forecasts(path)[0]
        except ValueError as error:
            raise ValueError(str(error).replace(str(path), "").lstrip(":, ")) from None


def judge(entry, prices):
    """Fill in the guesses, the result and the state of one forecast."""
    row = entry.row
    try:
        f = entry.f = read_row({**row.values, "product": entry.product})
    except ValueError as error:
        entry.reason = f"cannot be read: {error}"
        return
    try:
        if found := read_chance(row.values):
            entry.jump, entry.chance = found
    except ValueError as error:
        entry.notes.append(f"chance ignored: {error}")
    try:
        ranges = read_ranges(row.values)
    except ValueError as error:
        ranges = []
        entry.notes.append(f"range ignored: {error}")
    if not row.commit:
        entry.reason = "not committed yet, so its date is not proven"
        return
    made, end = f["made"], month_end(f["month"])
    if (row.committed - made).days > LATE_DAYS:
        entry.notes.append(f"committed {(row.committed - made).days} days after the date it gives")
    if made > row.committed:
        entry.notes.append("dated after its own commit, so the commit date is used")
        f["made"] = made = row.committed
    if row.clock:
        entry.notes.append("its commit claims to be older than the commit before it")
    if row.committed > end:
        entry.reason = f"first committed on {row.committed}, after the target month"
        return
    if row.landed > end:
        entry.reason = f"joined this branch on {row.landed}, after the target month"
        return
    if entry.product not in (prices or {}):
        entry.state, entry.reason = "pending", "no saved prices"
        return
    try:
        score.match([f], prices, entry.jump)
    except ValueError as error:
        entry.reason = str(error)
        return
    months = prices[entry.product]
    past = score.known(months, made)
    if not f["today"]:
        entry.reason = f"no price was known on {made}"
        return
    if score.known(months, row.committed) != past:
        entry.reason = f"new prices came out between its date ({made}) and its commit ({row.committed})"
        return
    f["seasonal"] = seasonal(past, f["today_month"], f["month"])
    steps = next(n for n in range(1, 1000) if shift(f["today_month"], n) == f["month"])
    changes = past_changes(past, steps)
    usual = len(changes) >= MIN_PAST
    if usual and entry.chance is not None:
        limit = (100 + entry.jump) / 100
        entry.usual_chance = Decimal(sum(c >= limit for c in changes)) / len(changes)
    for level, low, high in ranges:
        tail = Decimal(100 - level) / 200
        edges = [f["today"] * quantile(changes, q) for q in (tail, 1 - tail)] if usual else [None, None]
        entry.ranges.append((level, low, high, *edges))
    entry.state = "scored" if f["actual"] else "pending"


def collect(repo=ROOT, folder="forecasts", sources=None):
    """Return (history, entries, files that need another tool)."""
    files = forecast_history.history(repo, folder)
    sources = read_sources() if sources is None else sources
    entries, other = [], {}
    for path, file in files.items():
        for row in file.rows.values():
            found = locate(row, folder, sources)
            if found is None:
                other[path] = "no rule in tools/scoreboard_sources.csv says where its prices are"
            elif found[1] == "reference":
                other[path] = f"not forecasts: prices already known when {found[2]} was made"
            elif found[1] == "other":
                other[path] = f"another format, scored by {found[2]}"
            else:
                entries.append(Entry(row, *found))
    return files, entries, other


def needs_of(entries):
    needs = defaultdict(set)
    for entry in entries:
        needs[entry.source, entry.place].add(entry.product)
    return needs


# --- Statistics -------------------------------------------------------------


@dataclass
class Average:
    value: float
    low: float
    high: float
    count: int
    months: int

    @property
    def spread(self):
        """False when there are too few months to say anything about luck."""
        return self.months >= 2 * BLOCK


def widen(months):
    """How much wider the interval must be with few blocks of months.

    Resampling a handful of blocks gives intervals that are too narrow. This uses
    Student's t (series in 1/v) with one block per degree of freedom, less one.
    """
    blocks = max(months / BLOCK, 2)
    z, v = 1.959964, blocks - 1
    t = z + (z**3 + z) / (4 * v) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * v**2)
    t += (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * v**3)
    return t / z * math.sqrt(blocks / v)


def average(pairs, draws=2000, seed=0):
    """Mean of (month, value) pairs with a 95% interval from blocks of months."""
    groups = defaultdict(list)
    for month, value in pairs:
        groups[month].append(float(value))
    if not groups:
        return None
    sums = [(math.fsum(groups[m]), len(groups[m])) for m in sorted(groups)]
    n, pick = len(sums), random.Random(seed)
    block, means = min(BLOCK, n), []
    for _ in range(draws):
        total = count = drawn = 0
        while drawn < n:
            start = pick.randrange(n)
            for k in range(min(block, n - drawn)):
                a, b = sums[(start + k) % n]
                total, count = total + a, count + b
            drawn += block
        means.append(total / count)
    means.sort()
    whole = sum(b for _, b in sums)
    value = math.fsum(a for a, _ in sums) / whole
    low, high = means[int(0.025 * draws)], means[int(0.975 * draws) - 1]
    return Average(value, value - widen(n) * (value - low), value + widen(n) * (high - value), whole, n)


def coverage_verdict(level, result):
    if result.months < MIN_MONTHS:
        return "too early to say"
    if result.high < level / 100:
        return "too narrow"
    if result.low > level / 100:
        return "too wide"
    return "fits the claim"


def gain_verdict(result):
    """Judge an average gain, where above zero means better than the guess."""
    if result.months < MIN_MONTHS:
        return "too early to say"
    return "better" if result.low > 0 else "worse" if result.high < 0 else "no clear difference"


def skill(entries, own, usual):
    """Compare an average penalty with the one of the price history. 0 is a tie, 1 is perfect."""
    pairs = [(e.f["month"], own(e), usual(e)) for e in entries]
    if not pairs:
        return None
    mine = math.fsum(float(a) for _, a, _ in pairs) / len(pairs)
    theirs = math.fsum(float(b) for _, _, b in pairs) / len(pairs)
    gain = average([(month, float(b) - float(a)) for month, a, b in pairs])
    return mine, theirs, 1 - mine / theirs if theirs else None, gain


def summarize(entries):
    """Return every number the page shows for one model."""
    scored = [e for e in entries if e.state == "scored"]
    rows = [e.f for e in scored]
    result = {"entries": entries, "scored": scored, "guesses": {}, "ranges": [], "chances": []}
    for guess in GUESSES:
        found = score.errors(rows, guess)
        if found:
            gain = average(
                (r["month"], score.miss(r[guess], r["actual"]) - score.miss(r["forecast"], r["actual"]))
                for r in rows
                if r[guess]
            )
            result["guesses"][guess] = (*found, gain)
    result["warned"] = sum(r["warned"] for r in rows)
    result["jumps"] = sum(r["jump"] for r in rows)
    result["caught"] = sum(r["warned"] and r["jump"] for r in rows)
    for level in sorted({r[0] for e in scored for r in e.ranges}):
        pairs = [(e, r) for e in scored for r in e.ranges if r[0] == level]
        inside = average((e.f["month"], r[1] <= e.f["actual"] <= r[2]) for e, r in pairs)
        found = {id(e): r for e, r in pairs if r[3] is not None}
        penalty = skill(
            [e for e, r in pairs if r[3] is not None],
            lambda e: 100 * interval_score(level, *found[id(e)][1:3], e.f["actual"]) / e.f["today"],
            lambda e: 100 * interval_score(level, *found[id(e)][3:], e.f["actual"]) / e.f["today"],
        )
        result["ranges"].append((level, inside, coverage_verdict(level, inside), penalty))
    for jump in sorted({e.jump for e in scored if e.chance is not None}):
        part = [e for e in scored if e.chance is not None and e.jump == jump]
        penalty = skill(
            [e for e in part if e.usual_chance is not None],
            lambda e: (e.chance - e.f["jump"]) ** 2,
            lambda e: (e.usual_chance - e.f["jump"]) ** 2,
        )
        bins = []
        for low, high in ((0, 5), (5, 10), (10, 25), (25, 50), (50, 101)):
            inside = [e for e in part if low <= 100 * e.chance < high]
            if inside:
                said = sum(e.chance for e in inside) / len(inside)
                bins.append((low, min(high, 100), len(inside), said, sum(e.f["jump"] for e in inside)))
        result["chances"].append((jump, len(part), penalty, bins))
    return result


# --- Command line -----------------------------------------------------------


def outcomes(entries):
    """Every forecast with its guesses and result. Holds source prices, so keep it out of git."""
    names = ["file", "commit", "committed", "model", "place", "made", "month", "product", "state", "reason"]
    values = ["forecast", "today_month", "today", "seasonal", "year_ago", "actual", "warned", "jump"]
    lines = [[*names, *values, "threshold", "chance", "usual_chance", "ranges"]]
    for e in entries:
        ranges = "; ".join(f"{level}%: {low} to {high}" for level, low, high, *_ in e.ranges)
        lines.append(
            [e.row.path, e.row.commit, e.row.committed, e.model, e.place, e.row.values.get("made"),
             e.row.values.get("month"), e.row.values.get("product"), e.state, e.reason,
             *(e.f.get(name) for name in values), e.jump, e.chance, e.usual_chance, ranges]
        )
    return page.csv_text([["" if cell is None else cell for cell in line] for line in lines])


def build(repo, prices_folder, today, fetch=False, sources=None, **options):
    """Judge everything and return (markdown, html, entries, problems)."""
    files, entries, other = collect(repo, sources=sources)
    needs, problems = needs_of(entries), []
    if fetch:
        problems += refresh(needs, prices_folder, today)
    prices, missing = load_prices(needs, prices_folder)
    problems += missing
    for entry in entries:
        judge(entry, prices.get((entry.source, entry.place)))
        # A forecast that never meets a price must not wait in silence.
        if entry.state == "pending" and today > month_end(entry.f["month"]) + timedelta(days=OVERDUE_DAYS):
            entry.state, entry.reason = "not counted", f"no price found by {today}"
    models = defaultdict(list)
    for entry in entries:
        models[entry.model].append(entry)
    summaries = {name: summarize(models[name]) for name in sorted(models)}
    blocks = page.compose(files, summaries, other, problems, today, GUESSES, gain_verdict, **options)
    return page.markdown(blocks), page.html(blocks), entries, problems


def changed(files):
    return [
        row for file in files.values() for row in file.rows.values() if row.status in ("changed", "removed")
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=ROOT, type=Path, help="git repository to read")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("build", help="write docs/scoreboard.md and docs/scoreboard.html")
    command.add_argument("--fetch", action="store_true", help="download the latest prices first")
    command.add_argument("--prices", default=ROOT / "prices/scoreboard", type=Path)
    command.add_argument("--out", default=ROOT / "docs/scoreboard", type=Path, help="path without extension")
    command.add_argument("--outcomes", type=Path, help="save every forecast and its result to this CSV")
    command.add_argument("--today", type=date.fromisoformat, help="date on the page, if not today (UTC)")
    commands.add_parser("check", help="fail if any committed forecast was changed or removed")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        if args.command == "check":
            files = forecast_history.history(args.repo)
            rows = [row for file in files.values() for row in file.rows.values()]
            bad = changed(files)
            for row in bad:
                print(f"{row.status.upper()} {row.path}: {page.describe(row)} (first commit {row.commit[:7]})")
            sources = read_sources()
            known = sum((locate(row, "forecasts", sources) or ("", ""))[1] == "reference" for row in rows)
            extra = f" and {known} known prices kept beside them" if known else ""
            print(f"{len(rows) - known} forecasts{extra} checked. {len(bad)} changed or removed.")
            return 1 if bad else 0
        today = args.today or datetime.now(timezone.utc).date()
        text, web, entries, problems = build(args.repo, args.prices, today, args.fetch)
        for problem in problems:
            print(f"warning: {problem}", file=sys.stderr)
        write_atomic(args.out.with_suffix(".md"), text)
        write_atomic(args.out.with_suffix(".html"), web)
        if args.outcomes:
            write_atomic(args.outcomes, outcomes(entries))
        states = [entry.state for entry in entries]
        print(", ".join(f"{states.count(s)} {s}" for s in ("scored", "pending", "not counted")))
        return 0
    except (OSError, ValueError) as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    raise SystemExit(main())

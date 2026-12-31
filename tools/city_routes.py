"""Does a price rise in one Brazilian capital warn shoppers in another?

Forecasts next month's price of five foods in 16 capitals, with and without the
last price change of one other capital. Prices: DIEESE monthly averages.
Needs numpy; the v2 command also needs requirements-v2.txt. See docs/city-routes.md.
"""

import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dieese_forecast as dieese

FOODS = dieese.MAIN
ALL_FOODS = [food for food in dieese.COLS if food not in ("Cesta", "Batata")]  # no total; potato is not in every basket
FIRST_TEST_YEAR = 2015
LAST_MONTH = "112026"  # later months would change the results
FALSE_ALARMS = 0.05
BLOCK = 6  # months drawn together
LAST_YEAR, TODAY = "Same month last year", "Today's price"  # guesses that give no warnings


def fetch(folder):
    """Save one DIEESE page per capital, with a pause between requests."""
    cities, products = dieese.list_dieese_capitals()
    for number, name, _ in cities:
        page = Path(folder) / f"{dieese.slugify(name)}.html"
        dieese.fetch_city_html(number, products, page, end=LAST_MONTH)
        print("saved", name)
        time.sleep(3)


def load(folder, foods=FOODS):
    """Return city names, months and log prices in an array [city, food, month]."""
    pages = sorted(Path(folder).glob("*.html"))
    if len(pages) < 3:
        raise SystemExit(f"Need the pages of at least 3 capitals in {folder}. Run fetch first.")
    tables = [dieese.parse_dieese_html(p.read_text(encoding="utf-8", errors="replace")) for p in pages]
    last = max(max(t) for t in tables)
    months = [f"{y}-{m:02d}" for y in range(2005, int(last[:4]) + 1) for m in range(1, 13)]
    months = months[: months.index(last) + 1]
    prices = np.full((len(pages), len(foods), len(months)), np.nan)
    for c, table in enumerate(tables):
        for f, food in enumerate(foods):
            for m, month in enumerate(months):
                price = table.get(month, {}).get(food)
                if price:
                    prices[c, f, m] = np.log(price)
    return [p.stem for p in pages], months, prices


def others_mean(values):
    """Mean over the other cities, leaving out each city's own value."""
    known = ~np.isnan(values)
    filled = np.where(known, values, 0)
    count = known.sum(axis=0) - known
    return (filled.sum(axis=0) - filled) / np.where(count == 0, np.nan, count)


def later(values, months):
    """The same values, moved to `months` later (earlier if negative)."""
    out = np.full_like(values, np.nan)
    size = values.shape[2]
    if months >= 0:
        out[:, :, months:] = values[:, :, : size - months]
    else:
        out[:, :, :months] = values[:, :, -months:]
    return out


class Panel:
    """Prices, their changes and the change to forecast, `ahead` months later."""

    def __init__(self, prices, months, ahead=1):
        self.prices, self.ahead = prices, ahead
        self.change = prices - later(prices, 1)
        self.national = others_mean(self.change)
        self.gap = prices - others_mean(prices)
        self.own_move = self.change - self.national
        self.target = later(prices, -ahead) - prices
        self.year_ago = later(prices, 12 - ahead) - prices
        years = [int(month[:4]) for month in months]
        self.year = np.array(years[ahead:] + [9999] * ahead)  # year of the month forecast

    def inputs(self, city, food, leaders=(), pieces=4):
        """Constant, then the first `pieces` of: the city's last change, the one before, the last
        change in the other capitals, the distance from their price. Then each leader's last change,
        net of the average of the others when that average is one of the pieces.
        """
        own = self.change[city, food]
        table = [own, np.r_[np.nan, own[:-1]], self.national[city, food], self.gap[city, food]][:pieces]
        signal = self.own_move if pieces > 2 else self.change
        return np.column_stack([np.ones(len(own))] + table + [signal[leader, food] for leader in leaders])

    def known_before(self, year):
        """Forecasts whose outcome was public when the first forecast for `year` was made."""
        return np.arange(len(self.year)) <= np.flatnonzero(self.year == year)[0] - self.ahead

    def forecast(self, city, food, leaders=(), pieces=4):
        """Forecast each test month. Every January the weights are fitted again, only with the past."""
        x, y = self.inputs(city, food, leaders, pieces), self.target[city, food]
        ready = ~np.isnan(x).any(axis=1) & ~np.isnan(y)
        out = np.full(len(y), np.nan)
        for year in range(FIRST_TEST_YEAR, self.year[self.year < 9999].max() + 1):
            now, past = ready & (self.year == year), ready & self.known_before(year)
            out[now] = x[now] @ fit(x[past], y[past])
        return out

    def forecasts(self, leaders=None, pieces=4):
        cities, foods, _ = self.prices.shape
        return np.array(
            [
                [self.forecast(c, f, () if leaders is None else leaders[c][f], pieces) for f in range(foods)]
                for c in range(cities)
            ]
        )


def fit(x, y):
    return np.linalg.lstsq(x, y, rcond=None)[0]


def error_by_year(x, y, years):
    """Average miss when each year is forecast with the weights of the other years."""
    total = 0
    for year in np.unique(years):
        out = years == year
        total += np.abs(y[out] - x[out] @ fit(x[~out], y[~out])).sum()
    return total / len(y)


def past_gains(panel, pieces=4):
    """How much each other capital lowered the average miss before the test years: [city, food, other]."""
    cities, foods, _ = panel.prices.shape
    gains = np.full((cities, foods, cities), -np.inf)
    for f in range(foods):
        use_month = ~np.isnan(panel.own_move[:, f]).any(axis=0) & panel.known_before(FIRST_TEST_YEAR)
        for c in range(cities):
            y = panel.target[c, f]
            use = use_month & ~np.isnan(panel.inputs(c, f, (), pieces)).any(axis=1) & ~np.isnan(y)

            def error(leaders):
                return error_by_year(panel.inputs(c, f, leaders, pieces)[use], y[use], panel.year[use])

            alone = error(())
            for other in range(cities):
                if other != c:
                    gains[c, f, other] = alone - error([other])
    return gains


def best(gains, count=1):
    """The capitals with the best record, best first."""
    return np.argsort(-gains, axis=2, kind="stable")[:, :, :count]


def interval(values, draws=2000, seed=13):
    """90% range of the mean, drawing blocks of months with all cities together."""
    dice = np.random.default_rng(seed)
    known = ~np.isnan(values)
    months = known.any(axis=(0, 1))
    sums, counts = np.nansum(values, axis=(0, 1))[months], known.sum(axis=(0, 1))[months]
    size, means = len(sums), []
    for _ in range(draws):
        starts = dice.integers(0, size, -(-size // BLOCK))
        pick = ((starts[:, None] + np.arange(BLOCK)) % size).ravel()[:size]
        means.append(sums[pick].sum() / counts[pick].sum())
    return np.percentile(means, [5, 95])


class Jumps:
    """Rises of 10% or more in the test months, and how many a forecast warned about."""

    def __init__(self, panel, test):
        self.test = test
        self.all = test & (np.round(np.exp(panel.target), 6) >= 1.10)
        self.shocks = shocks(self.all)
        # In the first month of a shock, first jump here after one elsewhere, already jumped here
        self.first, self.spread, self.again = np.zeros((3, *test.shape), bool)
        for food, run in self.shocks:
            jump = self.all[:, food, run]
            so_far = jump.cumsum(axis=1)
            self.first[:, food, run[:1]] = jump[:, :1]
            self.spread[:, food, run[1:]] = (jump & (so_far == 1))[:, 1:]
            self.again[:, food, run] = jump & (so_far > 1)

    def warned(self, score):
        """Warn on the highest scores, with a false alarm in 5% of the months without a jump."""
        return self.test & (score > np.nanquantile(score[self.test & ~self.all], 1 - FALSE_ALARMS))

    def caught(self, score):
        """Right warnings: all, the three kinds of jump, and shocks with at least one."""
        hit = self.warned(score) & self.all
        kinds = [(hit & kind).sum() for kind in (self.first, self.spread, self.again)]
        return hit.sum(), *kinds, sum(hit[:, food, run].any() for food, run in self.shocks)


def shocks(jump):
    """Group jumps of one food in consecutive months, in any city, into one shock."""
    groups = []
    for food in range(jump.shape[1]):
        months = np.flatnonzero(jump[:, food].any(axis=0))
        groups += [(food, run) for run in np.split(months, np.flatnonzero(np.diff(months) > 1) + 1) if len(run)]
    return groups


def points(value):
    return f"{100 * value:+.3f}"


def compare(panel, rows):
    """Print one line per forecast, each compared with the line above it."""
    test = ~np.isnan(panel.target)
    for label, forecast in rows:
        if label != LAST_YEAR:  # a few of these prices are missing
            test = test & ~np.isnan(forecast)
    jumps = Jumps(panel, test)
    alarms = (jumps.warned(rows[-1][1]) & ~jumps.all).sum()
    print(f"{test.sum()} forecasts, {panel.ahead} month(s) ahead. {alarms} false alarms for each one that warns\n")
    print(
        f"| Forecast | Average miss | Gain on the line above | 90% range | Jumps caught, of {jumps.all.sum()} "
        f"| First month of a shock, of {jumps.first.sum()} | Jumped elsewhere, not yet here, of {jumps.spread.sum()} "
        f"| Already jumped here, of {jumps.again.sum()} | Shocks caught, of {len(jumps.shocks)} |"
    )
    print("| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |")
    before = None
    for label, forecast in rows:
        miss = np.where(test, np.abs(forecast - panel.target), np.nan)
        cells = [label, f"{100 * np.nanmean(miss):.2f}%"] + [""] * 7
        if before is not None:
            low, high = interval(before - miss)
            cells[2:4] = points(np.nanmean(before - miss)), f"{points(low)} to {points(high)}"
        if label not in (LAST_YEAR, TODAY):
            cells[4:] = map(str, jumps.caught(forecast))
        print("| " + " | ".join(cells) + " |")
        before = miss
    return test


def report(folder, ahead=1, count=1, foods=FOODS, draws=500):
    """The planned test."""
    names, months, prices = load(folder, foods)
    panel = Panel(prices, months, ahead)
    record = past_gains(panel)
    leaders = best(record, count)
    own, average = panel.forecasts(pieces=2), panel.forecasts(pieces=3)
    alone, helped = panel.forecasts(), panel.forecasts(leaders)
    test = compare(
        panel,
        [
            (LAST_YEAR, panel.year_ago),
            (TODAY, np.zeros_like(prices)),
            ("The city's own last two changes", own),
            (f"+ the average change in the other {len(names) - 1} capitals", average),
            ("+ the distance from their average price", alone),
            ("+ the capital with the best record" if count == 1 else f"+ the {count} capitals with the best records", helped),
        ],
    )
    jumps = Jumps(panel, test)
    new = jumps.spread & jumps.warned(average) & ~jumps.warned(own)
    rising = (jumps.spread & (panel.change >= np.log(1.02))).sum()
    print(f"\nJumped elsewhere, not yet here: {rising} of {jumps.spread.sum()} had risen 2% or more in the last month")
    print(f"The {new.sum()} caught only with the average are in {sum(new[:, f, run].any() for f, run in jumps.shocks)} shocks")
    share = zip(foods, jumps.all.sum(axis=(0, 2)) / test.sum(axis=(0, 2)))
    print("Months followed by a jump: " + ", ".join(f"{dieese.ENGLISH.get(f, f)} {s:.0%}" for f, s in share))
    gain = np.abs(alone - panel.target) - np.abs(helped - panel.target)
    early, late = by_period(np.where(test, gain, np.nan), panel.year)
    print(
        f"\nRoutes that helped from 2015 to 2020: {(early > 0).sum()} of {early.size}. From 2021: {(late > 0).sum()}. "
        f"In both: {((early > 0) & (late > 0)).sum()}, against {(early > 0).sum() * (late > 0).mean():.0f} by chance"
    )
    print("\n| Strongest routes, 2005 to 2014 | Gain then | 2015 to 2020 | 2021 on |\n| --- | ---: | ---: | ---: |")
    for spot in np.argsort(-record.max(axis=2), axis=None)[:5]:
        c, f = np.unravel_index(spot, early.shape)
        route = f"{dieese.ENGLISH.get(foods[f], foods[f])}, {names[leaders[c, f, 0]]} to {names[c]}"
        print(f"| {route} | {points(record[c, f].max())} | {points(early[c, f])} | {points(late[c, f])} |")
    if count == 1:
        share = beats_random(route_gains(panel, alone, test), leaders)
        print(f"\nThe chosen capitals beat {100 * share:.0f}% of {draws} random choices")


def by_period(gain, year):
    """Average gain of each city and food up to 2020, and after."""
    return [np.nanmean(np.where(when, gain, np.nan), axis=2) for when in (year <= 2020, year > 2020)]


def route_gains(panel, alone, test):
    """How much each other capital lowered the sum of misses in the test months: [city, food, other]."""
    cities, foods, _ = panel.prices.shape
    total = np.full((cities, foods, cities), np.nan)
    for c in range(cities):
        for f in range(foods):
            for other in range(cities):
                if other != c:
                    y, on = panel.target[c, f], test[c, f]
                    gain = np.abs(alone[c, f] - y) - np.abs(panel.forecast(c, f, [other]) - y)
                    total[c, f, other] = np.nansum(gain[on])
    return total


def random_leaders(cities, foods, dice):
    """Any other capital, for each city and food: [city, food, 1]."""
    return ((np.arange(cities)[:, None] + dice.integers(1, cities, (cities, foods))) % cities)[:, :, None]


def beats_random(gains, leaders, draws=500, seed=13):
    """Share of random choices of the other capital that gain less than the chosen ones."""
    dice = np.random.default_rng(seed)
    chosen = np.take_along_axis(gains, leaders, axis=2).sum()
    drawn = [
        np.take_along_axis(gains, random_leaders(*gains.shape[:2], dice), axis=2).sum() for _ in range(draws)
    ]
    return np.mean(np.array(drawn) < chosen)


def one_per_food(gains):
    """The capital with the best record for each food, used for every city but itself."""
    cities, foods, _ = gains.shape
    leader = np.where(np.isfinite(gains), gains, 0).sum(axis=0).argmax(axis=1)
    return leader, [[[] if c == leader[f] else [leader[f]] for f in range(foods)] for c in range(cities)]


def check(folder, seed=5):
    """Attempts to break the result, all added after seeing it."""
    names, months, prices = load(folder)
    panel = Panel(prices, months)
    cities, foods, _ = prices.shape
    dice = np.random.default_rng(seed)

    print("One capital per food, the same for every city\n")
    leader, same = one_per_food(past_gains(panel))
    compare(panel, [("Local forecast", panel.forecasts()), ("+ one capital per food", panel.forecasts(same))])
    print("\n" + ", ".join(f"{dieese.ENGLISH[food]}: {names[leader[f]]}" for f, food in enumerate(FOODS)))

    print("\nOne capital when the forecast does not know the average of the others\n")
    own = panel.forecasts(pieces=2)
    test = compare(
        panel, [("The city's own last two changes", own), ("+ one capital", panel.forecasts(best(past_gains(panel, 2)), 2))]
    )
    jumps = Jumps(panel, test)
    drawn = [jumps.caught(panel.forecasts(random_leaders(cities, foods, dice), 2))[0] for _ in range(20)]
    print(f"\nA random capital: {np.mean(drawn):.0f} jumps caught, average of 20 draws")

    print("\nRoutes planted in the real prices: a city repeats part of another's own move a month later\n")
    print("| Routes planted | Part repeated | Right capital found | Gain, all routes | 90% range |")
    print("| ---: | ---: | ---: | ---: | --- |")
    for number in (cities * foods // 10, cities * foods // 4, cities * foods):
        for strength in (0.3, 0.5):
            panel = Panel(prices, months)
            planted = random_leaders(cities, foods, dice)[:, :, 0]
            on = np.zeros(cities * foods, bool)
            on[dice.permutation(cities * foods)[:number]] = True
            for c, f in zip(*np.nonzero(on.reshape(cities, foods))):
                panel.target[c, f] += strength * np.nan_to_num(panel.own_move[planted[c, f], f])
            leaders = best(past_gains(panel))
            gain = np.abs(panel.forecasts() - panel.target) - np.abs(panel.forecasts(leaders) - panel.target)
            low, high = interval(gain)
            found = ((leaders[:, :, 0] == planted) & on.reshape(cities, foods)).sum()
            print(f"| {number} | {strength:.0%} | {found} | {points(np.nanmean(gain))} | {points(low)} to {points(high)} |")


def past_v2(folder, upstream, names, months, prices):
    """What v2 would have forecast: log changes and jump probabilities, [city, food, month made].

    Slow: some minutes a capital. Each one is saved next to its page, so a stopped run continues.
    """
    change, chance = np.full_like(prices, np.nan), np.full_like(prices, np.nan)
    foods = [dieese.ENGLISH[food] for food in FOODS]
    for c, name in enumerate(names):
        saved = Path(folder) / f"{name}-v2.csv"
        if not saved.exists():
            rows = dieese.backtest_city_v2(Path(folder) / f"{name}.html", upstream, first="2009-01")
            with open(saved, "w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, ("made", "product", "forecast", "prob"), extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
        with open(saved, encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                f, m = foods.index(row["product"]), months.index(row["made"])
                change[c, f, m] = np.log(float(row["forecast"])) - prices[c, f, m]
                chance[c, f, m] = float(row["prob"] or "nan")
    return change, chance


def correct(forecast, panel, signal):
    """Add a + b * signal to each forecast. One a and b per food, from outcomes known when it was made."""
    out = np.full_like(forecast, np.nan)
    left = panel.target - forecast
    for f in range(forecast.shape[1]):
        for m in range(forecast.shape[2]):
            past = slice(0, max(0, m - panel.ahead + 1))
            x, y = signal[:, f, past], left[:, f, past]
            use = ~np.isnan(x) & ~np.isnan(y)
            if use.sum() >= 200:
                b, a = np.polyfit(x[use], y[use], 1)
                out[:, f, m] = forecast[:, f, m] + a + b * signal[:, f, m]
    return out


def report_v2(folder, upstream):
    """Does the project's own forecast get better with the last change in the other capitals?"""
    names, months, prices = load(folder)
    panel = Panel(prices, months, ahead=3)
    v2, chance = past_v2(folder, upstream, names, months, prices)
    helped, old_news = correct(v2, panel, panel.national), correct(v2, panel, later(panel.national, 12))
    test = (panel.year >= FIRST_TEST_YEAR) & ~np.isnan(panel.target + helped + old_news)
    print(f"{test.sum()} forecasts, 3 months ahead\n")
    print("| Months forecast | v2 | v2 corrected | Gain | 90% range |\n| --- | ---: | ---: | ---: | --- |")
    for label, forecast, when in (
        ("2015 on", helped, panel.year > 0),
        ("2015 to 2020", helped, panel.year <= 2020),
        ("2021 on", helped, panel.year > 2020),
        ("Check: the change of 12 months before", old_news, panel.year > 0),
    ):
        before, after = (
            np.where(test & when, np.abs(np.exp(x - panel.target) - 1), np.nan) for x in (v2, forecast)
        )
        low, high = interval(before - after)
        print(
            f"| {label} | {100 * np.nanmean(before):.2f}% | {100 * np.nanmean(after):.2f}% "
            f"| {points(np.nanmean(before - after))} | {points(low)} to {points(high)} |"
        )
    print("\n| Right warnings, same false alarms | Jumps | Caught | Shocks | Caught |\n| --- | ---: | ---: | ---: | ---: |")
    for label, when, scores in (
        ("2015 on", test, (("v2", v2), ("v2 corrected", helped))),
        ("2017 on", test & ~np.isnan(chance), (("v2's own chance of a jump", chance), ("v2", v2), ("v2 corrected", helped))),
    ):
        jumps = Jumps(panel, when)
        for name, score in scores:
            caught = jumps.caught(score)
            print(f"| {name}, {label} | {jumps.all.sum()} | {caught[0]} | {len(jumps.shocks)} | {caught[-1]} |")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("fetch", "report", "check", "v2"))
    parser.add_argument("--data", default="prices/dieese-capitals", help="folder of the DIEESE pages")
    parser.add_argument("--ahead", type=int, default=1, help="months ahead, for report (default: 1)")
    parser.add_argument("--capitals", type=int, default=1, help="how many other capitals to use, for report (default: 1)")
    parser.add_argument("--all-foods", action="store_true", help="12 foods, not five, for report")
    parser.add_argument("--upstream", default="prices/dieese-v2", help="farm, wholesale and World Bank files, for v2")
    args = parser.parse_args(argv)
    if args.command == "fetch":
        fetch(args.data)
    elif args.command == "check":
        check(args.data)
    elif args.command == "v2":
        report_v2(args.data, args.upstream)
    else:
        report(args.data, args.ahead, args.capitals, ALL_FOODS if args.all_foods else FOODS)


if __name__ == "__main__":
    main()

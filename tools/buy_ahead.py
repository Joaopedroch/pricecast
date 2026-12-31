"""Replay a household that buys a staple ahead when a price warning comes, and count what it saves.

It reads the past forecasts of tools/dieese_forecast.py (backtest --out), or the two files that
tools/score_forecasts.py reads. Warnings, jumps and false alarms are the ones that tool counts.
Standard library only. See docs/rice-alerts.md for the rules.
"""

import argparse
import csv
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import mode

sys.path.insert(0, str(Path(__file__).parent))
from score_forecasts import known, match, number, read_forecasts, read_prices

LATE = 1  # months between the month of the warning and the late purchase
NEAREST = 6  # the luck test never moves the warnings by fewer months than this
QUIET = 3  # months without a warning that close a group of warnings
RULES = {
    "warned": "After a warning",
    "drop": "After a price drop",
    "rise": "After a price rise",
    "always": "Always ahead",
    "hindsight": "Perfect foresight",
}


def shift(month, months):
    """Return the month that comes a number of months later: 2016-11, 2 -> 2017-01."""
    index = int(month[:4]) * 12 + int(month[5:]) - 1 + months
    return f"{index // 12:04}-{index % 12 + 1:02}"


def distance(first, last):
    return (int(last[:4]) - int(first[:4])) * 12 + int(last[5:]) - int(first[5:])


def read_backtest(path, product, chance):
    """Turn a v2 backtest file into the scorer's prices and forecasts for one product.

    The file has no publication dates. A price counts as published on the 10th of the next month,
    and the forecast as made the day after.
    """
    prices, forecasts = {}, []
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["product"] != product:
                continue
            for month, price in ((row["made"], row["today"]), (row["target"], row["actual"])):
                if prices.setdefault(month, price) != price:
                    raise ValueError(f"{path}: two prices for {product} in {month}")
            if row["prob"]:
                made = date.fromisoformat(shift(row["made"], 1) + "-11")
                warning = "yes" if Decimal(row["prob"]) * 100 >= chance else "no"
                forecasts.append(
                    {
                        "made": made,
                        "month": row["target"],
                        "product": product,
                        "forecast": number(row["forecast"], path),
                        "warning": warning,
                    }
                )
    if not forecasts:
        raise ValueError(f"{path}: no past forecasts with a chance for {product!r}")
    published = {
        month: [(date.fromisoformat(shift(month, 1) + "-10"), number(price, path))]
        for month, price in prices.items()
    }
    return {product: published}, forecasts


def chances(prices, forecasts, product, jump):
    """List every scheduled purchase, with the month it could move to and what each rule says."""
    months = prices.get(product, {})
    rows = [f for f in forecasts if f["product"] == product]
    if not rows:
        raise ValueError(f"No forecasts for {product!r}")
    rows = {f["month"]: f for f in match(rows, prices, jump)}
    paid = {month: versions[0][1] for month, versions in months.items()}
    done = [month for month in rows if month in paid]
    if not done:
        raise ValueError(f"No forecast for {product!r} has a published result yet")
    first, last = min(rows), max(done)
    ahead = mode(distance(f"{f['made']:%Y-%m}", month) for month, f in rows.items())
    output = []
    for step in range(distance(first, last) + 1):
        due = shift(first, step)
        row = rows.get(due)
        chance = {"due": due, "price": paid.get(due), "buy": shift(due, -ahead), "always": True}
        chance |= {"jump": None, "warned": False, "drop": False, "rise": False}
        if row and row["today"]:
            before = known(months, row["made"]).get(shift(row["today_month"], -1))
            chance |= {
                "buy": f"{row['made']:%Y-%m}",
                "jump": row["jump"],
                "warned": row["warned"],
                "drop": before is not None and row["today"] < before,
                "rise": before is not None and row["today"] > before,
            }
        output.append(chance)
    return output, paid


def replay(plan, paid, follow, packs, late=0, limit=None):
    """Move each purchase that `follow` picks. Return the moved purchases and the most cash tied up."""
    moved, most = [], Decimal(0)
    for place, chance in enumerate(plan):
        buy = shift(chance["buy"], late)
        cost = paid.get(buy)
        if not chance["price"] or not cost or distance(buy, chance["due"]) < 1:
            continue
        gain = (chance["price"] - cost) * packs
        if not follow(place, gain):
            continue
        waiting = [m for m in moved if m["due"] > buy]
        if limit is not None and len(waiting) >= limit:
            continue
        moved.append(chance | {"buy": buy, "cost": cost * packs, "saved": gain})
        most = max(most, sum(m["cost"] for m in waiting) + cost * packs)
    return moved, most


def by(plan, rule):
    """Return the test that `replay` uses for one of the RULES."""
    if rule == "hindsight":
        return lambda place, gain: gain > 0
    return lambda place, gain: plan[place][rule]


def total(moved, name="saved"):
    return sum((m[name] for m in moved), Decimal(0))


def each(moved):
    return total(moved) / len(moved) if moved else Decimal(0)


def shifted(plan, paid, packs):
    """Savings when the whole calendar of warnings is moved in time, one value per move."""
    size = len(plan)
    return [
        total(
            replay(plan, paid, lambda place, gain: plan[(place - lag) % size]["warned"], packs)[0]
        )
        for lag in range(NEAREST, size - NEAREST + 1)
    ]


def luck(real, moves):
    """Say how often the same calendar of warnings, moved in time, saved at least as much."""
    if not moves:
        return "too few months to move them."
    equal = sum(m >= real for m in moves)
    chance = Decimal(1 + equal) / (1 + len(moves))
    return f"{equal} of {len(moves)} moves saved as much (p = {chance:.3f})."


def groups(plan):
    """Count groups of warnings. Three months in a row without one close a group."""
    due = [c["due"] for c in plan if c["warned"]]
    return bool(due) + sum(distance(a, b) > QUIET for a, b in zip(due, due[1:]))


def money(value):
    return f"{round(value, 2) + 0:.2f}"


def share(part, whole):
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def report(plan, paid, packs, unit):
    bill = sum(c["price"] for c in plan if c["price"]) * packs
    years = Decimal(len(plan)) / 12
    prompt = {rule: replay(plan, paid, by(plan, rule), packs) for rule in RULES}
    late = {rule: replay(plan, paid, by(plan, rule), packs, LATE) for rule in RULES}
    lines = [
        f"Purchases due from {plan[0]['due']} to {plan[-1]['due']}: {len(plan)}, "
        f"{packs.normalize():f} {unit} each. Bill on schedule: {money(bill)}.",
        "",
        "| Rule | Purchases moved | Saved | Saved per year | Share of the bill | Per purchase moved"
        " | Saved if a month late | Most cash tied up |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for rule, title in RULES.items():
        moved, most = prompt[rule]
        cells = [len(moved), money(total(moved)), money(total(moved) / years)]
        cells += [share(total(moved), bill), money(each(moved)), money(total(late[rule][0]))]
        lines.append(f"| {title} | {' | '.join(map(str, cells))} | {money(most)} |")
    moved = prompt["warned"][0]
    false = [m for m in moved if m["jump"] is False]
    lost = [m for m in moved if m["saved"] < 0]
    unused = sum(c["warned"] for c in plan) - len(moved)
    lines += [
        "",
        "| Warnings followed | Number | Saved | Saved if a month late |",
        "| --- | ---: | ---: | ---: |",
    ]
    slow = {m["due"]: m["saved"] for m in late["warned"][0]}
    for title, part in (
        ("Right, the jump came", [m for m in moved if m["jump"]]),
        ("False alarms", false),
        ("False alarms that lost money", [m for m in false if m["saved"] < 0]),
        ("All that lost money", lost),
        ("All", moved),
    ):
        after = sum((slow.get(m["due"], Decimal(0)) for m in part), Decimal(0))
        lines.append(f"| {title} | {len(part)} | {money(total(part))} | {money(after)} |")
    lines += [
        "",
        f"Separate groups of warnings: {groups(plan)}. Warnings not followed for lack of a price: {unused}.",
        "",
        "| Year | Bill | Warnings followed | Saved | Saved if a month late |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    annual = defaultdict(Decimal)
    for year in sorted({c["due"][:4] for c in plan}):
        part = [m for m in moved if m["due"][:4] == year]
        annual[year] = total(part)
        after = sum((slow.get(m["due"], Decimal(0)) for m in part), Decimal(0))
        spent = sum(c["price"] for c in plan if c["price"] and c["due"][:4] == year) * packs
        lines.append(f"| {year} | {money(spent)} | {len(part)} | {money(annual[year])} | {money(after)} |")
    worst, best = min(annual, key=annual.get), max(annual, key=annual.get)
    lines += [
        "",
        f"Worst year: {worst} ({money(annual[worst])}). "
        f"Without the best year ({best}): {money(total(moved) - annual[best])}.",
        "",
        "| Purchases ahead at most | Warnings followed | Saved | Most cash tied up |",
        "| --- | ---: | ---: | ---: |",
    ]
    for limit in (0, 1, 2):
        part, most = replay(plan, paid, by(plan, "warned"), packs, limit=limit)
        lines.append(f"| {limit} | {len(part)} | {money(total(part))} | {money(most)} |")
    advanced = total(moved, "cost")
    moves = shifted(plan, paid, packs)
    lines += [
        "",
        f"Saved per 100 paid ahead: {money(100 * total(moved) / advanced) if advanced else 'n/a'}.",
        f"Warnings moved in time: {luck(total(moved), moves)}",
    ]
    return "\n".join(lines)


def compare(places, packs):
    """One row per place, then the average, with the warnings of all places moved together."""
    lines = [
        "| Place | Warnings followed | Groups | Saved | Saved if a month late | Share of the bill"
        " | Worst year | Per purchase moved | Always ahead, saved | Per purchase moved"
        " | After a drop, saved | Per purchase moved | After a rise, moved | Saved"
        " | Saved if a month late | Per purchase moved |",
        "| --- |" + " ---: |" * 15,
    ]
    sums, moves = defaultdict(Decimal), None
    for name, (plan, paid) in places.items():
        moved = {rule: replay(plan, paid, by(plan, rule), packs)[0] for rule in RULES}
        late, late_rise = (
            replay(plan, paid, by(plan, rule), packs, LATE)[0] for rule in ("warned", "rise")
        )
        annual = [
            total([m for m in moved["warned"] if m["due"][:4] == year])
            for year in {c["due"][:4] for c in plan}
        ]
        row = {
            "moved": Decimal(len(moved["warned"])),
            "groups": Decimal(groups(plan)),
            "saved": total(moved["warned"]),
            "late": total(late),
            "bill": sum(c["price"] for c in plan if c["price"]) * packs,
            "worst": min(annual),
            "each": each(moved["warned"]),
            "always": total(moved["always"]),
            "each always": each(moved["always"]),
            "drop": total(moved["drop"]),
            "each drop": each(moved["drop"]),
            "moved rise": Decimal(len(moved["rise"])),
            "rise": total(moved["rise"]),
            "late rise": total(late_rise),
            "each rise": each(moved["rise"]),
        }
        for key, value in row.items():
            sums[key] += value
        lines.append(place(name, row))
        own = shifted(plan, paid, packs)
        moves = own if moves is None else [a + b for a, b in zip(moves, own, strict=True)]
    lines.append(place("Average", {key: value / len(places) for key, value in sums.items()}))
    lines += [
        "",
        f"Warnings of all places moved in time together: {luck(sums['saved'], moves)}",
    ]
    return "\n".join(lines)


def place(name, row):
    count = lambda value: f"{value:.1f}".removesuffix(".0")
    cells = [count(row["moved"]), count(row["groups"]), money(row["saved"]), money(row["late"])]
    cells += [share(row["saved"], row["bill"])]
    names = ("worst", "each", "always", "each always", "drop", "each drop")
    cells += [money(row[name]) for name in names]
    cells += [count(row["moved rise"]), *(money(row[name]) for name in ("rise", "late rise", "each rise"))]
    return f"| {name} | {' | '.join(cells)} |"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help="v2 backtest files, one per city (see --scorer)")
    parser.add_argument(
        "--scorer", action="store_true", help="read prices.csv and forecasts.csv of score_forecasts.py"
    )
    parser.add_argument("--product", default="Rice")
    parser.add_argument("--quantity", default="5", help="bought every month, in the unit of the prices")
    parser.add_argument("--unit", default="kg")
    parser.add_argument("--chance", default="25", help="v2 warns from this chance of a jump, in percent")
    parser.add_argument("--jump", default="10", help="rise in percent that counts as a jump")
    args = parser.parse_args(argv)
    try:
        packs = number(args.quantity, "--quantity")
        chance, jump = number(args.chance, "--chance"), number(args.jump, "--jump")
        places = {}
        if args.scorer:
            if len(args.files) != 2:
                raise ValueError("--scorer needs two files: prices and forecasts")
            data = read_prices(args.files[0]), read_forecasts(args.files[1])
            places[args.files[1]] = chances(*data, args.product, jump)
        else:
            for path in args.files:
                data = read_backtest(path, args.product, chance)
                places[Path(path).stem] = chances(*data, args.product, jump)
        sys.stdout.reconfigure(encoding="utf-8")
        if len(places) == 1:
            print(report(*next(iter(places.values())), packs, args.unit))
        else:
            print(compare(places, packs))
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    main()

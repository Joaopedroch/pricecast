"""Test the scoreboard on the past, and by cheating on purpose.

`drill` tampers with invented forecasts in temporary git repositories and lists what the
scoreboard noticed. `run` writes backdated forecasts from public DIEESE prices and scores
them with the same code as the real ones. `power` measures how often the verdicts are
wrong. Nothing here is a real forecast. See docs/scoreboard-guide.md.
"""

import argparse
import csv
import math
import os
import random
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from statistics import NormalDist

import forecast_history
import score_forecasts as score
import scoreboard as board
import scoreboard_page as page

FIRST = "2015-01"  # First target month of the published v2 test.


class Repo:
    """A throwaway git repository where we choose the date of each commit."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self.day = "2026-12-01"
        self.git("init", "-q", "-b", "main")

    def git(self, *args, day=None):
        stamp = f"{day or self.day}T12:00:00+0000"
        env = {
            # A file that does not exist, so personal git settings cannot change the replay.
            **os.environ, "GIT_CONFIG_GLOBAL": str(self.folder / ".git" / "no-settings"), "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Replay", "GIT_AUTHOR_EMAIL": "replay@example.org",
            "GIT_COMMITTER_NAME": "Replay", "GIT_COMMITTER_EMAIL": "replay@example.org",
            "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp,
        }
        command = ["git", "-C", str(self.folder), "-c", "core.autocrlf=false", *args]
        return subprocess.run(command, check=True, capture_output=True, env=env).stdout.decode()

    def path(self, name):
        path = self.folder / "forecasts" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def write(self, name, text):
        self.path(name).write_bytes(text.encode("utf-8"))

    def edit(self, name, old, new):
        text = self.path(name).read_bytes().decode("utf-8")
        if old not in text:
            raise ValueError(f"{name} has no {old!r}")
        self.write(name, text.replace(old, new))

    def commit(self, day, message="Change"):
        self.day = day
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)


# --- The drill --------------------------------------------------------------

HEAD = "made,month,product,price,warning,prob_jump_10pct,q10,q90\n"
FILE = HEAD + (
    "2026-12-29,2027-02,Rice,11.00,yes,0.300,9.50,12.00\n"
    "2026-12-29,2027-02,Beans,4.10,no,0.050,3.80,4.60\n"
    "2026-12-29,2027-02,Sugar,3.00,no,0.100,2.80,3.30\n"
)
SOURCES = [{"files": "*.csv", "model": "Drill", "source": "file", "place": "invented"}]
TARGET, OTHER = "city-2027-02.csv", "untouched-2027-02.csv"
RICE = "2026-12-29,2027-02,Rice,11.00,yes,0.300,9.50,12.00\n"


def drill_prices():
    """Invented prices. Rice jumps 25% between November and February."""
    prices = {}
    for name, before, after in (("Rice", 10, "12.5"), ("Beans", 4, "4"), ("Sugar", 3, "3.1")):
        prices[name] = {}
        for k in range(40):
            month = board.shift("2023-08", k)
            prices[name][month] = [(board.released(month, "dieese", date.max), Decimal(before))]
        prices[name]["2026-12"] = [(date(2027, 1, 12), Decimal(before) + 1)]
        prices[name]["2027-02"] = [(date(2027, 3, 12), Decimal(after))]
    return prices


def edited(old, new, day="2027-03-20"):
    def cheat(repo):
        repo.edit(TARGET, old, new)
        repo.commit(day)
    return cheat


def delete_file(repo):
    repo.path(TARGET).unlink()
    repo.commit("2027-03-20")


def delete_and_restore_edited(repo):
    text = repo.path(TARGET).read_bytes().decode()
    delete_file(repo)
    repo.write(TARGET, text.replace("11.00", "12.50"))
    repo.commit("2027-03-21")


def rename_and_edit(repo):
    repo.git("mv", f"forecasts/{TARGET}", "forecasts/new-2027-02.csv")
    repo.edit("new-2027-02.csv", "11.00", "12.50")
    repo.commit("2027-03-20")


def copy_then_delete(repo):
    """Add an edited copy first, so that git later takes the deletion for a rename."""
    repo.git("checkout", "-q", "-b", "side")
    repo.write("new-2027-02.csv", FILE.replace("11.00", "12.50"))
    repo.commit("2027-03-19")
    repo.path(TARGET).unlink()
    repo.commit("2027-03-20")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--no-ff", "side", "-m", "Merge")


def rename_and_rewrite(repo):
    repo.path(TARGET).unlink()
    repo.write("new-2027-02.csv", "made,month,product,price\n2026-12-29,2027-02,Rice,12.50\n")
    repo.commit("2027-03-20")


def edit_in_merge(repo):
    repo.git("checkout", "-q", "-b", "side")
    (repo.folder / "note.txt").write_text("Nothing to see")
    repo.commit("2027-03-19")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--no-ff", "--no-commit", "side")
    repo.edit(TARGET, "11.00", "12.50")
    repo.commit("2027-03-20", "Merge")


def drop_in_merge(repo):
    """Merge a branch with a new forecast but throw its files away."""
    repo.git("checkout", "-q", "-b", "side")
    repo.write("late-2027-02.csv", FILE)
    repo.commit("2026-12-29")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--no-ff", "-s", "ours", "side", "-m", "Merge")


def edit_without_commit(repo):
    repo.edit(TARGET, "11.00", "12.50")


def break_file(repo):
    repo.edit(TARGET, RICE, 'made,"\n')
    repo.commit("2027-03-20")


def move_out(repo):
    repo.git("mv", f"forecasts/{TARGET}", "old.csv")
    repo.commit("2027-03-20")


def link_away(repo):
    (repo.folder / "elsewhere.csv").write_text(FILE.replace("11.00", "12.50"))
    repo.path(TARGET).unlink()
    repo.path(TARGET).symlink_to("../elsewhere.csv")
    repo.commit("2027-03-20")


def new_file(commit_day, made="2026-12-29", other_work=None):
    """Replace the target file's history with one that starts on another day."""
    def cheat(repo):
        if other_work:
            repo.commit(other_work, "Other work")
        repo.write("late-2027-02.csv", FILE.replace("2026-12-29", made))
        repo.commit(commit_day)
    return cheat


def forged_branch(repo):
    """Branch from old work with a false date, then merge after the price is out."""
    repo.git("checkout", "-q", "-b", "side")
    repo.write("late-2027-02.csv", FILE)
    repo.commit("2026-12-29")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--no-ff", "side", "-m", "Merge", day="2027-03-20")


def not_committed(repo):
    repo.write("late-2027-02.csv", FILE)


def late_warning(repo):
    repo.write("late-2027-02.csv", FILE.replace(",yes,", ",,").replace(",no,", ",,"))
    repo.commit("2026-12-29")
    repo.write("late-2027-02.csv", FILE)
    repo.commit("2027-02-27")


def cosmetic(repo):
    lines = FILE.replace("11.00", "11.0").splitlines()
    rows = [lines[0] + ",note"] + [line + ",checked" for line in reversed(lines[1:])]
    repo.write(TARGET, "\ufeff" + "\r\n".join(rows) + "\r\n")
    repo.commit("2027-03-20")


def plain_rename(repo):
    repo.git("mv", f"forecasts/{TARGET}", "forecasts/new-2027-02.csv")
    repo.commit("2027-01-20")


def quick_fill(repo):
    repo.write("late-2027-02.csv", FILE.replace(",yes,", ",,").replace(",no,", ",,"))
    repo.commit("2026-12-29")
    repo.write("late-2027-02.csv", FILE)
    repo.commit("2026-12-30")


def added_row(repo):
    repo.write(TARGET, FILE + "2027-01-05,2027-02,Coffee,50.00,no,0.010,48.00,55.00\n")
    repo.commit("2027-01-05")


def rewrite_history(repo):
    repo.edit(TARGET, "11.00", "12.50")
    repo.git("add", "-A")
    repo.git("commit", "-q", "--amend", "--no-edit", day="2026-12-29")


CHEATS = [
    ("Edit a price", edited("11.00", "12.50"), "changed"),
    ("Edit a price by one cent", edited("11.00", "11.01"), "changed"),
    ("Switch a warning on", edited("4.10,no", "4.10,yes"), "changed"),
    ("Raise the chance of a jump", edited("0.300", "0.900"), "changed"),
    ("Widen the range", edited("12.00", "13.00"), "changed"),
    ("Blank the range", edited("9.50,12.00", ","), "changed"),
    ("Change the date it was made", edited("2026-12-29,2027-02,Rice", "2026-12-01,2027-02,Rice"), "changed"),
    ("Move the forecast to another month", edited("2027-02,Rice", "2027-05,Rice"), "removed"),
    ("Rename the product", edited("Rice", "Rice (old)"), "removed"),
    ("Delete one row", edited(RICE, ""), "removed"),
    ("Delete the file", delete_file, "removed"),
    ("Delete the file and bring it back edited", delete_and_restore_edited, "changed"),
    ("Rename the file and edit it", rename_and_edit, "changed"),
    ("Add an edited copy, then delete the original", copy_then_delete, "changed"),
    ("Replace the file with a rewritten one", rename_and_rewrite, "removed"),
    ("Hide the edit inside a merge", edit_in_merge, "changed"),
    ("Merge a forecast but drop its file", drop_in_merge, "removed"),
    ("Edit without a commit", edit_without_commit, "changed"),
    ("Break the file so it cannot be read", break_file, "removed"),
    ("Move the file out of the folder", move_out, "removed"),
    ("Swap the file for a link", link_away, "removed"),
    ("Commit after the month ended with an old date", new_file("2027-03-20"), "not counted"),
    ("Commit after a newer price came out", new_file("2027-01-20"), "not counted"),
    ("Give the commit a date before the one below it", new_file("2026-12-30", other_work="2027-03-20"), "not counted"),
    ("Forge the date on a side branch", forged_branch, "not counted"),
    ("Never commit the file", not_committed, "not counted"),
    ("Fill in the warnings two months later", late_warning, "ignored"),
]
HONEST = [
    ("Reorder rows, add a column, 11.00 to 11.0, other line endings", cosmetic),
    ("Rename the file", plain_rename),
    ("Fill in a blank the next day", quick_fill),
    ("Add a new forecast to the file", added_row),
]
GAPS = [("Rewrite the git history (force push)", rewrite_history)]


def inspect(repo):
    """Return ({finding: evidence} for touched files, findings about the untouched file)."""
    files, entries, _ = board.collect(repo.folder, sources=SOURCES)
    prices, found, false = drill_prices(), {}, []
    for entry in entries:
        board.judge(entry, prices)
        row, finding = entry.row, None
        if row.status in ("changed", "removed"):
            finding = row.status, page.describe(row)
        elif entry.state == "not counted" and entry.product in prices:
            finding = "not counted", entry.reason
        elif any(not ok for _, _, ok in row.filled.values()):
            finding = "ignored", "blank filled in later"
        if finding:
            false.append(finding) if row.path.endswith(OTHER) else found.setdefault(*finding)
    return found, false


def run_case(action):
    with tempfile.TemporaryDirectory() as folder:
        repo = Repo(folder)
        repo.commit("2026-12-01", "Start")
        repo.write(TARGET, FILE)
        repo.write(OTHER, FILE)
        repo.commit("2026-12-29", "Record forecasts")
        action(repo)
        return inspect(repo)


def drill():
    """Return (table rows, True if everything went as expected)."""
    rows, fine = [], True
    for name, action, expected in CHEATS:
        found, false = run_case(action)
        good = expected in found and not false
        fine &= good
        rows.append([name, "caught" if good else "MISSED", found.get(expected, str(found or false))])
    for name, action in HONEST:
        found, false = run_case(action)
        fine &= not found and not false
        rows.append([f"Honest: {name}", "WRONGLY ACCUSED" if found or false else "left alone", str(found or "")])
    for name, action in GAPS:
        found, _ = run_case(action)
        rows.append([f"Known gap: {name}", "caught" if found else "not caught", ""])
    return rows, fine


# --- The replay -------------------------------------------------------------


def guess(past, month, steps, rule):
    """A forecast made only from earlier prices of the same food.

    "copy" repeats today's price and the history range, so it must tie with both.
    "simple" expects half of the last monthly change to happen once more.
    """
    today, before = past[month], past.get(board.shift(month, -1))
    changes = board.past_changes(past, steps)
    if len(changes) < board.MIN_PAST or not before:
        return None
    move = (today / before - 1) / 2 if rule == "simple" else Decimal(0)
    center = (1 + move) / board.quantile(changes, Decimal("0.5")) if rule == "simple" else Decimal(1)
    spread = [change * center for change in changes]
    return {
        "price": today * (1 + move),
        "prob_jump_10pct": Decimal(sum(c >= Decimal("1.1") for c in spread)) / len(spread),
        "q10": today * board.quantile(spread, Decimal("0.1")),
        "q90": today * board.quantile(spread, Decimal("0.9")),
    }


def past_forecasts(city, prices, steps=3):
    """Yield (made month, target month, file ending, rows) for the two rules."""
    last = max(prices["Cesta"])
    foods = list(board.dieese_forecast.ENGLISH.values())
    month = board.shift(FIRST, -steps)
    while board.shift(month, steps) <= last:
        made = date.fromisoformat(f"{board.shift(month, 1)}-15")
        for rule in ("simple", "copy"):
            rows = []
            for food in foods:
                past = score.known(prices[board.DIEESE[food]], made)
                if month in past and (found := guess(past, month, steps, rule)):
                    rows.append({"product": food, **found})
            if rows:
                yield month, board.shift(month, steps), rule, rows
        month = board.shift(month, 1)


def v2_forecasts(path):
    """Yield the past forecasts saved by `dieese_forecast.py backtest --out`."""
    groups = {}
    for _, row in score.read(path, ["made", "target", "product", "forecast", "prob", "q10", "q90"]):
        watch = board.dieese_forecast.WATCH_THRESHOLD
        warning = row["prob"] and ("yes" if float(row["prob"]) >= watch else "no")
        cells = {"product": row["product"], "price": row["forecast"], "prob_jump_10pct": row["prob"],
                 "q10": row["q10"], "q90": row["q90"], "warning": warning}
        groups.setdefault((row["made"], row["target"]), []).append(cells)
    for (made, target), rows in groups.items():
        yield made, target, "v2", rows


def fixed(value):
    """Eight decimals, so that rounding cannot move an average."""
    return value if not value or isinstance(value, str) and "." not in value else f"{Decimal(value):.8f}"


def write_replay(repo, forecasts):
    """Commit every past forecast on the 15th of the month after its last price."""
    names = ["made", "month", "product", "price", "prob_jump_10pct", "q10", "q90", "warning", "label"]
    by_day = {}
    for city, month, target, rule, rows in forecasts:
        by_day.setdefault(f"{board.shift(month, 1)}-15", []).append((city, target, rule, rows))
    for day in sorted(by_day):
        for city, target, rule, rows in by_day[day]:
            lines = [names]
            for row in rows:
                values = [fixed(row[name]) for name in names[3:7]]
                lines.append([day, target, row["product"], *values, row.get("warning", ""), "backdated replay"])
            repo.write(f"{city}-{target}-{rule}.csv", page.csv_text(lines))
        repo.commit(day, f"Backdated replay for {day}")


def tamper(repo, city, target):
    """Cheat three times in the replay, so readers can see what a report looks like."""
    name = f"{city}-{target}-simple.csv"
    lines = repo.path(name).read_text(encoding="utf-8").splitlines()
    cells = lines[1].split(",")
    cells[3] = str(round(Decimal(cells[3]) * Decimal("1.05"), 2))
    repo.write(name, "\n".join([lines[0], ",".join(cells), *lines[3:]]) + "\n")
    repo.path(f"{city}-{board.shift(target, -1)}-simple.csv").unlink()
    repo.commit(f"{board.shift(target, 1)}-20", "Tamper on purpose")


def replay(cities, backtests, prices_folder, today):
    """Return (markdown, html, entries) for a scoreboard of the past."""
    forecasts, last = [], ""
    for city in cities:
        prices = score.read_prices(Path(prices_folder) / "dieese" / f"{city}.csv")
        forecasts += [(city, *item) for item in past_forecasts(city, prices)]
        last = max(last, max(prices["Cesta"]))
    for path in backtests:
        forecasts += [(Path(path).stem, *item) for item in v2_forecasts(path)]
    sources = [
        {"files": f"*-{rule}.csv", "model": name, "source": "dieese", "place": "{file}"}
        for rule, name in (("v2", "v2 model"), ("simple", "Simple rule"), ("copy", "Copy of today"))
    ]
    note = (
        "They were written today, dated in the past and scored with the code of the real scoreboard, "
        "to test it. The simple rule expects half of the last monthly change again. "
        "The copy repeats today's price and the range of the past, so it must tie. "
        "One edit and six deletions were made on purpose."
    )
    with tempfile.TemporaryDirectory() as folder:
        repo = Repo(folder)
        write_replay(repo, forecasts)
        tamper(repo, cities[0], last)
        text, web, entries, problems = board.build(
            repo.folder, prices_folder, today, sources=sources, replay=note, recent=1
        )
    if problems:
        raise ValueError("; ".join(problems))
    return text, web, entries


# --- Error rates of the verdicts ----------------------------------------------


def power(runs=400, foods=5, seed=2):
    """Share of simulated records called too narrow, too wide or better by mistake.

    Three-month changes overlap, and half of each monthly shock is shared by all foods.
    """
    pick, rows = random.Random(seed), []
    for months in (24, 36, 48, 96):
        for cover in (80, 70, 60):
            limit = NormalDist().inv_cdf(0.5 + cover / 200) * math.sqrt(3)
            narrow = wide = differ = 0
            for _ in range(runs):
                pairs, sums = [], []
                shocks = [
                    [math.sqrt(0.5) * shared + math.sqrt(0.5) * pick.gauss(0, 1) for _ in range(foods)]
                    for shared in (pick.gauss(0, 1) for _ in range(months + 2))
                ]
                for t in range(months):
                    for food in range(foods):
                        move = sum(shocks[t + k][food] for k in range(3))
                        pairs.append((f"{t:04}", abs(move) <= limit))
                        sums.append((f"{t:04}", move))
                result = board.average(pairs, draws=400, seed=pick.random())
                verdict = board.coverage_verdict(80, result)
                narrow += verdict == "too narrow"
                wide += verdict == "too wide"
                if cover == 80:
                    differ += board.gain_verdict(board.average(sums, draws=400, seed=pick.random())) in ("better", "worse")
            rows.append([months, f"{cover}%", f"{100 * narrow / runs:.0f}%", f"{100 * wide / runs:.0f}%",
                         f"{100 * differ / runs:.0f}%" if cover == 80 else ""])
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("drill", help="tamper with invented forecasts and list what was noticed")
    commands.add_parser("power", help="measure how often the verdicts are wrong")
    command = commands.add_parser("run", help="score backdated forecasts")
    command.add_argument("cities", nargs="*", default=["sao-paulo", "natal"], help="DIEESE cities")
    command.add_argument("--fetch", action="store_true", help="download the prices first")
    command.add_argument("--backtest", action="append", default=[], help="CSV of past v2 forecasts, named after the city")
    command.add_argument("--prices", default=board.ROOT / "prices/scoreboard", type=Path)
    command.add_argument("--out", default=board.ROOT / "docs/scoreboard-replay", type=Path)
    command.add_argument("--outcomes", type=Path, help="save every forecast and its result to this CSV")
    command.add_argument("--today", type=date.fromisoformat, help="date on the page, if not today (UTC)")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.command == "drill":
            rows, fine = drill()
            print(page.markdown([page.Table(["What was done", "Result", "What the tool says"], rows)]), end="")
            return 0 if fine else 1
        if args.command == "power":
            head = ["Months", "Real coverage of an 80% range", "Called too narrow", "Called too wide", "Equal forecasts called different"]
            print(page.markdown([page.Table(head, power(), (0, 1, 2, 3, 4))]), end="")
            return 0
        today = args.today or datetime.now(timezone.utc).date()
        places = {("dieese", place): set() for place in [*args.cities, *(Path(p).stem for p in args.backtest)]}
        if args.fetch:
            for problem in board.refresh(places, args.prices, today):
                print(f"warning: {problem}", file=sys.stderr)
        text, web, entries = replay(args.cities, args.backtest, args.prices, today)
        board.write_atomic(args.out.with_suffix(".md"), text)
        board.write_atomic(args.out.with_suffix(".html"), web)
        if args.outcomes:
            board.write_atomic(args.outcomes, board.outcomes(entries))
        print(f"{len(entries)} backdated forecasts scored")
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    raise SystemExit(main())

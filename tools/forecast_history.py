"""Find every forecast ever committed and check that nobody changed it since.

For each row of each CSV in forecasts/, the first commit that contained the row is the
original. Edits, deleted rows and deleted files are reported, and the original is kept.
Standard library and git only. See docs/scoreboard-guide.md for the rules.
"""

import csv
import io
import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

FILL_DAYS = 1  # A blank may be filled in this many days after the first commit.
USED = re.compile(r"warning|prob_\w+|q\d\d")  # Optional columns that change a score.


class HistoryError(ValueError):
    """The git history cannot prove anything, so no result should be shown."""


@dataclass
class Row:
    """One forecast as first committed, and what has happened to it since."""

    path: str
    key: tuple
    values: dict
    commit: str = ""  # Empty while the row exists only in the working folder.
    committed: date | None = None
    landed: date | None = None  # When the commit joined the branch being checked.
    changes: list = field(default_factory=list)  # (column, first value, value now)
    filled: dict = field(default_factory=dict)  # column: (value, date, accepted)
    removed: str = ""  # Why the row is gone, if it is.
    clock: bool = False  # The commit says it is older than the commit before it.

    @property
    def status(self):
        if not self.commit:
            return "not committed"
        return "removed" if self.removed else "changed" if self.changes else "unchanged"


@dataclass
class File:
    path: str
    rows: dict = field(default_factory=dict)
    moved_to: str = ""
    moved_from: str = ""
    problem: str = ""
    exists: bool = False


def git(repo, *args):
    # Replacement objects could show an edited past, so ignore them.
    env = {**os.environ, "GIT_NO_REPLACE_OBJECTS": "1", "GIT_OPTIONAL_LOCKS": "0"}
    try:
        run = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env)
    except FileNotFoundError:
        raise HistoryError("git is not installed") from None
    if run.returncode:
        text = run.stderr.decode("utf-8", "replace").strip().splitlines()
        raise HistoryError(f"git {args[0]} failed: {text[-1] if text else 'unknown reason'}")
    return run.stdout


def same(first, now):
    """True for the same text or the same number, so 4.0 and 4.00 match."""
    if first == now:
        return True
    try:
        return Decimal(first) == Decimal(now)
    except InvalidOperation:
        return False


def is_number(text):
    try:
        return Decimal(text).is_finite()
    except InvalidOperation:
        return False


def parse(data):
    """Return ({key: row}, problem) for the bytes of one forecast file.

    The key is the product and target month. Files in another format use every
    cell that is not a number, so an edited number is still seen as an edit.
    """
    try:
        text = data.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        names = [name.strip() for name in reader.fieldnames or [] if name]
        if not names:
            return {}, "the file is empty"
        if len(set(names)) < len(names):
            return {}, "two columns have the same name"
        rows, problem = {}, ""
        for cells in reader:
            if None in cells or None in cells.values():
                return {}, f"line {reader.line_num} has the wrong number of cells"
            row = {name.strip(): value.strip() for name, value in cells.items() if name}
            if "product" in row and "month" in row:
                key = row["product"], row["month"]
                if key in rows:
                    problem = f"{key[0]} appears twice for {key[1]}"
                    continue
            else:
                base = tuple(value for value in row.values() if not is_number(value))
                key, copy = base, 2
                while key in rows:
                    key, copy = (*base, f"copy {copy}"), copy + 1
            rows[key] = row
        return rows, problem
    except (UnicodeDecodeError, csv.Error) as error:
        return {}, f"not a readable CSV ({error.__class__.__name__})"


def is_csv(path):
    return path.lower().endswith(".csv")


def commits(repo, ref):
    """Return {commit: (parents, date, clock problem, landing date)}, oldest first.

    A commit cannot be older than its parents. When its date says so, the
    parents' date is used.
    """
    output = git(repo, "log", "--topo-order", "--reverse", "--format=%H|%P|%ct", ref).decode()
    found, times = {}, {}
    for line in output.splitlines():
        name, parents, stamp = line.split("|")
        parents = parents.split()
        newest = max((times[p] for p in parents if p in times), default=0)
        times[name] = max(int(stamp), newest)
        # Computers disagree by minutes. A full day is not an accident.
        found[name] = parents, int(stamp) < newest - 86400
    landed = {}
    main = git(repo, "rev-list", "--first-parent", "--reverse", ref).decode().split()
    for name in main:
        waiting = [name]
        while waiting:
            one = waiting.pop()
            if one not in landed and one in found:
                landed[one] = times[name]
                waiting += found[one][0]

    def day(stamp):
        return datetime.fromtimestamp(stamp, timezone.utc).date()

    return {
        name: (parents, day(times[name]), clock, day(landed[name]))
        for name, (parents, clock) in found.items()
    }


def tree(repo, commit, folder):
    """Return {path: blob} for the CSV files of one commit, leaving out links."""
    files = {}
    for entry in git(repo, "ls-tree", "-r", "-z", commit, "--", folder).split(b"\0"):
        if entry:
            about, path = entry.split(b"\t", 1)
            mode, kind, blob = about.decode().split()
            path = os.fsdecode(path)
            if kind == "blob" and mode != "120000" and is_csv(path):
                files[path] = blob
    return files


def renames(repo, parent, commit, folder):
    output = git(repo, "diff-tree", "-r", "-M", "-z", "--diff-filter=R", "--name-status",
                 parent, commit, "--", folder)
    cells = [os.fsdecode(cell) for cell in output.split(b"\0") if cell]
    return [(cells[i + 1], cells[i + 2]) for i in range(0, len(cells), 3)]


def add(file, rows, commit="", committed=None, landed=None, clock=False):
    """Keep rows seen for the first time and blanks that have been filled in."""
    for key, now in rows.items():
        row = file.rows.get(key)
        if row is None:
            file.rows[key] = Row(file.path, key, dict(now), commit, committed, landed, clock=clock)
        elif row.commit and commit:
            for name, value in now.items():
                blank = USED.fullmatch(name) and not row.values.get(name)
                if value and blank and name not in row.filled:
                    accepted = committed <= row.committed + timedelta(days=FILL_DAYS)
                    row.filled[name] = value, committed, accepted
                    if accepted:
                        row.values[name] = value


def compare(file, rows, problem):
    """Set what differs between the first version of each row and the version now."""
    for key, row in file.rows.items():
        if not row.commit:
            continue
        if key not in rows:
            row.removed = problem or "the row was deleted"
            continue
        now = rows[key]
        for name, first in row.values.items():
            if first and not same(first, now.get(name, "")):
                row.changes.append((name, first, now.get(name, "")))


def history(repo=".", folder="forecasts", ref="HEAD"):
    """Return {path: File} for every forecast file ever committed under the folder."""
    repo = Path(repo)
    if git(repo, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise HistoryError(
            "this copy has only part of the git history, so changes cannot be checked. "
            "Run: git fetch --unshallow"
        )
    root = Path(os.fsdecode(git(repo, "rev-parse", "--show-toplevel").rstrip(b"\n")))
    log = commits(root, ref)
    touched = git(root, "rev-list", "--topo-order", "--reverse", "--full-history", ref, "--", folder)
    files, blobs = {}, {}
    for name in touched.decode().split():
        parents, committed, clock, landed = log[name]
        now = tree(root, name, folder)
        if parents:
            for old, new in renames(root, parents[0], name, folder):
                if old in files and new in now and not files[old].moved_to:
                    kept = files.setdefault(new, File(new))
                    kept.moved_from, files[old].moved_to = old, new
                    # The older file wins. A copy added before the old file was deleted
                    # can look like a rename, and must not replace the original values.
                    kept.rows |= files[old].rows
                    files[old].rows = {}
                    for row in kept.rows.values():
                        row.path = new
        for path, blob in now.items():
            file = files.setdefault(path, File(path))
            if (path, blob) not in blobs:
                blobs[path, blob] = parse(git(root, "cat-file", "blob", blob))[0]
                add(file, blobs[path, blob], name, committed, landed, clock)
    current = {}
    for path in sorted((root / folder).rglob("*")):
        if path.is_file() and not path.is_symlink() and is_csv(path.name):
            current[path.relative_to(root).as_posix()] = path.read_bytes()
    for path, data in current.items():
        file = files.setdefault(path, File(path))
        file.exists = True
        rows, file.problem = parse(data)
        add(file, rows)
        compare(file, rows, f"the file cannot be read: {file.problem}" if file.problem else "")
    for path, file in files.items():
        if path not in current and not file.moved_to:
            compare(file, {}, "the file was deleted")
    return {path: files[path] for path in sorted(files) if path in current or not files[path].moved_to}

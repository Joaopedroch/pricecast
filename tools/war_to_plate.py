"""Repeat the study "From Hormuz to the plate" from its public sources.

    python tools/war_to_plate.py fetch      download the inputs named in the plan
    python tools/war_to_plate.py test       run the frozen test on them, code unchanged
    python tools/war_to_plate.py limits     compute the frozen limits and the odds of each answer again
    python tools/war_to_plate.py series     compute the numbers of the picture again

The frozen code is in docs/experiments/war-to-plate/. It works in a folder under the home folder, so
this tool gives it a home inside prices/, which Git ignores. Needs macOS or Linux, curl, numpy and
openpyxl. See docs/war-to-plate.md.
"""

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs" / "war-to-plate-plan.md"
FROZEN = ROOT / "docs" / "experiments" / "war-to-plate"
DATA = ROOT / "docs" / "war-to-plate.json"
HOME = ROOT / "prices" / "war-to-plate"
WORK = HOME / "Downloads" / "tokens4humanity" / "guerra-ao-prato"  # The folder written in the frozen code.
AGENT = "Mozilla/5.0 (compatible; pricecast-research)"

COMEX = {
    "flow": "import", "monthDetail": True, "period": {"from": "2024-01", "to": "2026-11"},
    "filters": [{"filter": "heading", "values": ["3102"]}], "details": ["country", "ncm"],
    "metrics": ["metricFOB", "metricKG", "metricFreight", "metricInsurance"],
}
DECEMBER = {**COMEX, "period": {"from": "2025-12", "to": "2025-12"}}  # Missing from the first answer.
SHIPS = (
    "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query"
    "?where=portname%3D%27Strait+of+Hormuz%27+AND+year%3E%3D2025&outFields=year,month,day,n_total"
    "&orderByFields=year,month,day&resultRecordCount=2000&f=json"
)
# Named in the list of hashes, but the test never opens them: laws, studies, notes and trial output.
UNREAD = re.compile(r"leis/|artigos/|ataque-|.*\.(url|txt)$|.*/(LICENSE|pedido\.json)$")
READ_TEXT = re.compile(r"final-conab-varejo/")
FIRST_WEEK, LAST_WEEK = "2025-11-30", "2026-12-20"  # The first and last full weeks of the picture.


# --- Inputs -----------------------------------------------------------------


def plan():
    """The frozen plan. Its page quotes it line by line, below a short note."""
    return "".join(re.findall(r"^> ?(.*\n)", PLAN.read_text(encoding="utf-8"), re.M))


def inputs(plan):
    """Return {file: (sha256, address)} from section 10 of the plan. The roads are left to the frozen code."""
    found = re.findall(r"^(dados/\S+)\n  \S+  sha256 ([0-9a-f]{64})\n  (.+)$", plan, re.M)
    return {
        name: (digest, re.search(r"https://\S+", address)[0])
        for name, digest, address in found if "final-estradas/" not in name
    }


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(path, address, body=None):
    """Use curl, as the frozen scripts do: Python cannot verify the World Bank's certificate everywhere."""
    if path.exists():
        return f"kept  {path.name}"
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    sent = ["-H", "Content-Type: application/json", "--data", json.dumps(body)] if body else []
    command = ["curl", "-sS", "--fail", "-g", "-L", "-m", "300", "-A", AGENT, "-o", str(part), *sent, address]
    subprocess.run(command, check=True, capture_output=True, text=True)
    part.rename(path)
    return f"saved {path.name}, {path.stat().st_size:,} bytes"


def fetch():
    wanted = [(WORK / name, address, COMEX if "comexstat" in name else None) for name, (_, address) in inputs(plan()).items()]
    comex = next(address for _, address, body in wanted if body)
    wanted += [(HOME / "picture" / "ships.json", SHIPS, None), (HOME / "picture" / "urea-2025-12.json", comex, DECEMBER)]
    with ThreadPoolExecutor(4) as pool:
        jobs = [pool.submit(download, *one) for one in wanted]
    failed = 0
    for (path, *_), job in zip(wanted, jobs):
        failed += job.exception() is not None
        print(f"FAILED {path.name}: {job.exception().stderr.strip()}" if job.exception() else job.result())
    if failed:
        raise SystemExit(f"{failed} downloads failed. Run fetch again: it keeps what it has.")


def differences(work):
    """Compare the files the test reads with the hashes taken when the plan was frozen."""
    found = {"same": [], "changed": [], "missing": []}
    for line in (FROZEN / "dados" / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(None, 1)
        if UNREAD.match(name) and not READ_TEXT.match(name):
            continue
        path = work / "dados" / name
        found["missing" if not path.exists() else "same" if sha(path) == digest else "changed"].append(name)
    return found


# --- The frozen test --------------------------------------------------------


def lay_out(work):
    """Put the frozen files where the frozen code looks for them, and empty the folder of the tables."""
    for name in ("scripts", "dados/final-tabelas"):
        shutil.rmtree(work / name, ignore_errors=True)
    shutil.copytree(FROZEN / "scripts", work / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    (work / "plano-final.md").write_text(plan(), encoding="utf-8")
    shutil.copy(FROZEN / "plano-final.sha256", work)
    shutil.copy(FROZEN / "dados" / "SHA256SUMS", work / "dados")
    for name in ("final-tabelas", "final-estradas"):
        (work / "dados" / name).mkdir(exist_ok=True)


def run_frozen(source, opening):
    """Run the frozen test. Only its check of the 56 files changes: it also asks for the laws and studies."""
    *setup, start = ast.parse(source.read_text(encoding="utf-8")).body  # It ends with `if __name__ == "__main__"`.
    names = {"__name__": "frozen_test", "__file__": str(source)}
    exec(compile(ast.Module(setup, []), str(source), "exec"), names)
    names["check_hashes"] = lambda: names["say"](opening)
    sys.argv = [str(source), "GUERRA"]
    exec(compile(ast.Module(start.body, []), str(source), "exec"), names)


def prepare(*scripts):
    """Run frozen scripts of scripts/preparo/, unchanged."""
    lay_out(WORK)
    os.environ["HOME"] = str(HOME)
    for script in scripts:
        print(f"--- {script}", flush=True)
        subprocess.run([sys.executable, "-I", str(WORK / "scripts/preparo" / script)], check=True)


def limits():
    prepare("01_rotas.py", "02_tabelas.py", "03_desenho.py")
    name = "scripts/teste-final/projeto.json"
    same = json.loads((WORK / name).read_text()) == json.loads((FROZEN / name).read_text())
    print("\nThe same limits as the frozen ones." if same else f"\nThese are not the frozen limits, which are in {(FROZEN / name).relative_to(ROOT)}.")


def test():
    prepare("01_rotas.py", "02_tabelas.py")
    found = differences(WORK)
    print("\n--- teste.py")
    for state in ("changed", "missing"):
        for name in found[state]:
            print(f"{state} since the plan was frozen: {name}")
    result = WORK / "dados" / "resultado-guerra.txt"
    result.unlink(missing_ok=True)  # The frozen code runs once and then refuses. This is our own copy.
    run_frozen(WORK / "scripts/teste-final/teste.py", f"{len(found['same'])} of {sum(map(len, found.values()))} files match the hashes of the plan")
    official = (FROZEN / "dados" / "resultado-guerra.txt").read_text().splitlines()[1:]
    again = result.read_text().splitlines()[1:]
    print("\nThe same numbers as the official run." if again == official else f"\nThese are not the numbers of the official run, which are in {FROZEN.relative_to(ROOT)}/dados/resultado-guerra.txt.")


# --- The numbers of the picture ---------------------------------------------


def woke(series, length, start):
    """First value outside the range of the `length` before it, if the next two stay outside on the same side."""
    keys = sorted(series)
    for i in range(length, len(keys) - 2):
        before, after = [series[k] for k in keys[i - length:i]], [series[k] for k in keys[i:i + 3]]
        if keys[i] >= start and (min(after) > max(before) or max(after) < min(before)):
            return keys[i], {"low": min(before), "high": max(before), "from": keys[i - length], "to": keys[i - 1]}
    raise ValueError("this series never left its normal range")


def lanes(work, picture):
    import openpyxl

    sheet = lambda path, name=None: (lambda book: book[name] if name else book.active)(
        openpyxl.load_workbook(path, read_only=True, data_only=True)).iter_rows(values_only=True)
    ships = {}
    for row in json.loads((picture / "ships.json").read_text())["features"]:
        row = row["attributes"]
        day = date(row["year"], row["month"], row["day"])
        ships.setdefault((day - timedelta((day.weekday() + 1) % 7)).isoformat(), []).append(row["n_total"])
    ships = {week: round(sum(days) / 7, 1) for week, days in ships.items() if len(days) == 7}
    monthly = json.loads((work / "dados/final-portwatch/ormuz-mensal.json").read_text())["features"]
    monthly = {f"{row['attributes']['year']}-{row['attributes']['month']:02}": round(row["attributes"]["m"], 1) for row in monthly}

    rows = list(sheet(work / "dados/final-banco-mundial/CMO-Historical-Data-Monthly.xlsx", "Monthly Prices"))
    brent = next(row for row in rows if "Crude oil, Brent" in map(str, row)).index("Crude oil, Brent")
    oil = {str(row[0]).replace("M", "-"): round(float(row[brent]), 1) for row in rows if re.fullmatch(r"\d{4}M\d\d", str(row[0])) and str(row[0]) >= "2025"}

    rows = list(sheet(work / "dados/final-anp-brasil/semanal-brasil-desde-2013.xlsx"))
    first = next(i for i, row in enumerate(rows) if row[0] == "DATA INICIAL")
    diesel = {row[0].date().isoformat(): round(float(row[5]), 2) for row in rows[first + 1:] if row[2] == "OLEO DIESEL S10" and row[0].year >= 2025}

    urea = {}
    for path in (work / "dados/final-comexstat/ureia.json", picture / "urea-2025-12.json"):
        for row in json.loads(path.read_text())["data"]["list"]:
            if row["coNcm"] == "31021010" and row["year"] >= "2025":
                total = urea.setdefault(f"{row['year']}-{int(row['monthNumber']):02}", [0, 0])
                total[0] += float(row["metricFOB"])
                total[1] += float(row["metricKG"])
    urea = {month: round(1000 * dollars / kilos, 1) for month, (dollars, kilos) in urea.items()}

    found = {}
    for name, series, length in (("ships", ships, 52), ("oil", oil, 12), ("diesel", diesel, 52), ("fertilizer", urea, 12)):
        weekly = length == 52
        when, normal = woke(series, length, "2026-02-15" if weekly else "2026-03")
        a, b = (FIRST_WEEK, LAST_WEEK) if weekly else ("2025-12", "2026-12")
        found[name] = {"woke": when, "normal": normal, "series": {k: series[k] for k in sorted(series) if a <= k <= b}}
    found["ships"]["month_means"] = {month: monthly[month] for month in ("2026-02", "2026-03")}
    return found


def series():
    kept = json.loads(DATA.read_text(encoding="utf-8"))
    again = lanes(WORK, HOME / "picture")
    changed = 0
    for lane in kept["lanes"]:
        for name, now in again[lane["id"]].items():
            if lane[name] != now:
                changed += 1
                parts = [k for k in {**lane[name], **now} if lane[name].get(k) != now.get(k)] if isinstance(now, dict) else [now]
                print(f"{lane['id']}, {name}: different now: {', '.join(map(str, parts))}")
    print(f"{DATA.name}: " + ("some numbers were revised since 31 December 2026." if changed else "the sources still give every number."))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch", "test", "limits", "series"])
    {"fetch": fetch, "test": test, "limits": limits, "series": series}[parser.parse_args().command]()


if __name__ == "__main__":
    main()

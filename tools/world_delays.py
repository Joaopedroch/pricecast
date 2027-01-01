"""How late were the prices really? Compare the one delay per country used in the tests with the public change log.

log       save the usual past delay of each country
build     make the inputs again with those longer delays, in prices/world-late
report    score the methods chosen earlier on them, once `fit` has run with `--folder prices/world-late`

The Humanitarian Data Exchange records, at every update, the period its files cover. The end of that
period is the newest price of any food in any market, so the true delay of a given food can be longer. See docs/current-price.md.
"""

import argparse
import json
import math
import sys
import urllib.request
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_current as wc  # noqa: E402
import world_current_test as wct  # noqa: E402
import world_inputs as wi  # noqa: E402
import world_warnings as w  # noqa: E402
from world_prices import FOLDER  # noqa: E402

API = "https://data.humdata.org/api/3/action/"
WRONG = ("2022-11", "2023-12")  # months in which many files declared prices they did not have yet


def ask(path):
    with urllib.request.urlopen(API + path, timeout=120) as reply:
        return json.load(reply)["result"]


def log(name):
    """(day of the update, newest price month) for every update of one country."""
    out, offset = [], 0
    while True:
        page = ask(f"package_activity_list?id={name}&limit=100&offset={offset}")
        for item in page:
            period = ((item.get("data") or {}).get("package") or {}).get("dataset_date") or ""
            if " TO " in period and "*" not in period:
                out.append((item["timestamp"][:10], period.split(" TO ")[1][:7]))
        if len(page) < 100:
            return sorted(out)
        offset += 100


def month_ends(updates, last):
    """Delay, in months, at the end of every month since the first update."""
    out = {}
    for month in pd.period_range(updates[0][0][:7], last, freq="M") if updates else []:
        known = [newest for day, newest in updates if day[:7] <= str(month)]
        out[str(month)] = (month - pd.Period(known[-1], "M")).n
    return out


def compare(folder=FOLDER, last="2026-11"):
    facts = pd.read_pickle(folder / "rows.pkl")["countries"].set_index("iso3")
    found = {r["groups"][0]["name"].upper(): r["name"] for r in ask("package_search?q=name:wfp-food-prices-for-*&rows=200")["results"]
             if len(r.get("groups") or []) == 1}
    names = [iso3 for iso3 in facts.index if iso3 in found]
    with ThreadPoolExecutor(3) as pool:
        logs = dict(zip(names, pool.map(lambda iso3: log(found[iso3]), names)))
    lines = []
    for iso3 in names:
        late = pd.Series(month_ends(logs[iso3], last), dtype=float)
        late = late[(late.index < WRONG[0]) | (late.index > WRONG[1])]
        if len(late):
            used = int(facts.loc[iso3, "wait"])
            lines.append({"iso3": iso3, "publishes now": bool(facts.loc[iso3, "live"]), "delay used": used, "first month": late.index[0],
                          "months": len(late), "median delay": late.median(), "share later than used": round(float((late > used).mean()), 3)})
    table = pd.DataFrame(lines)
    table.to_csv(wc.RESULTS / "delays.csv", index=False)
    return table


def build(folder=FOLDER, today="2026-12"):
    """The same inputs, with the longer of the delay used and the usual past delay, 3 months at most."""
    late = folder.parent / "world-late"
    late.mkdir(exist_ok=True)
    for name in ("panel.pkl", "pink-sheet.xlsx", "faostat-cpi.zip", "rain", "green"):
        if not (late / name).exists():
            (late / name).symlink_to((folder / name).resolve())
    past = pd.read_csv(wc.RESULTS / "delays.csv").set_index("iso3")["median delay"]
    names = iter(sorted(pd.read_pickle(folder / "panel.pkl")[0]["iso3"].unique()))
    usual = wi.delay
    def longer(x, months):
        wait, live = usual(x, months)
        return max(wait, min(3, math.ceil(past.get(next(names), wait)))), live
    try:
        wi.delay = longer
        wi.build(late, today)
    finally:
        wi.delay = usual
    wc.build(late)


def report(folder):
    picked = json.loads((wc.RESULTS / "choices.json").read_text())
    data = wc.Current(folder)
    guesses = {"usual rate": data.rows[picked["usual rate"]].astype(float),
               **{name: data.load(name) for name in ("current", "current, rescaled", picked["retrained"], picked["method"])}}
    view = data.view(picked["usual rate"])
    keep = view.between(w.FINAL) & pd.DataFrame(guesses).notna().all(axis=1).to_numpy()
    table, said, weight = wct.warnings_table(view, guesses, keep)
    out = {"countries by delay": data.countries["wait"].value_counts().sort_index().to_dict(), "forecasts": int(keep.sum()),
           "estimate over the unchanged price": w.world(*wc.error_tables(data, data.load(f"{picked['estimate']} middle"), wc.estimate_span(data, "final"))),
           "gain": {f"{name} over {base}": w.world(*wct.against(view, guesses[base], guesses[name], keep))
                    for name in (picked["method"], picked["retrained"]) for base in guesses if base != name},
           "warnings": table,
           "warnings against the current system": {n: wct.difference(view, said[n], said["current"], weight, keep)
                                                   for n in (picked["retrained"], picked["method"])}}
    (wc.RESULTS / "longer-delays.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    return out


def main(argv=None):
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["log", "build", "report"])
    parser.add_argument("--folder", type=Path, default=FOLDER)
    args = parser.parse_args(argv)
    if args.command == "build":
        build(args.folder)
    elif args.command == "report":
        print(json.dumps(report(args.folder.parent / "world-late"), indent=1, default=float))
    else:
        table = compare(args.folder)
        now = table[table["publishes now"]]
        print(table.to_string())
        print(f"{len(now)} countries that publish now: the newest price was later than the delay used in "
              f"{100 * now['share later than used'].mean():.0f}% of months on average. "
              f"The median delay was longer than the one used in {int((now['median delay'] > now['delay used']).sum())}")


if __name__ == "__main__":
    main()

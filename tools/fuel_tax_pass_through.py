"""Measure how much of a gasoline tax cut, and of a tax rise, reaches the pump in Brazil.

States cut the tax by different amounts in the same weeks of 2022 and raised it by
different amounts in 2023. The slope of the price change on the tax change is the
share passed on. Prices: ANP weekly survey. Tax: docs/fuel-tax-doses.csv.
Needs numpy. See docs/fuel-tax-pass-through.md for the plan, the rules and the limits.
"""
import argparse
import csv
import datetime as dt
import html
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DOSES = ROOT / "docs" / "fuel-tax-doses.csv"
ANP = ("https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/"
       "precos-revenda-e-de-distribuicao-combustiveis/shlp/semanal/")
FILES = {"states": "semanal-estados-desde-2013.xlsx", "cities": "semanal-municipios-2022_a_2023.xlsx"}
FUELS = {"GASOLINA COMUM": "gasoline", "OLEO DIESEL S10": "diesel", "ETANOL HIDRATADO": "ethanol"}
STATES = {
    "ACRE": "AC", "ALAGOAS": "AL", "AMAPA": "AP", "AMAZONAS": "AM", "BAHIA": "BA", "CEARA": "CE",
    "DISTRITO FEDERAL": "DF", "ESPIRITO SANTO": "ES", "GOIAS": "GO", "MARANHAO": "MA", "MATO GROSSO": "MT",
    "MATO GROSSO DO SUL": "MS", "MINAS GERAIS": "MG", "PARA": "PA", "PARAIBA": "PB", "PARANA": "PR",
    "PERNAMBUCO": "PE", "PIAUI": "PI", "RIO DE JANEIRO": "RJ", "RIO GRANDE DO NORTE": "RN",
    "RIO GRANDE DO SUL": "RS", "RONDONIA": "RO", "RORAIMA": "RR", "SANTA CATARINA": "SC", "SAO PAULO": "SP",
    "SERGIPE": "SE", "TOCANTINS": "TO"}
CAPITALS = {
    "AC": "RIO BRANCO", "AL": "MACEIO", "AP": "MACAPA", "AM": "MANAUS", "BA": "SALVADOR", "CE": "FORTALEZA",
    "DF": "BRASILIA", "ES": "VITORIA", "GO": "GOIANIA", "MA": "SAO LUIS", "MT": "CUIABA", "MS": "CAMPO GRANDE",
    "MG": "BELO HORIZONTE", "PA": "BELEM", "PB": "JOAO PESSOA", "PR": "CURITIBA", "PE": "RECIFE",
    "PI": "TERESINA", "RJ": "RIO DE JANEIRO", "RN": "NATAL", "RS": "PORTO ALEGRE", "RO": "PORTO VELHO",
    "RR": "BOA VISTA", "SC": "FLORIANOPOLIS", "SP": "SAO PAULO", "SE": "ARACAJU", "TO": "PALMAS"}
DAY = dt.timedelta(days=1)
# First Sunday of the two weeks before and of the four weeks after.
WINDOWS = {"cut": ("2022-06-12", "2022-07-31"), "june": ("2023-05-14", "2023-07-02"),
           "spring": ("2023-02-12", "2023-04-30")}
T975 = {20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056}


# --- data ---------------------------------------------------------------------------------------

def xlsx_rows(path, first=0):
    """Yield {column letter: value} for each row of the first sheet, without loading it all.

    Rows that start with a number below `first` (an old date) are skipped before they are parsed.
    """
    with zipfile.ZipFile(path) as z:
        strings = [html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", s))) for s in
                   re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf8"), re.S)]
        with z.open("xl/worksheets/sheet1.xml") as f:
            tail = ""
            while block := f.read(1 << 20):
                rows = (tail + block.decode("latin1")).split("</row>")
                tail = rows.pop()
                for row in rows:
                    old = re.search(r"<c ([^>]*)><v>(\d+)", row)
                    if old and 't="s"' not in old[1] and int(old[2]) < first:
                        continue
                    cells = {}
                    for col, attrs, value in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)><v>([^<]*)</v>', row):
                        cells[col] = strings[int(value)] if 't="s"' in attrs else value
                    yield cells


def extract(path, first, last):
    """Rows as (week start, state, city or '', fuel, stations, price). Columns come from the header."""
    zero = dt.date(1899, 12, 30)  # How a spreadsheet counts days.
    head, out = None, []
    for row in xlsx_rows(path, (dt.date.fromisoformat(first) - zero).days):
        if head is None:
            if "DATA INICIAL" in row.values():
                head = {name.strip(): col for col, name in row.items()}
            continue
        get = lambda name: row.get(head.get(name, ""), "")  # noqa: E731
        fuel, state = FUELS.get(get("PRODUTO")), STATES.get(get("ESTADO"))
        start, price = get("DATA INICIAL"), get("PREÇO MÉDIO REVENDA")
        if not (fuel and state and start and re.fullmatch(r"[\d.]+", price)):
            continue
        week = zero + dt.timedelta(days=int(float(start)))
        if first <= week.isoformat() <= last:
            out.append([week.isoformat(), state, get("MUNICÍPIO"), fuel,
                        int(float(get("NÚMERO DE POSTOS PESQUISADOS") or 0)), round(float(price), 4)])
    return out


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, file in FILES.items():
        path = folder / file
        if not path.exists():
            request = urllib.request.Request(ANP + file, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=300) as r:
                path.write_bytes(r.read())
        rows = extract(path, "2021-06-01", "2026-12-31")
        if name == "cities":
            rows = [r for r in rows if CAPITALS[r[1]] == r[2]]
        with open(folder / f"{name}.csv", "w", newline="", encoding="utf8") as f:
            csv.writer(f).writerows([["week", "state", "city", "fuel", "stations", "price"], *rows])
        print(f"{name}: {len(rows)} rows, {rows[0][0]} to {rows[-1][0]}")


def load(path):
    """{fuel: {(state, week): (price, stations)}}"""
    out = {}
    with open(path, encoding="utf8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["fuel"], {})[r["state"], r["week"]] = float(r["price"]), int(r["stations"])
    return out


def log_change(old, new):
    return float(np.log((1 - old / 100) / (1 - new / 100)))


def load_doses(path=DOSES):
    """{dose name: {state: change in tax, R$ per litre}}"""
    with open(path, encoding="utf8") as f:
        rows = {r["state"]: {k: float(v) for k, v in r.items() if k != "state"} for r in csv.DictReader(f)}
    pick = lambda fn: {s: fn(r) for s, r in rows.items()}  # noqa: E731
    return {"cut": pick(lambda r: r["gasoline_rate_part"] + r["gasoline_base_part"]),
            "cut_rate": pick(lambda r: r["gasoline_rate_part"]),
            "cut_diesel": pick(lambda r: r["diesel_icms"]), "cut_ethanol": pick(lambda r: r["ethanol_icms"]),
            # The grocery study's yardstick: the log price change if the standard rate is passed on.
            "cut_formula": pick(lambda r: log_change(r["rate_before_2022"], r["rate_after_2022"])),
            "june": pick(lambda r: 1.22 - r["icms_may_2023"]),
            "spring": pick(lambda r: r["rate_points_2023"] / 100 * r["base_march_2023"])}


# --- estimate -----------------------------------------------------------------------------------

def weeks_from(first, n):
    start = dt.date.fromisoformat(first)
    return [(start + 7 * i * DAY).isoformat() for i in range(n)]


def change(prices, before, after, n_before=2, n_after=4):
    """{state: mean price in the weeks after minus mean price in the weeks before}"""
    out = {}
    for s in STATES.values():
        a = [prices[s, w][0] for w in weeks_from(before, n_before) if (s, w) in prices]
        b = [prices[s, w][0] for w in weeks_from(after, n_after) if (s, w) in prices]
        if a and len(b) >= max(1, n_after / 2):
            out[s] = np.mean(b) - np.mean(a)
    return out


def slope(y, x, controls=(), weights=None):
    """Coefficient on the first dose, with an intercept, over the states present in y."""
    states = sorted(y)
    X = np.column_stack([[x[s] for s in states], np.ones(len(states)), *[[c[s] for s in states] for c in controls]])
    Y = np.array([y[s] for s in states])
    if weights:
        root = np.sqrt([weights[s] for s in states])
        X, Y = X * root[:, None], Y * root
    return np.linalg.lstsq(X, Y, rcond=None)[0][0]


def interval(estimate, leave_out, controls=0):
    """95% range from the estimates that leave out one state each."""
    v = np.array(leave_out)
    n = len(v)
    se = np.sqrt((n - 1) / n * ((v - v.mean()) ** 2).sum())
    t = T975.get(n - 2 - controls, 2.09)
    return estimate, estimate - t * se, estimate + t * se, se


def without(d, *states):
    return {k: v for k, v in d.items() if k not in states}


def fit(y, x, controls=(), weights=None):
    return interval(slope(y, x, controls, weights),
                    [slope(without(y, s), x, controls, weights) for s in sorted(y)], len(controls))


def shuffle_p(y, x, n=10_000, seed=1):
    """How often shuffled doses give a slope at least as far from zero."""
    rng = np.random.default_rng(seed)
    states = sorted(y)
    Y, X = np.array([y[s] for s in states]), np.array([x[s] for s in states])
    Y, X = Y - Y.mean(), X - X.mean()
    b = abs(X @ Y)
    return (1 + sum(abs(rng.permutation(X) @ Y) >= b - 1e-12 for _ in range(n))) / (n + 1)


def gap(y1, x1, y2, x2):
    """Difference between two slopes, leaving the same state out of both."""
    states = sorted(set(y1) & set(y2))
    y1, y2 = ({s: y[s] for s in states} for y in (y1, y2))
    return interval(slope(y2, x2) - slope(y1, x1),
                    [slope(without(y2, s), x2) - slope(without(y1, s), x1) for s in states])


def false_dates(prices, x, first="2021-11-07", last="2022-06-12"):
    """The same calculation on every window that fits in the weeks when the tax was frozen."""
    out, start = [], dt.date.fromisoformat(first)
    while (start + 70 * DAY).isoformat() <= last:
        y = change(prices, start.isoformat(), (start + 49 * DAY).isoformat())
        out.append((start.isoformat(), slope(y, x), np.std(list(y.values()), ddof=1)))
        start += 7 * DAY
    return out


def by_week(prices, x, before, first=-12, last=16):
    """Slope for each week against the same two weeks before. Week 0 is the week of the change."""
    zero = dt.date.fromisoformat(before) + 14 * DAY
    out = []
    for k in range(first, last + 1):
        week = (zero + 7 * k * DAY).isoformat()
        y = change(prices, before, week, n_after=1)
        if len(y) > 20:
            out.append((k, week, *fit(y, x)[:3]))
    return out


def national_steps(prices, dates, first="2023-08-06"):
    """National average, weeks 1 and 2 after minus weeks -2 and -1 before, and how often that is beaten."""
    weeks = sorted({w for _, w in prices if w >= first})
    mean = {w: np.mean([prices[s, w][0] for s in STATES.values() if (s, w) in prices]) for w in weeks}
    steps = {}
    for w in weeks:
        around = [(dt.date.fromisoformat(w) + 7 * k * DAY).isoformat() for k in (-2, -1, 1, 2)]
        if all(a in mean for a in around):
            a = [mean[x] for x in around]
            steps[w] = (a[2] + a[3] - a[0] - a[1]) / 2
    return [(w, steps[w], np.mean([v >= steps[w] for v in steps.values()]), len(steps)) for w in dates]


# --- output -------------------------------------------------------------------------------------

def line(name, r, *more):
    print(f"| {name} | {r[0]:.2f} | {r[1]:.2f} to {r[2]:.2f} | " + "".join(f"{m} | " for m in more))


def report(folder):
    p, d = load(folder / "states.csv"), load_doses()
    y = {k: change(p["gasoline"], *w) for k, w in WINDOWS.items()}
    print("| Gasoline | Share passed on | 95% range | States | By chance |\n| --- | --- | --- | --- | --- |")
    for k in WINDOWS:
        line(k, fit(y[k], d[k]), len(y[k]), f"{shuffle_p(y[k], d[k]):.4f}")
    line("june minus cut", gap(y["cut"], d["cut"], y["june"], d["june"]))
    line("spring minus cut", gap(y["cut"], d["cut"], y["spring"], d["spring"]))
    print("\nMean price change, R$:", {k: round(float(np.mean(list(v.values()))), 2) for k, v in y.items()})
    print("\n| Placebo | Slope | 95% range |\n| --- | --- | --- |")
    diesel = {k: change(p["diesel"], *WINDOWS[k]) for k in WINDOWS}
    line("diesel on the gasoline cut, own tax fixed", fit(diesel["cut"], d["cut"], [d["cut_diesel"]]))
    line("diesel on the June 2023 rise", fit(diesel["june"], d["june"]))
    eth = change(p["ethanol"], *WINDOWS["cut"])
    line("ethanol on the gasoline cut, own tax fixed", fit(eth, d["cut"], [d["cut_ethanol"]]))
    fake = false_dates(p["gasoline"], d["cut"])
    s = np.array([f[1] for f in fake])
    print(f"\nFalse dates: {len(fake)} windows, slopes {s.min():.2f} to {s.max():.2f}, mean {s.mean():.2f}, "
          f"spread {s.std(ddof=1):.2f}; drift between states R${np.mean([f[2] for f in fake]):.3f}")
    for k in ("cut", "june"):
        print(f"\n| Week, {k} | Starts | Slope | 95% range |\n| --- | --- | --- | --- |")
        for w in by_week(p["gasoline"], d[k], WINDOWS[k][0]):
            print(f"| {w[0]} | {w[1]} | {w[2]:.2f} | {w[3]:.2f} to {w[4]:.2f} |")


def check(folder):
    p, d = load(folder / "states.csv"), load_doses()
    capitals = load(folder / "cities.csv")["gasoline"]
    gas = p["gasoline"]
    for k, w in WINDOWS.items():
        y = change(gas, *w)
        print(f"\n| {k} | Share | 95% range |\n| --- | --- | --- |")
        line("as planned", fit(y, d[k]))
        out = {s: slope(without(y, s), d[k]) for s in y}
        low, high = min(out, key=out.get), max(out, key=out.get)
        print(f"| one state out | {out[low]:.2f} without {low} | {out[high]:.2f} without {high} |")
        line("without Bahia and Amazonas", fit(without(y, "BA", "AM"), d[k]))
        stations = {s: np.mean([gas[s, v][1] for v in weeks_from(w[0], 2) if (s, v) in gas]) for s in y}
        line("weighted by stations", fit(y, d[k], weights=stations))
        c = change(capitals, *w)
        line(f"capitals only ({len(c)})", fit(c, d[k]))
        level = {s: np.mean([gas[s, v][0] for v in weeks_from(w[0], 2) if (s, v) in gas]) for s in y}
        line("price level before held fixed", fit(y, d[k], [level]))
        if k == "cut":
            line("rate part only as the dose", fit(y, d["cut_rate"]))


def extra(folder):
    """Checks added after the planned results were seen."""
    p, d = load(folder / "states.csv"), load_doses()
    gas, y = p["gasoline"], {k: change(p["gasoline"], *w) for k, w in WINDOWS.items()}
    print("| Same tax everywhere, Aug 2023 on | Windows | Spread of false slopes | As large as the estimate |")
    print("| --- | --- | --- | --- |")
    for k in WINDOWS:
        s = np.array([f[1] for f in false_dates(gas, d[k], "2023-08-06", "2026-12-20")])
        print(f"| {k} | {len(s)} | {s.std(ddof=1):.2f} | {np.mean(abs(s) >= abs(slope(y[k], d[k]))):.1%} |")
    print("\n| Added check | Share | 95% range |\n| --- | --- | --- |")
    diesel = {k: change(p["diesel"], *WINDOWS[k]) for k in ("cut", "june")}
    line("cut, gasoline minus diesel", fit({s: y["cut"][s] - diesel["cut"][s] for s in y["cut"]}, d["cut"],
                                           [d["cut_diesel"]]))
    line("cut, Roraima at 25%", fit(y["cut"], {**d["cut"], "RR": -0.72}))
    fell = [s for s, v in d["june"].items() if v < 0]
    line(f"June 2023 without {', '.join(fell)}", fit(without(y["june"], *fell), d["june"]))
    first = change(gas, WINDOWS["june"][0], "2023-06-04", n_after=1)
    line("June 2023, first week", fit(first, d["june"]))
    line("June 2023, first week, without them", fit(without(first, *fell), d["june"]))
    late = change(gas, WINDOWS["cut"][0], "2022-07-10", n_after=1)
    line("first week of the rise minus week of 10 July 2022", gap(late, d["cut"], first, d["june"]))
    logs = {k: (np.log(v[0]), v[1]) for k, v in gas.items()}
    line("cut, with the grocery study's yardstick", fit(change(logs, *WINDOWS["cut"]), d["cut_formula"]))
    print("\n| National rise, week of | Tax, R$ | Price, R$ | Weeks with a step this large |\n| --- | --- | --- | --- |")
    steps = national_steps(gas, ["2024-01-28", "2025-01-26", "2025-12-28"])
    for (week, step, rare, n), tax in zip(steps, (0.15, 0.10, 0.10)):
        print(f"| {week} | {tax:.2f} | {step:.2f} | {rare:.0%} of {n} |")


def chart(folder, out):
    """Two stacked panels: price change against tax change by state, and the share passed on by week."""
    p, d = load(folder / "states.csv"), load_doses()["cut"]
    y = change(p["gasoline"], *WINDOWS["cut"])
    weeks = by_week(p["gasoline"], d, WINDOWS["cut"][0], -6, 10)
    b, mean_x, mean_y = slope(y, d), np.mean(list(d.values())), np.mean(list(y.values()))
    e = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 800" role="img" font-size="14" '
         'font-family="system-ui, sans-serif" fill="#191919"><title>States that cut the gasoline tax more saw '
         'pump prices fall more, by about the same amount</title><rect width="420" height="800" fill="#ffffff"/>']
    text = lambda x, y, t, more="": e.append(f'<text x="{x:.1f}" y="{y:.1f}" {more}>{t}</text>')  # noqa: E731
    seg = lambda x1, y1, x2, y2, c, w=1, more="": e.append(  # noqa: E731
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{c}" stroke-width="{w}" {more}/>')
    grid, muted, blue = "#e1e0d9", 'fill="#666666"', "#257de0"
    text(16, 28, "Bigger tax cut, bigger fall at the pump", 'font-size="18" font-weight="600"')
    text(16, 50, "Gasoline, 27 Brazilian states, June to August 2022", muted)
    X = lambda v: 58 + (v - 0.55) / 0.75 * 340  # noqa: E731
    Y = lambda v: 84 + (2.5 - v) / 1.3 * 286  # noqa: E731
    for v in (1.4, 1.6, 1.8, 2.0, 2.2, 2.4):
        seg(58, Y(v), 398, Y(v), grid)
        text(50, Y(v) + 5, f"{v:.1f}", f'text-anchor="end" {muted}')
    for v in (0.6, 0.8, 1.0, 1.2):
        text(X(v), 392, f"{v:.1f}", f'text-anchor="middle" {muted}')
    text(58, 412, "Cut in the state tax, R$ per litre", muted)
    text(16, 78, "Fall in price, R$ per litre", muted)
    text(X(1.0), Y(1.45), "Line: best fit", muted)
    ends = [(v, -mean_y + b * (v + mean_x)) for v in (0.6, 1.26)]
    seg(X(ends[0][0]), Y(ends[0][1]), X(ends[1][0]), Y(ends[1][1]), blue, 2)
    for s in y:
        e.append(f'<circle cx="{X(-d[s]):.1f}" cy="{Y(-y[s]):.1f}" r="5" fill="{blue}" stroke="#ffffff" '
                 f'stroke-width="2"><title>{s}: tax {d[s]:.2f}, price {y[s]:.2f}</title></circle>')
    for s, dx, dy, anchor in (("RJ", 0, 20, "middle"), ("SP", 0, 20, "middle"), ("RR", 0, 20, "middle"),
                              ("BA", 0, -10, "middle"), ("MG", 0, 20, "middle"), ("AP", 0, 20, "middle")):
        text(X(-d[s]) + dx, Y(-y[s]) + dy, s, f'text-anchor="{anchor}" {muted}')
    text(16, 456, "It took about a month", 'font-size="18" font-weight="600"')
    text(16, 478, "Share of the cut that had reached the pump, by week", muted)
    X = lambda k: 66 + (k + 6) / 16 * 326  # noqa: E731
    Y = lambda v: 500 + (1.75 - v) / 2.4 * 230  # noqa: E731
    for v, name in ((0, "none"), (0.5, "half"), (1, "all"), (1.5, "150%")):
        seg(58, Y(v), 398, Y(v), "#c3c2b7" if v == 1 else grid)
        text(50, Y(v) + 5, name, f'text-anchor="end" {muted}')
    band = [(X(w[0]), Y(w[4])) for w in weeks] + [(X(w[0]), Y(w[3])) for w in reversed(weeks)]
    e.append(f'<polygon points="{" ".join(f"{a:.1f},{c:.1f}" for a, c in band)}" fill="{blue}" opacity="0.15"/>')
    path = " ".join(f"{X(w[0]):.1f},{Y(w[2]):.1f}" for w in weeks)
    e.append(f'<polyline points="{path}" fill="none" stroke="{blue}" stroke-width="2" stroke-linejoin="round"/>')
    seg(X(0), 500, X(0), 730, "#898781", 1, 'stroke-dasharray="3 3"')
    text(X(0) - 6, 514, "tax cut", f'text-anchor="end" {muted}')
    for k in (-5, 0, 5, 10):
        text(X(k), 750, "week 0" if k == 0 else k, f'text-anchor="middle" {muted}')
    text(16, 774, "Shaded: 95% range. Prices: ANP. Tax: energy ministry.", muted)
    text(16, 792, "Slope across states; the federal cut is not counted.", muted)
    out.write_text("\n".join([*e, "</svg>"]) + "\n", encoding="utf8")
    print(f"Saved {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["fetch", "report", "check", "extra", "chart"])
    parser.add_argument("--folder", type=Path, default=ROOT / "prices" / "anp")
    args = parser.parse_args()
    if args.command == "chart":
        chart(args.folder, ROOT / "assets" / "fuel-tax-pass-through.svg")
    else:
        {"fetch": fetch, "report": report, "check": check, "extra": extra}[args.command](args.folder)


if __name__ == "__main__":
    main()

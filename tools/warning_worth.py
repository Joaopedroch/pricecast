"""Measure in reais what a price warning is worth to a family that can stock up or swap foods.

Compares a ceiling (every price of the next three months is known) with past forecasts,
simple rules and a swap that needs no forecast. See docs/warning-worth.md.

    python tools/warning_worth.py fetch      # DIEESE, IBGE, Banco Central and Deral files
    python tools/warning_worth.py backtest   # past v2 forecasts, a few CPU minutes per capital
    python tools/warning_worth.py run        # every table, into docs/warning-worth.csv
    python tools/warning_worth.py chart      # assets/warning-worth.svg

Needs requirements-v2.txt. Prices stay in prices/, which Git ignores.
"""

import argparse
import csv
import json
import sys
from pathlib import Path
from urllib.request import urlopen

import conab_prices
import dieese_forecast as dieese

DATA = Path("prices/dieese-v2")
PAST = Path("prices/v2-backtest")
QUANTITIES = Path("prices/pof-8157.json")
WAGE = Path("prices/bcb-1619-minimum-wage.json")
QUANTITIES_URL = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/8157/periodos/2018/variaveis/1207"
    "?localidades=N2%5Ball%5D&classificacao=339%5B47558%5D%7C217%5Ball%5D"
)
WAGE_URL = (
    "https://api.bcb.gov.br/dados/serie/bcdata.sgs.1619/dados"
    "?formato=json&dataInicial=01/01/2005&dataFinal=31/12/2026"
)
IPCA = Path("prices/ipca-7060.json")
IPCA_URL = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/202001-202612/variaveis/63"
    "?localidades=N7%5Ball%5D%7CN6%5Ball%5D&classificacao=315%5B107617,7355%5D"
)

# Months a food can wait at home. Ground coffee in a plain bag keeps for about three months
# from roasting, and part of that has gone by the time it is sold.
KEEPS = {"Arroz": 3, "Feijão": 3, "Óleo": 3, "Açúcar": 3, "Farinha": 3, "Café": 2}
WEIGHT = {"Óleo": 0.9}  # kg per unit, when it is not 1.
FREEZER = {**KEEPS, "Leite": 3, "Carne": 3}  # Long-life milk, and beef for a family with a freezer.
V2 = {"Rice": "Arroz", "Soybean oil": "Óleo", "Sugar": "Açúcar", "Coffee": "Café"}
FAMILY = 4
ADULTS = 3  # DIEESE counts two adults and two children as three adults.
CASH, STORE = 0.05, 40  # Share of the minimum wage tied up in stock, and kg.
FIRST, LAST = "2017-02", "2026-11"  # Months eaten.
START = "2016-11"  # First month in which a rule may buy ahead.

# kcal and g of protein per kg. TACO 4th edition, except milk (USDA), which TACO leaves blank.
# Chicken and eggs are bought with bones and shells: 68% and 88% can be eaten (USDA).
FOOD_VALUE = {
    "Frango": (0.68 * 2260, 0.68 * 164), "Ovos": (0.88 * 1430, 0.88 * 130),
    "Arroz": (3580, 72), "Pão": (3000, 80), "Batata": (640, 18), "Feijão": (3290, 200),
    "Carne": (1690, 212), "Leite": (610, 32), "trigo": (3600, 98), "mandioca": (3610, 16),
}
GROUPS = {"staples": ("Arroz", "Farinha", "Pão", "Batata"), "protein": ("Carne", "Leite", "Feijão")}
WIDER = {"protein with chicken and eggs": ("Carne", "Leite", "Feijão", "Frango", "Ovos")}
WIDER_FIRST = "2021-01"  # The IPCA table starts in 2020, and the usual price needs a year.
EGGS = 1000 / 57  # Large eggs in a kilogram. Conab gives the price of one.

NORTHEAST = {"aracaju", "fortaleza", "joao-pessoa", "natal", "recife", "salvador"}
REGION = {
    **dict.fromkeys(NORTHEAST, "Nordeste"), "belem": "Norte",
    **dict.fromkeys(("belo-horizonte", "rio-de-janeiro", "sao-paulo", "vitoria"), "Sudeste"),
    **dict.fromkeys(("curitiba", "florianopolis", "porto-alegre"), "Sul"),
    **dict.fromkeys(("brasilia", "goiania"), "Centro-Oeste"),
}
# POF product codes. The meat price is a leaner cut than most of the beef in this list.
POF = {
    "Arroz": ("1.1.1 ", "1.1.2 "), "Feijão": tuple(f"1.2.{k} " for k in range(1, 9)),
    "Óleo": ("14.1.5 ", "14.1.6 "), "Açúcar": ("12.1 ",), "Café": ("15.3.1 ",), "Pão": ("6.1.7 ",),
    "Batata": ("2.3.5 ", "2.3.6 "), "Carne": ("7.1 ", "7.2 ", "7.3 "), "Leite": ("11.1.3 ", "11.1.4 "),
    "Frango": ("10.1 ",), "Ovos": ("10.2 ",),
}
# Price areas in IPCA. Natal, João Pessoa and Florianópolis have none.
AREA = {
    "aracaju": "Aracaju", "belem": "Belém", "belo-horizonte": "Belo Horizonte", "brasilia": "Brasília",
    "curitiba": "Curitiba", "fortaleza": "Fortaleza", "goiania": "Goiânia", "porto-alegre": "Porto Alegre",
    "recife": "Recife", "rio-de-janeiro": "Rio de Janeiro", "salvador": "Salvador", "sao-paulo": "São Paulo",
    "vitoria": "Grande Vitória",
}
# DIEESE ration for one adult and month, from Decree-Law 399 of 1938. Oil is one 900 ml bottle.
RATION = {
    "Sudeste": dict(Arroz=3, Feijão=4.5, Óleo=1, Açúcar=3, Farinha=1.5, Café=0.6),
    "Nordeste": dict(Arroz=3.6, Feijão=4.5, Óleo=1, Açúcar=3, Farinha=3, Café=0.3),
}
RATION["Norte"] = RATION["Nordeste"]
RATION["Sul"] = RATION["Centro-Oeste"] = RATION["Sudeste"]


def shift(month, steps):
    year, number = map(int, month.split("-"))
    year, number = divmod(year * 12 + number - 1 + steps, 12)
    return f"{year:04}-{number + 1:02}"


def month_range(first, last):
    months = [first]
    while months[-1] < last:
        months.append(shift(months[-1], 1))
    return months


# --- Buying ahead -----------------------------------------------------------------------------


def simulate(prices, need, signal, cash=None, store=None, keeps=KEEPS, together=False, shelf=None):
    """Follow one family that fills its cupboard when a signal is on.

    `prices` maps food to a list by month, `need` maps food to the amount eaten each month and
    `signal(food, t)` returns a strength, or None or 0 for "buy what you need". `cash` is a list
    of reais that may sit in stock at the end of each month. The oldest stock is eaten first.
    Foods with the strongest signal are bought first or, with `together`, in equal proportion.
    `shelf` holds the prices paid for stock, if they differ from the average of the month.
    Returns the price paid for the food eaten in each month.
    """
    foods, shelf = list(need), shelf or prices
    stock = {f: [] for f in foods}  # Each lot is [amount, price paid], oldest first.
    paid = []
    for t in range(len(prices[foods[0]])):
        bill = 0.0
        for f in foods:
            missing = need[f]
            while missing > 1e-12 and stock[f]:
                lot = stock[f][0]
                used = min(missing, lot[0])
                bill += used * lot[1]
                lot[0] -= used
                missing -= used
                if lot[0] <= 1e-12:
                    stock[f].pop(0)
            bill += missing * prices[f][t]
        paid.append(bill)
        strength = {f: signal(f, t) or 0 for f in foods}
        wanted = {
            f: max(0.0, keeps[f] * need[f] - sum(lot[0] for lot in stock[f]))
            for f in sorted(foods, key=lambda f: -strength[f])
            if strength[f] > 0
        }
        money = float("inf") if cash is None else cash[t] - sum(a * p for s in stock.values() for a, p in s)
        room = float("inf") if store is None else store - sum(WEIGHT.get(f, 1) * lot[0] for f in foods for lot in stock[f])
        money, room = max(0.0, money), max(0.0, room)
        if together and wanted:
            value = sum(a * shelf[f][t] for f, a in wanted.items())
            weight = sum(a * WEIGHT.get(f, 1) for f, a in wanted.items())
            part = min(1.0, money / value if value else 1.0, room / weight if weight else 1.0)
            wanted = {f: a * part for f, a in wanted.items()}
        for f, amount in wanted.items():
            amount = min(amount, money / shelf[f][t], room / WEIGHT.get(f, 1))
            if amount > 1e-12:
                stock[f].append([amount, shelf[f][t]])
                money -= amount * shelf[f][t]
                room -= amount * WEIGHT.get(f, 1)
    return paid


def ceiling(prices, need, cash=None, store=None, keeps=KEEPS, interest=0.0):
    """Cheapest way to eat the same food with every price known, by linear programming.

    `interest` is the monthly cost of the money held in stock. Returns the cost, with that
    interest, of the food eaten in each month.
    """
    import numpy as np
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    months = len(prices[next(iter(need))])
    plans = [(f, s, t) for f in need for t in range(months) for s in range(max(0, t - keeps[f]), t + 1)]
    cost = np.array([prices[f][s] * (1 + interest) ** (t - s) for f, s, t in plans])
    names = {key: k for k, key in enumerate((f, t) for f in need for t in range(months))}
    eaten = coo_matrix((np.ones(len(plans)), ([names[f, t] for f, _, t in plans], range(len(plans)))))
    amounts = np.array([need[f] for f, _ in names])
    rows, columns, values, limits = [], [], [], []
    held = {}
    for k, (f, s, t) in enumerate(plans):
        for m in range(s, t):
            held.setdefault(m, []).append(k)
    for limit, weigh in ((cash, lambda f, s: prices[f][s]), (store, lambda f, s: WEIGHT.get(f, 1))):
        if limit is None:
            continue
        for m, ks in held.items():
            rows += [len(limits)] * len(ks)
            columns += ks
            values += [weigh(*plans[k][:2]) for k in ks]
            limits.append(limit[m] if isinstance(limit, list) else limit)
    bounds = coo_matrix((values, (rows, columns)), shape=(len(limits), len(plans))).tocsr() if limits else None
    result = linprog(cost, A_ub=bounds, b_ub=limits or None, A_eq=eaten.tocsr(), b_eq=amounts, method="highs")
    if result.status:
        raise RuntimeError(result.message)
    paid = np.zeros(months)
    for k, (_, _, t) in enumerate(plans):
        paid[t] += result.x[k] * cost[k]
    return paid.tolist()


def lowest_in_window(prices, need, keeps=KEEPS, interest=0.0):
    """The same ceiling without limits, computed directly as a check."""
    return [
        sum(
            amount * min(prices[f][s] * (1 + interest) ** (t - s) for s in range(max(0, t - keeps[f]), t + 1))
            for f, amount in need.items()
        )
        for t in range(len(prices[next(iter(need))]))
    ]


# --- Swapping inside a food group -------------------------------------------------------------


def swap(price, usual, amount, value, most=0.25, signal=None, ignore=0.0):
    """Move part of a group's food toward what is cheap against its own usual price.

    Arguments map food to number. `value` gives (kcal, protein) per unit. Calories and protein
    may not fall and today's bill may not rise. `signal` replaces today's price divided by the
    usual one, and gaps up to `ignore` count as none. With `usual` None the target is simply the
    lowest bill. Returns the changes.
    """
    from scipy.optimize import linprog

    foods = list(amount)
    if usual is None:
        goal = [price[f] for f in foods]
    else:
        if signal is None:
            signal = {f: price[f] / usual[f] for f in foods}
        # What each food would cost if the whole group had moved together.
        general = sum(amount[f] * price[f] for f in foods) / sum(amount[f] * price[f] / signal[f] for f in foods)
        gaps = [1 - general / signal[f] for f in foods]
        goal = [price[f] * gap if abs(gap) > max(ignore, 1e-9) else 0.0 for f, gap in zip(foods, gaps)]
        if not any(goal):
            return dict.fromkeys(foods, 0.0)
    rows = [[-value[f][0] / 1000 for f in foods], [-value[f][1] / 100 for f in foods], [price[f] for f in foods]]
    result = linprog(goal, A_ub=rows, b_ub=[0, 0, 0], bounds=[(-most * amount[f], most * amount[f]) for f in foods])
    if result.status:
        raise RuntimeError(result.message)
    return dict(zip(foods, result.x))


# --- Data -------------------------------------------------------------------------------------


def quantities(path=QUANTITIES):
    """Amount of each food per person and year, by region, for the lowest income class."""
    found = {}
    for block in json.loads(Path(path).read_text(encoding="utf-8"))[0]["resultados"]:
        name = next(n for c in block["classificacoes"] if c["id"] == "217" for n in c["categoria"].values())
        for series in block["series"]:
            text = series["serie"]["2018"]
            found[series["localidade"]["nome"], name] = float(text) if text not in ("-", "...", "X", "..") else 0.0
    result = {}
    for region in set(REGION.values()):
        flour = "5.1.1 " if region in ("Norte", "Nordeste") else "5.1.3 "
        result[region] = {
            food: sum(v for (place, name), v in found.items() if place == region and name.startswith(codes))
            for food, codes in {**POF, "Farinha": (flour,)}.items()
        }
        result[region]["Óleo"] /= 0.9  # Bottles of 900 ml. IBGE counts a liter as a kilogram.
    return result


def load_prices(city):
    """Prices by food and month from 2005-01. A gap repeats the last price and is counted."""
    table = dieese.parse_dieese_html((DATA / f"{city}.html").read_text(encoding="utf-8", errors="replace"))
    months, filled = month_range(min(table), max(table)), 0
    prices = {}
    for food in dieese.COLS:
        series = []
        for month in months:
            price = table.get(month, {}).get(food)
            if price is None and series and series[-1] is not None:
                price, filled = series[-1], filled + 1
            series.append(price)
        prices[food] = series
    return months, prices, filled


def load_past(city):
    """{food: {month made: (forecast / price then, chance of a 10% rise)}} from the v2 backtest."""
    past = {food: {} for food in V2.values()}
    with open(PAST / f"{city}.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["product"] in V2:
                chance = float(row["prob"]) if row["prob"] else None
                past[V2[row["product"]]][row["made"]] = (float(row["forecast"]) / float(row["today"]), chance)
    return past


def chicken_and_eggs(city, months, copies="prices/conab"):
    """Price per kg of whole chicken and eggs: IBGE's monthly changes, at the level Conab found in 2026."""
    if city not in AREA:
        return {}
    code = {"aracaju": "SE", "belem": "PA", "belo-horizonte": "MG", "brasilia": "DF", "curitiba": "PR", "fortaleza": "CE",
            "goiania": "GO", "porto-alegre": "RS", "recife": "PE", "rio-de-janeiro": "RJ", "salvador": "BA",
            "sao-paulo": "SP", "vitoria": "ES"}[city]
    shelf = {}
    for _, rows in conab_prices.load(copies):
        shelf |= {(r["id"], r["month"]): float(r["price"]) for r in rows if r["uf"] == code and r["month"] >= "2026-01"}
    prices = {}
    for block in json.loads(IPCA.read_text(encoding="utf-8"))[0]["resultados"]:
        name = next(iter(block["classificacoes"][0]["categoria"].values()))
        food, product, unit = ("Frango", "6140", 1) if "Frango" in name else ("Ovos", "11167", EGGS)
        changes = next(x["serie"] for x in block["series"] if x["localidade"]["nome"].startswith(AREA[city]))
        level, index = 1.0, {}
        for month, change in sorted((m, c) for m, c in changes.items() if c != "..."):
            level *= 1 + float(change) / 100
            index[f"{month[:4]}-{month[4:]}"] = level
        both = [(shelf[product, m] * unit, index[m]) for m in index if (product, m) in shelf]
        scale = sum(a for a, _ in both) / sum(b for _, b in both)
        prices[food] = [index[m] * scale if m in index else None for m in months]
    return prices


# --- Signals. Each returns signal(food, t), with t counted from the first month of `prices` ----


def signals(months, prices, past, change, late=True, shelf=None):
    """Every rule. With `late`, a rule in month t knows published prices only up to t-1.

    `shelf` holds the prices that the family sees when it decides, if not the month's average.
    """
    shelf = shelf or prices
    lag = 1 if late else 0
    ahead = 3 - lag

    def rise(forecast, f, t):
        return forecast / shelf[f][t] - 1

    def v2(f, t):
        found = past.get(f, {}).get(months[t - lag])
        return rise(found[0] * prices[f][t - lag], f, t) if found else None

    def warning(f, t):
        found = past.get(f, {}).get(months[t - lag])
        return found[1] if found and found[1] is not None and found[1] >= dieese.WATCH_THRESHOLD else None

    def common(f, t):
        return rise(prices[f][t - lag] * change[f][t - lag], f, t)

    def last_year(f, t):
        return rise(prices[f][t + ahead - 12], f, t)

    def season(f, t):
        logs = [prices[f][s + ahead] / prices[f][s] - 1 for s in range(t - 12, -1, -12)]
        return sum(logs) / len(logs) if len(logs) >= 5 else None

    def cheap(f, t):
        return sum(prices[f][t - 12 : t]) / 12 / shelf[f][t] - 1

    def perfect_warning(f, t):
        if t + 3 >= len(months):
            return None
        return prices[f][t + 3] / prices[f][t] - 1 if dieese.exact_jump(prices[f][t + 3], prices[f][t]) else None

    return {
        "v2 forecast": v2, "v2 warning": warning, "Common change": common, "Last year": last_year,
        "Season": season, "Always full": lambda f, t: 1.0, "Buy when cheap": cheap,
        "Perfect 10% warning": perfect_warning,
    }


def slide(past, steps):
    """Give each month the forecast made `steps` months away, going round at the end."""
    moved = {}
    for f, made in past.items():
        keys = sorted(m for m in made if made[m][1] is not None)
        moved[f] = {m: made[keys[(k + steps) % len(keys)]] for k, m in enumerate(keys)}
    return moved


# --- The test ---------------------------------------------------------------------------------


class Family:
    """One family in one capital: prices, amounts and limits, from START to LAST."""

    def __init__(self, city, eaten, wages, ration=False):
        self.city, self.region = city, REGION[city]
        self.all_months, self.prices, self.filled = load_prices(city)
        self.prices |= chicken_and_eggs(city, self.all_months)
        self.start = self.all_months.index(START)
        self.first = self.all_months.index(FIRST)
        self.wage = [wages[m] for m in self.all_months]
        self.basket = [ADULTS * p for p in self.prices["Cesta"]]
        yearly = eaten[self.region]
        self.month = {f: yearly[f] * FAMILY / 12 for f in yearly}
        if ration:
            self.month.update({f: ADULTS * v for f, v in RATION[self.region].items()})
        try:
            self.past = load_past(city)
        except FileNotFoundError:
            self.past = {}
        self.steady = {}  # Average change of each food in the latest call of swaps().

    def bill(self, foods, first=None):
        first = self.first if first is None else first
        return [sum(self.month[f] * self.prices[f][t] for f in foods) for t in range(first, len(self.all_months))]

    def saved(self, foods, paid, first=None):
        """Reais saved in each month eaten. `paid` ends in the last month."""
        usual = self.bill(foods, first)
        return [b - p for b, p in zip(usual, paid[-len(usual):])]

    def money(self, share, start):
        return None if share is None else [share * w for w in self.wage[start:]]

    def best(self, foods, cash=CASH, store=STORE, interest=0.0, start=None, keeps=KEEPS):
        start = self.start if start is None else start
        prices = {f: self.prices[f][start:] for f in foods}
        return ceiling(prices, {f: self.month[f] for f in foods}, self.money(cash, start), store, keeps, interest)

    def early(self, day=8):
        """Rough prices on a day of the month, on a line between the averages of two months."""
        part = (day + 15) / 30
        return {f: [None, *(a + part * (b - a) for a, b in zip(self.prices[f], self.prices[f][1:]))] for f in KEEPS}

    def follow(self, foods, signal, cash=CASH, store=STORE, together=False, shelf=None):
        prices = {f: self.prices[f][self.start:] for f in foods}
        shelf = shelf and {f: shelf[f][self.start:] for f in foods}
        need = {f: self.month[f] for f in foods}
        moved = lambda f, t: signal(f, t + self.start)
        return simulate(prices, need, moved, self.money(cash, self.start), store, together=together, shelf=shelf)

    def swaps(self, most=0.25, steps=0, cheapest="", groups=GROUPS, first=None, ignore=0.0):
        """Monthly saving from swaps, and the part due to timing, added over the groups."""
        self.steady = {}
        months = range(self.first if first is None else self.all_months.index(first), len(self.all_months))
        total, timing = [0.0] * len(months), [0.0] * len(months)
        for group in groups.values():
            foods = [f for f in group if self.prices[f][months[0]] is not None]
            flour = "mandioca" if self.region in ("Norte", "Nordeste") else "trigo"
            value = {f: FOOD_VALUE[flour if f == "Farinha" else f] for f in foods}
            amount = {f: self.month[f] for f in foods}
            usual = {f: [sum(self.prices[f][t - 12 : t]) / 12 for t in months] for f in foods}
            ratio = {f: [self.prices[f][t] / u for t, u in zip(months, usual[f])] for f in foods}
            moves = []
            for k, t in enumerate(months):
                price = {f: self.prices[f][t] for f in foods}
                if cheapest:  # At today's prices, or at the usual ones for a family that never looks.
                    known = price if cheapest == "today" else {f: usual[f][k] for f in foods}
                    moves.append(swap(known, None, amount, value, most))
                else:
                    told = {f: ratio[f][(k + steps) % len(months)] for f in foods}
                    moves.append(swap(price, {f: usual[f][k] for f in foods}, amount, value, most, told, ignore))
            steady = {f: sum(m[f] for m in moves) / len(moves) for f in foods}
            self.steady |= {f: steady[f] / amount[f] for f in foods}
            for k, t in enumerate(months):
                total[k] -= sum(moves[k][f] * self.prices[f][t] for f in foods)
                timing[k] -= sum((moves[k][f] - steady[f]) * self.prices[f][t] for f in foods)
        return total, timing


class Table:
    """Turns monthly savings into reais a year at the latest 12 months' prices."""

    def __init__(self, draws=2000, seed=0):
        import numpy as np

        self.np = np
        self.random = np.random.default_rng(seed)
        self.draws, self.rows, self.saved = draws, [], {}

    def reais(self, families, saved):
        """Savings of each family and month, in reais a year of the latest 12 months."""
        np = self.np
        basket = np.array([f.basket[-len(saved[0]):] for f in families])
        now = np.array([[12 * np.mean(f.basket[-12:])] for f in families])
        return np.array(saved) / basket * now

    def interval(self, values, block=12):
        """90% interval: blocks of months shared by every capital, and capitals drawn again."""
        np = self.np
        cities, months = values.shape
        means = []
        for _ in range(self.draws):
            starts = self.random.integers(0, months - block + 1, -(-months // block))
            chosen = np.concatenate([np.arange(s, s + block) for s in starts])[:months]
            means.append(values[self.random.integers(0, cities, cities)][:, chosen].mean())
        return np.percentile(means, [5, 95])

    def add(self, setting, name, foods, families, saved):
        np = self.np
        values = self.reais(families, saved)
        saved = np.array(saved)
        size = saved.shape[1]
        wage = np.array([f.wage[-size:] for f in families])
        basket = np.array([f.basket[-size:] for f in families])
        bill = np.array([f.bill(foods, 0)[-size:] if foods else f.basket[-size:] for f in families])
        low, high = self.interval(values)
        years = saved[:, size % 12 :].reshape(len(saved), -1, 12).sum(2)
        yearly = values[:, size % 12 :].reshape(len(saved), -1, 12).mean((0, 2))  # All capitals, years to November.
        self.saved[setting, name] = values
        self.rows.append(
            {
                "setting": setting, "rule": name, "capitals": len(families), "months": size, "reais_a_year": f"{values.mean():.1f}",
                "low90": f"{low:.1f}", "high90": f"{high:.1f}",
                "pct_of_these_foods": f"{100 * (saved / bill).mean():.2f}" if foods else "",
                "pct_of_family_basket": f"{100 * (saved / basket).mean():.3f}",
                "pct_of_minimum_wage": f"{100 * (saved / wage).mean():.3f}",
                "months_worse_pct": f"{100 * (saved < -0.005).mean():.1f}",
                "years_worse_pct": f"{100 * (years < -0.005).mean():.1f}",
                "worst_year_reais": f"{yearly.min():.1f}", "best_year_reais": f"{yearly.max():.1f}",
                "without_best_year": f"{(yearly.sum() - yearly.max()) / (len(yearly) - 1):.1f}",
                "lowest_capital": f"{values.mean(1).min():.1f}", "highest_capital": f"{values.mean(1).max():.1f}",
            }
        )
        print(setting, "|", name, "|", *list(self.rows[-1].values())[4:], flush=True)

    def compare(self, a, b, name):
        """Difference between two rows, over the same draws of months and capitals."""
        values = self.saved[a] - self.saved[b]
        low, high = self.interval(values)
        self.rows.append(
            {"setting": "difference", "rule": name, "reais_a_year": f"{values.mean():.1f}", "low90": f"{low:.1f}", "high90": f"{high:.1f}"}
        )
        print("difference |", name, "|", f"{values.mean():.1f} ({low:.1f} to {high:.1f})", flush=True)

    def write(self, path):
        with open(path, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(self.rows[0]), lineterminator="\n", restval="")
            writer.writeheader()
            writer.writerows(self.rows)


def common_changes(families):
    """Median one-month change across the capitals, as in forecast_capitals.py."""
    from statistics import median

    size = len(families[0].all_months)
    return {
        f: [1.0] + [median(x.prices[f][t] / x.prices[f][t - 1] for x in families) for t in range(1, size)]
        for f in KEEPS
    }


def mean_rows(many):
    """Average of several lists of savings, family by family and month by month."""
    return [[sum(v) / len(v) for v in zip(*rows)] for rows in zip(*many)]


def run(cities, out, slides=20):
    eaten = quantities()
    wages = {r["data"][6:] + "-" + r["data"][3:5]: float(r["valor"]) for r in json.loads(WAGE.read_text())}
    six, four = tuple(KEEPS), tuple(V2.values())
    table = Table()
    for ration, label in ((False, "bought"), (True, "ration")):
        families = [Family(c, eaten, wages, ration) for c in cities]
        change = common_changes(families)
        if not ration:
            print("gaps filled:", {x.city: x.filled for x in families if x.filled})
            for x in families:
                print(x.city, "monthly bill of the six foods", round(sum(x.bill(six)[-12:]) / 12, 1),
                      "basket", round(sum(x.basket[-12:]) / 12), "kg", {f: round(x.month[f], 2) for f in x.month})

        def add(setting, name, foods, group, plan, first=None):
            table.add(setting, name, foods, group, [x.saved(foods, plan(x), first) for x in group])

        # The ceiling, its limits and its check.
        main = f"{label}, six foods"
        add(main, "Ceiling", six, families, lambda x: x.best(six))
        for x in families:
            direct = lowest_in_window({f: x.prices[f][x.start:] for f in six}, {f: x.month[f] for f in six})
            assert max(abs(a - b) for a, b in zip(direct, x.best(six, None, None))) < 1e-6, x.city
        add(main, "Ceiling, no limits", six, families, lambda x: x.best(six, None, None))
        for cash in (0.025, 0.10):
            add(main, f"Ceiling, cash {cash:.1%} of the wage", six, families, lambda x: x.best(six, cash))
        for interest in (0.02, 0.06):
            add(main, f"Ceiling, money costs {interest:.0%} a month", six, families, lambda x: x.best(six, interest=interest))
        old = families[0].all_months.index("2005-10")
        add(main, "Ceiling, 2006 on", six, families, lambda x: x.best(six, start=old), old + 3)
        add(main, "Ceiling, 2006 on, no limits", six, families, lambda x: x.best(six, None, None, start=old), old + 3)
        if not ration:
            add(main, "Ceiling, with long-life milk and frozen beef", tuple(FREEZER), families,
                lambda x: x.best(tuple(FREEZER), store=None, keeps=FREEZER))
            add(main, "Ceiling, with long-life milk and frozen beef, no limits", tuple(FREEZER), families,
                lambda x: x.best(tuple(FREEZER), None, None, keeps=FREEZER))

        # Rules. v2 has no forecast for beans and flour, so it is compared on four foods.
        tested = [x for x in families if x.past]
        for foods, group, count in ((six, families, "six foods"), (four, tested, "four foods")):
            for when in ("", ", bought on day 8", ", no delay"):
                late, setting = when != ", no delay", f"{label}, {count}{when}"
                shelves = {x.city: x.early() if "day" in when else None for x in group}
                if not when and count == "four foods":
                    add(setting, "Ceiling", foods, group, lambda x: x.best(foods))
                rules = {x.city: signals(x.all_months, x.prices, x.past, change, late, shelves[x.city]) for x in group}
                for name in rules[group[0].city]:
                    if (name.startswith("v2") and count == "six foods") or (name.startswith("Perfect") and when):
                        continue
                    add(setting, name, foods, group,
                        lambda x: x.follow(foods, rules[x.city][name], together=name == "Always full", shelf=shelves[x.city]))
        # Placebo: the same forecasts at the wrong time.
        setting = f"{label}, four foods"
        made = sum(chance is not None for _, chance in tested[0].past["Arroz"].values())
        for name in ("v2 forecast", "v2 warning"):
            many = []
            for k in range(slides):
                steps = 12 + round(k * (made - 24) / (slides - 1))
                many.append([
                    x.saved(four, x.follow(four, signals(x.all_months, x.prices, slide(x.past, steps), change)[name]))
                    for x in tested
                ])
            table.add(setting, f"Placebo of {name}", four, tested, mean_rows(many))
            table.compare((setting, name), (setting, f"Placebo of {name}"), f"{label}: {name} minus placebo")
        for other in ("Always full", "Buy when cheap", "Season", "Common change", "Ceiling"):
            table.compare((setting, "v2 forecast"), (setting, other), f"{label}: v2 forecast minus {other}")
        if ration:
            continue

        def add_swap(name, group, *tries, parts=(0, 1), **options):
            tries = [[x.swaps(**{**options, **t}) for x in group] for t in tries or ({},)]
            foods = sorted({f for x in group for f in x.steady})
            moved = {f: [x.steady[f] for x in group if f in x.steady] for f in foods}
            print(name, "average change", {f: f"{100 * sum(v) / len(v):+.0f}%" for f, v in moved.items()})
            for part in parts:
                ending = (name, f"{name}, timing part")[part]
                table.add("swap", ending, None, group, mean_rows([[x[part] for x in rows] for rows in tries]))

        def wrong_times(months):
            return [{"steps": 12 + round(k * (months - 24) / 5)} for k in range(6)]

        months = len(families[0].all_months) - families[0].first
        for most in (0.25, 0.10, 0.50):
            add_swap(f"Swap up to {most:.0%}", families, most=most)
        add_swap("Swap up to 25%, only for gaps over 10%", families, ignore=0.10)
        for name, foods in GROUPS.items():
            add_swap(f"Swap up to 25%, {name}", families, groups={name: foods})
        for name, prices in (("Lowest bill at today's prices, up to 25%", "today"), ("Lowest bill at last year's prices, up to 25%", "usual")):
            add_swap(name, families, parts=(0,), cheapest=prices)
        table.compare(*[("swap", f"Lowest bill at {x} prices, up to 25%") for x in ("today's", "last year's")],
                      "lowest bill: today's prices minus last year's")
        add_swap("Placebo of swap up to 25%", families, *wrong_times(months))
        table.compare(("swap", "Swap up to 25%"), ("swap", "Placebo of swap up to 25%"), "swap minus placebo")
        table.compare(("swap", "Swap up to 25%"), (main, "Ceiling"), "swap minus ceiling")
        wide = [x for x in families if "Frango" in x.prices]
        for name, groups in (("protein, 2021 on", {"protein": GROUPS["protein"]}), ("protein with chicken and eggs, 2021 on", WIDER)):
            options = dict(groups=groups, first=WIDER_FIRST)
            add_swap(f"Swap up to 25%, {name}", wide, **options)
            add_swap(f"Placebo of swap up to 25%, {name}", wide, *wrong_times(71), **options)
    table.write(out)
    return table


def draw(results, out):
    """One row per rule: the saving, its 90% interval, and the price of nothing at zero."""
    with open(results, encoding="utf-8", newline="") as handle:
        found = {(r["setting"], r["rule"]): r for r in csv.DictReader(handle)}
    four = "bought, four foods"
    rows = [
        ("Every price known in advance", found[four, "Ceiling"], "#1f5f8b"),
        ("Every 10% rise known in advance", found[four, "Perfect 10% warning"], "#1f5f8b"),
        ("PriceCast v2 forecast", found[four, "v2 forecast"], "#c4501b"),
        ("PriceCast v2 warning", found[four, "v2 warning"], "#c4501b"),
        ("Change seen in all capitals", found[four, "Common change"], "#6b6b6b"),
        ("Usual change of the season", found[four, "Season"], "#6b6b6b"),
        ("Cupboard always full", found[four, "Always full"], "#6b6b6b"),
        ("Stock up when cheap", found[four, "Buy when cheap"], "#6b6b6b"),
    ]
    low = min(float(r["low90"]) for _, r, _ in rows)
    high = max(float(r["high90"]) for _, r, _ in rows)
    low, high = 10 * (low // 10), 10 * -(-high // 10)
    place = lambda v: 24 + (v - low) / (high - low) * 412
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 {150 + 46 * len(rows)}" '
        'font-family="Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">',
        '<title id="t">What buying ahead saves a family of four in a year</title>',
        '<desc id="d">' + ". ".join(f'{n}: {r["reais_a_year"]} reais, {r["low90"]} to {r["high90"]}' for n, r, _ in rows) + ".</desc>",
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="24" y="30" font-size="18" font-weight="bold" fill="#1a1a1a">What buying ahead saves a family of four</text>',
        '<text x="24" y="52" font-size="14" fill="#444">Reais a year: rice, oil, sugar and coffee. Bars: 90% range</text>',
    ]
    bottom = 78 + 46 * len(rows)
    step = 10 if high - low <= 70 else 20
    for tick in range(int(low), int(high) + 1, step):
        x = place(tick)
        parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="66" y2="{bottom}" stroke="{"#1a1a1a" if tick == 0 else "#e2e2e2"}"/>')
        parts.append(f'<text x="{x:.1f}" y="{bottom + 18}" font-size="13" text-anchor="middle" fill="#444">{str(tick).replace("-", "\u2212")}</text>')
    for k, (name, row, color) in enumerate(rows):
        y, value = 84 + 46 * k, float(row["reais_a_year"])
        parts.append(f'<text x="24" y="{y}" font-size="14" fill="#1a1a1a" stroke="#fff" stroke-width="4" paint-order="stroke">{name}: '
                     f'<tspan font-weight="bold">{value:.0f}</tspan></text>'.replace(">-", ">\u2212"))
        a, b, c = place(float(row["low90"])), place(float(row["high90"])), place(value)
        parts.append(f'<line x1="{a:.1f}" x2="{b:.1f}" y1="{y + 15}" y2="{y + 15}" stroke="{color}" stroke-width="4" stroke-opacity="0.45"/>')
        parts.append(f'<circle cx="{c:.1f}" cy="{y + 15}" r="6" fill="{color}"/>')
    year = float(found["swap", "Lowest bill at today's prices, up to 25%"]["reais_a_year"])
    parts.append(f'<text x="24" y="{bottom + 44}" font-size="14" fill="#1a1a1a">Off this chart: the cheapest swaps with the same</text>')
    parts.append(f'<text x="24" y="{bottom + 62}" font-size="14" fill="#1a1a1a">calories and protein save about {year:.0f} reais a year.</text>')
    Path(out).write_text("\n".join([*parts, "</svg>\n"]), encoding="utf-8")


def fetch():
    QUANTITIES.parent.mkdir(exist_ok=True)
    for path, url in ((QUANTITIES, QUANTITIES_URL), (WAGE, WAGE_URL), (IPCA, IPCA_URL)):
        path.write_bytes(urlopen(url, timeout=120).read())
    cities, products = dieese.list_dieese_capitals()
    for number, name, _ in cities:
        dieese.fetch_city_html(number, products, DATA / f"{dieese.slugify(name)}.html")
    dieese.fetch_upstream(DATA)
    conab_prices.fetch(conab_prices.URL, "prices/conab")


def backtest(cities, jobs):
    PAST.mkdir(parents=True, exist_ok=True)
    for city in cities:
        rows = dieese.backtest_city_v2(DATA / f"{city}.html", DATA, n_jobs=jobs)
        with open(PAST / f"{city}.csv", "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", choices=("fetch", "backtest", "run", "chart"))
    parser.add_argument("cities", nargs="*", help="slugs such as sao-paulo, all if omitted")
    parser.add_argument("--jobs", type=int, default=-1, help="processes for the backtest")
    parser.add_argument("--out", default="docs/warning-worth.csv")
    args = parser.parse_args(argv)
    cities = args.cities or sorted(REGION)
    if args.step == "fetch":
        fetch()
    elif args.step == "backtest":
        backtest(cities, args.jobs)
    elif args.step == "run":
        run(cities, args.out)
    else:
        draw(args.out, "assets/warning-worth.svg")
    return 0


if __name__ == "__main__":
    sys.exit(main())

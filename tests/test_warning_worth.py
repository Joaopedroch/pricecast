"""Offline tests for warning_worth.py. Every price here is invented."""

import importlib.util
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import warning_worth as worth

HAS_SCIPY = importlib.util.find_spec("scipy") is not None
MONTHS = worth.month_range("2015-01", "2020-12")


def walk(seed, size=len(MONTHS)):
    dice = random.Random(seed)
    price, prices = 5.0, []
    for _ in range(size):
        price *= 1 + dice.gauss(0.003, 0.05)
        prices.append(round(price, 2))
    return prices


class Stock(unittest.TestCase):
    def test_hand_calculation(self):
        # Fills the cupboard in the first month and eats it at 1 real for three months more.
        paid = worth.simulate({"Arroz": [1, 2, 2, 2, 2]}, {"Arroz": 2}, lambda f, t: t == 0)
        self.assertEqual(paid, [2, 2, 2, 2, 4])

    def test_no_signal_pays_the_price_of_the_month(self):
        self.assertEqual(worth.simulate({"Café": [3, 4]}, {"Café": 1}, lambda f, t: None), [3, 4])

    def test_a_wrong_warning_costs_money(self):
        paid = worth.simulate({"Café": [4, 3, 3]}, {"Café": 1}, lambda f, t: t == 0)
        self.assertEqual(paid, [4, 4, 4])

    def test_cash_and_room_limit_the_stock(self):
        prices, need = {"Arroz": [1, 2, 2, 2]}, {"Arroz": 2}
        self.assertEqual(worth.simulate(prices, need, lambda f, t: t == 0, cash=[3] * 4), [2, 2, 3, 4])
        self.assertEqual(worth.simulate(prices, need, lambda f, t: t == 0, store=1), [2, 3, 4, 4])

    def test_strongest_signal_goes_first(self):
        prices = {"Arroz": [1, 2], "Açúcar": [1, 3]}
        signal = lambda f, t: {"Arroz": 1, "Açúcar": 2}[f] if t == 0 else 0
        paid = worth.simulate(prices, {"Arroz": 1, "Açúcar": 1}, signal, cash=[1, 1])
        self.assertEqual(paid, [2, 3])

    def test_without_limits_the_food_of_a_month_costs_the_price_of_the_first_signal_in_its_window(self):
        prices, dice = walk(7), random.Random(7)
        on = [dice.random() < 0.3 for _ in prices]
        paid = worth.simulate({"Arroz": prices}, {"Arroz": 2}, lambda f, t: on[t])
        for t, cost in enumerate(paid):
            bought = next((s for s in range(max(0, t - 3), t) if on[s]), t)
            self.assertAlmostEqual(cost, 2 * prices[bought])

    @unittest.skipUnless(HAS_SCIPY, "needs requirements-v2.txt")
    def test_ceiling_equals_the_lowest_price_of_the_window(self):
        prices = {f: walk(k) for k, f in enumerate(worth.KEEPS)}
        need = dict.fromkeys(worth.KEEPS, 1.5)
        for interest in (0, 0.03):
            direct = worth.lowest_in_window(prices, need, interest=interest)
            for a, b in zip(direct, worth.ceiling(prices, need, interest=interest)):
                self.assertAlmostEqual(a, b, places=6)

    @unittest.skipUnless(HAS_SCIPY, "needs requirements-v2.txt")
    def test_no_rule_beats_the_ceiling_with_the_same_limits(self):
        prices = {f: walk(k) for k, f in enumerate(worth.KEEPS)}
        need, cash = dict.fromkeys(worth.KEEPS, 2), [40.0] * len(MONTHS)
        best = sum(worth.ceiling(prices, need, cash, 15))
        self.assertGreater(best, sum(worth.ceiling(prices, need)))
        for seed in range(20):
            dice = random.Random(seed)
            paid = worth.simulate(prices, need, lambda f, t: dice.random() - 0.5, cash, 15)
            self.assertGreaterEqual(sum(paid), best - 1e-6)


class Rules(unittest.TestCase):
    def test_no_rule_reads_prices_that_are_not_public_yet(self):
        prices = {f: walk(k) for k, f in enumerate(worth.KEEPS)}
        change = {f: [1.0, *(b / a for a, b in zip(p, p[1:]))] for f, p in prices.items()}
        past = {"Arroz": {m: (1 + 0.1 * (-1) ** k, 0.3) for k, m in enumerate(MONTHS)}}
        now = 65
        for late, known in ((True, now - 1), (False, now)):
            def answers(prices, change, past):
                rules = worth.signals(MONTHS, prices, past, change, late)
                rules.pop("Perfect 10% warning")
                return {(n, f): rule(f, now) for n, rule in rules.items() for f in worth.KEEPS}

            # The family sees this month's shelf price, but not later ones or this month's survey.
            future = {f: p[: now + 1] + [99.0] * (len(p) - now - 1) for f, p in prices.items()}
            unknown = {f: c[: known + 1] + [9.0] * (len(c) - known - 1) for f, c in change.items()}
            old = {"Arroz": {m: v for m, v in past["Arroz"].items() if m <= MONTHS[known]}}
            self.assertEqual(answers(prices, change, past), answers(future, unknown, old))

    def test_v2_forecast_is_compared_with_the_shelf_price_of_today(self):
        prices = {f: [10.0] * 70 for f in worth.KEEPS}
        prices["Arroz"][66] = 12.0
        past = {"Arroz": {MONTHS[65]: (1.1, 0.3), MONTHS[64]: (1.1, 0.2)}}
        rules = worth.signals(MONTHS[:70], prices, past, {})
        self.assertAlmostEqual(rules["v2 forecast"]("Arroz", 65), 0.1)
        self.assertLess(rules["v2 forecast"]("Arroz", 66), 0)  # The rise has already come.
        self.assertEqual(rules["v2 warning"]("Arroz", 66), 0.3)
        self.assertIsNone(rules["v2 warning"]("Arroz", 65))
        self.assertIsNone(rules["v2 forecast"]("Feijão", 66))

    def test_placebo_keeps_the_same_forecasts(self):
        made = {m: (k, 0.1) for k, m in enumerate(MONTHS)}
        moved = worth.slide({"Arroz": made}, 12)["Arroz"]
        self.assertEqual(moved[MONTHS[0]][0], 12)
        self.assertEqual(sorted(moved.values()), sorted(made.values()))


@unittest.skipUnless(HAS_SCIPY, "needs requirements-v2.txt")
class Swaps(unittest.TestCase):
    amount = {"Carne": 3.0, "Leite": 6.0, "Feijão": 2.0}
    usual = {"Carne": 50.0, "Leite": 6.0, "Feijão": 9.0}
    value = {f: worth.FOOD_VALUE[f] for f in amount}

    def test_food_value_never_falls_and_the_bill_never_rises(self):
        dice = random.Random(1)
        for _ in range(100):
            price = {f: u * dice.uniform(0.6, 1.6) for f, u in self.usual.items()}
            moves = worth.swap(price, self.usual, self.amount, self.value)
            for k in (0, 1):
                self.assertGreaterEqual(sum(moves[f] * self.value[f][k] for f in moves), -1e-4)
            self.assertLessEqual(sum(moves[f] * price[f] for f in moves), 1e-6)
            for f in moves:
                self.assertLessEqual(abs(moves[f]), 0.25 * self.amount[f] + 1e-9)

    def test_it_moves_away_from_a_food_that_became_expensive(self):
        price = {**self.usual, "Carne": 75.0}
        self.assertLess(worth.swap(price, self.usual, self.amount, self.value)["Carne"], -0.1)

    def test_nothing_moves_when_everything_rises_together(self):
        price = {f: 1.2 * u for f, u in self.usual.items()}
        for change in worth.swap(price, self.usual, self.amount, self.value).values():
            self.assertAlmostEqual(change, 0, places=6)


if __name__ == "__main__":
    unittest.main()

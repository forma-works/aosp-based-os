"""Enumerate display changes without a model, phone or access to expenses."""
from copy import deepcopy
from itertools import permutations, product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "home"))
from local_model import compile_intent, describe


class DisplayChanges(unittest.TestCase):
    def test_all_reports_preserve_category_order_and_identity(self):
        # Distinct IDs for labels that would collide if normalized and reallocated.
        entries = ("one:Café", "two:Cafe", "three:Boletos", "four:Menú", "five:Libros")
        currencies = ("ARS", "EUR")
        groups = ("category", "payment", "day")
        for items, unit, group in product(permutations(entries), currencies, groups):
            public = ",".join(items)
            base = [["v1", "night", "Día"], ["count", "agua", "Agua", "7"],
                    ["ledger", "casa", "Gastos", f"{unit}|{group}|{public}"]]
            original = deepcopy(base)
            for currency, mode in product((*currencies, "keep"), (*groups, "keep")):
                action = dict(action="expenses", currency=currency, group=mode, add=[])
                new_currency = unit if currency == "keep" else currency
                new_group = group if mode == "keep" else mode
                arg = f"{new_currency}|{new_group}|{public}"
                wanted = [] if arg == original[2][-1] else [["update", "ledger", "casa", "Gastos", arg]]
                self.assertEqual(compile_intent(action, base), wanted, (action, original))
                self.assertEqual(base, original)
            self.assertEqual(describe(base)["cards"][1]["categories"],
                             [pair.split(":")[1] for pair in items])


if __name__ == "__main__":
    unittest.main()

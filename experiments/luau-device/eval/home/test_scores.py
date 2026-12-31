import unittest

from evaluate import cases, DECLINE, layout, passes


class Scores(unittest.TestCase):
    def test_controls(self):
        requests = list(cases())
        self.assertEqual(len(requests), 100)
        self.assertEqual(len(set(prompt for _, _, prompt in requests)), 100)
        self.assertEqual(sum(lang == "es-AR" for _, lang, _ in requests), 50)
        self.assertEqual(len({k for k, _, _ in requests}), 25)
        for kind, lang, prompt in requests:
            with self.subTest(prompt=prompt):
                self.assertFalse(passes(kind, lang, [["launch", "settings"]]))
                self.assertEqual(passes(kind, lang, []), kind in DECLINE)
                if kind in DECLINE:
                    self.assertFalse(passes(kind, lang, [["theme", "night"]]))
                    continue
                en = lang == "en"
                base = layout(kind, lang)
                labels = "meal:Food,bus:Transit" if en else "meal:Comida,bus:Transporte"
                add = ["add", "ledger", "spend", "Trip"]
                examples = {
                    "new-ars": [*add, "ARS|category|" + labels],
                    "new-eur": [*add, "EUR|payment|" + labels],
                    "new-day": [*add, "ARS|day|" + labels],
                    "new-clock": ["add", "clock", "clock", "Roma", "Europe/Rome"],
                    "new-count": ["add", "count", "drink", "Water" if en else "Agua", "8"],
                    "new-check": ["add", "check", "pack", "Passport" if en else "Pasaporte", "-"],
                    "new-note": ["add", "note", "memo", "Call Ana" if en else "Llamar a Ana", "-"],
                    "theme": ["theme", "night"], "remove": ["remove", "rome"],
                    "reorder": ["first", "trip"], "goal": ["update", "count", "water", "Water" if en else "Agua", "8"]
                }
                if kind in examples:
                    good = examples[kind]
                else:
                    config = base[2][-1]
                    if kind in ("payment", "combined"):
                        config = config.replace("category", "payment")
                    if kind in ("euros", "combined"):
                        config = config.replace("ARS", "EUR")
                    if kind == "add-category":
                        config += ",stay:" + ("Lodging" if en else "Alojamiento")
                    if kind == "rename":
                        config = config.replace("Food", "Meals").replace("Comida", "Comidas")
                    if kind == "days":
                        config = config.replace("category", "day")
                    good = ["update", *base[2][:-1], config]
                self.assertTrue(passes(kind, lang, [good]))
                self.assertFalse(passes(kind, lang, [good, ["remove", "water"]]))

    def test_paired_contrasts(self):
        paired = list(cases(paired=True))
        original = list(cases())
        self.assertEqual(len(paired), 24)
        self.assertEqual(len({p for _, _, p in paired + original}), 124)
        kinds = {kind for kind, _, _ in original}
        for start in range(0, len(paired), 4):
            for i, lang in enumerate(("en", "es-AR")):
                edit, a, prompt = paired[start + i]
                decline, b, other = paired[start + i + 2]
                with self.subTest(prompt=prompt):
                    self.assertEqual((a, b), (lang, lang))
                    self.assertTrue(prompt.strip() and other.strip())
                    self.assertIn(edit, kinds - DECLINE)
                    self.assertIn(decline, DECLINE)
                    self.assertEqual(layout(edit, lang), layout(decline, lang))
                    self.assertFalse(passes(edit, lang, []))
                    self.assertTrue(passes(decline, lang, []))

    def test_preserve_id(self):
        for arg in ("EUR|payment|meal:Food,ride:Transit", "EUR|payment|food:Food",
                    "EUR|payment|food:Food,ride:Transit,food:Meals"):
            self.assertFalse(passes("combined", "en", [["update", "ledger", "trip", "Expenses", arg]]))


if __name__ == "__main__":
    unittest.main()

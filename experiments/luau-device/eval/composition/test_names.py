import json
import unittest

from author import NAMED, packet
from evaluate import score
from grammar import grammar
from names import identifiers, lower


class NamesTest(unittest.TestCase):
    def setUp(self):
        self.row = dict(labels=["Up", "Upper"], buttons=["Set", "Clear"], en="demo",
                        gold=["x>y:y=x,x+=1", "x=0"])
        self.data = packet(self.row, "en", True)

    def test_exact_identifiers_and_order(self):
        rules = ["Clear:Up=0", "Set:Up>Upper:Upper=Up,Up+=1"]
        self.assertEqual(lower(self.data, rules), ["y=0", "y>x:x=y,y+=1"])
        reply = dict(text=json.dumps(dict(rules=rules)), finish="stop", named=True)
        self.assertEqual(score(self.row, True, reply)[0], "pass")
        self.assertEqual(lower(self.data, []), [])
        for bad in (rules[::-1], ["Clear:x=0", rules[1]], ["Clear:Up=0"], {}, [None, None]):
            with self.assertRaises(ValueError):
                lower(self.data, bad)

    def test_no_unknown_terms(self):
        self.assertIn("Add:Blue+=2", NAMED)
        self.assertNotIn("x+=2", NAMED)
        self.assertIn("Clear:", grammar(2, 2, identifiers(self.data)))
        self.data["buttons"][0] = 'Set"'
        with self.assertRaises(ValueError):
            identifiers(self.data)

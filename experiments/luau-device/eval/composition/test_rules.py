import shutil
import unittest

from rules import check_luau, mismatch, parse, tap


class RulesTest(unittest.TestCase):
    def test_interface(self):
        self.assertEqual(parse([], 1, 3), [])
        self.assertEqual(parse(["x>=1:x-=1,y+=x"], 2, 1), [[1, 5, 1, 1, 3, 1, 2, 2, -101]])
        for bad in (None, {}, "x=1", [None], [0], ["x=1", "x=2"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad, 2, 1)
        for width, count in ((0, 1), (2, 4), (True, 1), (1, 1.0)):
            with self.assertRaises(ValueError):
                parse([], width, count)

    def test_invalid_rules(self):
        for bad in ("", "x=1 ", " x=1", "x=1\n", "x=١", "x=-0", "y=01", "x=+1",
                    "x=100", "x=-100", "x=1,", "z=1", "x=z", "z=1:y=x", "x=z:x=0",
                    ":x=1", "x==0:x=1", "x<1:", "x<2:y=0:x=1", "y=1,y-=2", "x=f()"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse([bad], 2, 1)

    def test_snapshot_and_atomic_limits(self):
        swap, transfer, offset = parse(["x=y,y=x", "x>=1:x-=1,y+=1", "x-=-99,y+=-99"], 2, 3)
        self.assertEqual(tap((3, 7), swap), (7, 3))
        self.assertEqual(tap((1, 98), transfer), (0, 99))
        self.assertEqual(tap((8, 99), transfer), (8, 99))
        self.assertEqual(tap((0, 99), offset), (99, 0))
        self.assertEqual(tap((0, 98), offset), (0, 98))

    def test_guards(self):
        for op, allowed in zip(("<", ">", "=", "<=", ">="), ({0}, {2}, {1}, {0, 1}, {1, 2})):
            rule, = parse([f"x{op}y:z+=1"], 3, 1)
            for x in range(3):
                self.assertEqual(tap((x, 1, 0), rule), (x, 1, int(x in allowed)))

    def test_semantic_comparison(self):
        gold = parse(["x=y", "x<=98:y+=1"], 2, 2)
        self.assertIsNone(mismatch(2, gold, parse(["x=y", "x<99:y-=-1"], 2, 2)))
        self.assertEqual(mismatch(2, gold, parse(["x=y", "y+=1"], 2, 2)),
                         dict(button=2, before=[99, 0], expected=[99, 0], actual=[99, 1]))
        with self.assertRaises(ValueError):
            mismatch(2, gold, [])

    def test_luau_input_rejects_source(self):
        with self.assertRaises(ValueError):
            check_luau("unused", [(0,)], [["print(1)"]])

    @unittest.skipUnless(shutil.which("luau"), "Luau CLI unavailable")
    def test_luau(self):
        rules = parse(["x=y,y=x", "x>=1:x-=1,y+=1", "x=3,y+=1"], 2, 3)
        check_luau("luau", [(2, 7), (0, 99)], rules)

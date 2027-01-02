"""Device runner controls that can be checked without an emulator or a model."""
from contextlib import redirect_stderr
import io
import unittest
from unittest.mock import Mock

from check import parse_args
import routines


class GroundedDevice(unittest.TestCase):
    args = ["--serial", "synthetic", "--apk", "none", "--evidence", "unused"]

    def test_journey_selection(self):
        self.assertIsNone(parse_args(self.args).journey)
        self.assertIsNone(parse_args(self.args + ["--everyday", "--live"]).journey)
        for name in ("planned", "grounded"):
            args = parse_args(self.args + ["--" + name, "--record"])
            self.assertEqual(args.journey, name)
            self.assertTrue(args.record)

    def test_app_switch_needs_a_disposable_home_journey(self):
        args = self.args + ["--app-switch"]
        self.assertTrue(parse_args(args + ["--as-home"]).app_switch)
        for flags in ([], ["--as-home", "--live"], ["--as-home", "--everyday"],
                      ["--as-home", "--planned"], ["--as-home", "--grounded"]):
            with self.subTest(flags=flags), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    parse_args(args + flags)

    def test_grounded_conflicts(self):
        for flag in ("--live", "--everyday", "--planned"):
            with self.subTest(flag=flag), redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as result:
                    parse_args(self.args + ["--grounded", flag])
                self.assertEqual(result.exception.code, 2)
                self.assertIn("--grounded", err.getvalue())

    def test_only_the_ticketed_public_layout_reaches_the_author(self):
        device, author = Mock(), Mock()
        base = [["v1", "blue", "My day"], ["count", "books", "Books", "4"]]
        device.ask.return_value = ("id", base)
        prompt = "Set Books to six"
        routines._ask(device, author, prompt)
        device.ask.assert_called_once_with(prompt)
        device.respond.assert_called_once_with(device.remote, author, ("id", prompt, base))
        device.respond.reset_mock()
        device.ask.return_value = ("id", [base[0], base[1] + ["3"]])
        with self.assertRaises(AssertionError):
            routines._ask(device, author, prompt)
        device.respond.assert_not_called()

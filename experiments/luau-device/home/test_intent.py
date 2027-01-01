"""Plan resolution, missing obligations, and trust boundaries. No server needed."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from bridge import ClarificationNeeded
import intent
import local_model as model


def plan(action, **fields):
    return dict(dict(actions=[action], target="", keep=[], items=[], value=""), **fields)


class PlanTest(unittest.TestCase):
    empty = [["v1", "blue", "Home"]]
    goals = empty + [["count", "laps", "Swimming", "3"], ["count", "jog", "Running", "4"]]
    clocks = empty + [["clock", "a", "Here", "Europe/London"], ["clock", "b", "Away", "Asia/Tokyo"]]

    def test_device_checker_arguments(self):
        checker = Path(__file__).with_name("check.py")
        cmd = [sys.executable, "-B", str(checker)]
        self.assertIn("--planned", subprocess.check_output(cmd + ["--help"], text=True))
        for flag in ("--live", "--everyday"):
            result = subprocess.run(cmd + ["--serial", "synthetic", "--apk", "none", "--evidence",
                                            "unused", "--planned", flag], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--planned is a separate live journey", result.stderr)

    def test_incomplete_or_extra_actions_stop_before_compilation(self):
        for other in (*intent.UNSUPPORTED, "ambiguous", "zone", "goal"):
            mixed = plan("goal", actions=["goal", other], target="Swimming", value="12")
            with patch.object(model, "complete", return_value=mixed) as call:
                self.assertEqual(intent.infer("Swimming to 12 and more", self.goals), [])
                call.assert_called_once()

    def test_unknown_invalid_and_duplicate_fields_are_errors(self):
        for bad in (None, {}, plan("exec"), plan("zone", more=True), plan("goal", value=5),
                    plan("note", value="bad\n"), plan("goal", keep=[None]),
                    plan("remove", actions=[]), plan("checklist", items=["X"] * 9)):
            with self.assertRaises(ValueError):
                intent.compile_plan("Test", self.goals, bad)
        with self.assertRaises(ValueError):
            json.loads('{"actions":["private"],"actions":["goal"]}', object_pairs_hook=model.unique_fields)

    def test_protected_goal(self):
        p = plan("goal", target="Swimming", keep=["Running"], value="12")
        text = "Set Swimming to 12 without changing Running"
        self.assertEqual(intent.compile_plan(text, self.goals, p),
                         [["update", "count", "laps", "Swimming", "12"]])
        for bad in (dict(keep=[]), dict(keep=["Yoga"]), dict(keep=["Swimming"]),
                    dict(keep=["Running", "Running"]), dict(value="6"), dict(value="0"),
                    dict(value="1200"), dict(target="laps"), dict(items=["memo"])):
            self.assertEqual(intent.compile_plan(text, self.goals, dict(p, **bad)), [])
        # A proposed swap must not override explicit host protection.
        swap = dict(p, keep=["Swimming"], target="Running")
        self.assertEqual(intent.compile_plan("Swimming to 12. Leave Running alone.", self.goals, swap), [])
        self.assertEqual(intent.compile_plan("Only change the goal to 12, leave Running alone.", self.goals, p), [])

    def test_ambiguous_and_unknown(self):
        for p in (plan("ambiguous"), plan("zone", target="Here", value="Europe/Rome")):
            with self.assertRaises(ClarificationNeeded):
                intent.compile_plan("Set a clock to Rome time", self.clocks, p)
        self.assertEqual(intent.compile_plan("Do some stuff", self.empty, plan("ambiguous")), [])
        self.assertEqual(intent.compile_plan("Change Away to Paris time", self.clocks,
                                            plan("zone", target="Here", value="Europe/Paris")), [])
        self.assertEqual(intent.compile_plan("Change Here to Paris time", self.clocks,
                                            plan("zone", target="Here", value="../bad")), [])

    def test_invented_constraint_cannot_hide_missing_target(self):
        for target, kept in (("laps", "jog"), ("Swimming", "Running")):
            p = plan("goal", target=target, keep=[kept], value="8")
            with patch.object(model, "complete", return_value=p) as call:
                with self.assertRaises(ClarificationNeeded):
                    intent.infer("I'd like a new goal of eight for one counter", self.goals)
                call.assert_called_once()

    def test_labels_are_verbatim_in_order_without_gaps(self):
        items = ["Mate", "Café", "Yerba"]
        text = "Mate, Café y Yerba van en tres casillas"
        p = plan("checklist", items=items)
        self.assertEqual([x[3] for x in intent.compile_plan(text, self.empty, p)], items)
        for bad in (items[::-1], ["Mate", "Yerba"], ["Mate", "Cafe", "Yerba"],
                    ["Mate", "Café", "Yerba", "Té"], ["Mate", "Mate"], ["Mat"]):
            self.assertEqual(intent.compile_plan(text, self.empty, dict(p, items=bad)), [])
        self.assertEqual(intent.compile_plan("Checklist: Tea, Coffee, Milk", self.empty,
                                            plan("checklist", items=["Tea", "Coffee"])), [])

    def test_verifier_uses_actual_edits_and_original_request(self):
        prompt = "Set Here to Oslo time and make it ring"
        partial = plan("zone", target="Here", value="Europe/Oslo")
        original = deepcopy(self.clocks)
        traces = []
        with patch.object(model, "complete", side_effect=[partial, {"result": "incomplete"}]) as call:
            self.assertEqual(intent.infer(prompt, self.clocks, trace=traces.append), [])
        self.assertEqual(self.clocks, original)
        packet = call.call_args.args[-1]
        self.assertEqual(packet, dict(request=prompt, layout=model.describe(original),
                                      edits=[["update", "clock", "a", "Here", "Europe/Oslo"]]))
        self.assertEqual(traces, [{"plan": partial, "verification": {"result": "incomplete"}}])
        with patch.object(model, "complete", return_value=partial) as call:
            self.assertEqual(intent.infer("Set Here to Oslo time and email Bob", self.clocks), [])
            call.assert_called_once()

    def test_review_cannot_supply_a_replacement_or_retry(self):
        p = plan("goal", target="Swimming", value="8")
        for bad in ({"result": "complete", "new": "9"}, {}, {"result": 1}, {"result": "okay"}):
            with patch.object(model, "complete", side_effect=[p, bad]), self.assertRaises(ValueError):
                intent.infer("Swimming to eight", self.goals)
        with patch.object(model, "complete", side_effect=[p, model.InferenceUnavailable()]):
            with self.assertRaises(model.InferenceUnavailable):
                intent.infer("Swimming to eight", self.goals)
        with patch.object(model, "complete", side_effect=[p, {"result": "ambiguous"}]):
            with self.assertRaises(ClarificationNeeded):
                intent.infer("Swimming to eight", self.goals)

    def test_no_private_rows_or_delegated_substitution(self):
        with patch.object(model, "complete") as call, self.assertRaises(ValueError):
            intent.infer("What is left?", self.empty + [["count", "run", "Jog", "6", "5"]])
        call.assert_not_called()
        for action in ("expenses", "create_count", "create_clock"):
            with patch.object(model, "infer", return_value=[["remove", "laps"]]):
                self.assertEqual(intent.compile_plan("Add one", self.goals, plan(action)), [])

    def test_complete_plan_and_literal_note(self):
        text = "Rest and email the office"
        with patch.object(model, "complete", side_effect=[plan("note", value=text), {"result": "complete"}]):
            edits = intent.infer("Add a note saying " + text, self.empty)
        self.assertEqual(edits, [["add", "note", "restandem", text, "-"]])


if __name__ == "__main__":
    unittest.main()

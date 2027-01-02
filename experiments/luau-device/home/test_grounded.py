"""Public-layout contracts for the experimental two-stage author."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import grounded
import local_model
from outcomes import ClarificationNeeded


class Grounded(unittest.TestCase):
    empty = [["v1", "blue", "Home"]]
    goals = empty + [["count", "books", "Reading", "5"], ["count", "run", "Jogging", "8"]]
    clocks = empty + [["clock", "a", "Travel", "Asia/Seoul"], ["clock", "b", "Work", "Europe/London"]]

    def ask(self, prompt, layout, action, **args):
        original = deepcopy(layout)
        with patch.object(local_model, "complete", side_effect=[
                dict(action=action), dict(action=action, **args), {"effect": "layout_only"}]) as call:
            reply = grounded.infer(prompt, layout)
        self.assertEqual(original, layout)
        self.assertNotIn("id", repr(call.call_args_list[0].args[2]["cards"]))
        return reply

    def test_details_do_not_see_unrelated_cards_or_ids(self):
        with patch.object(local_model, "complete", side_effect=[
                dict(action="goal"), dict(action="goal", target="Reading", amount="11")]) as call:
            text = "Raise the limit on Reading to eleven"
            edits = grounded.infer(text, self.goals)
            self.assertEqual(edits, [["update", "count", "books", "Reading", "11"]])
            self.assertEqual(call.call_args.args[2], {"request": text, "candidates": ["Reading"],
                                                      "current_goals": {"Reading": "5"}})
            self.assertEqual(call.call_count, 2)

    def test_no_model_calls_for_private_data(self):
        private = self.goals + [["check", "bad", "Test", "-", "1"]]
        with patch.object(local_model, "complete") as call, self.assertRaises(ValueError):
            grounded.infer("Anything", private)
        call.assert_not_called()

    def test_no_retry_or_replacement(self):
        for result in ({"action": "decline"}, {"action": "goal"}):
            with patch.object(local_model, "complete", return_value=result) as call:
                self.assertEqual(grounded.infer("Set Reading to 7 and email Pat", self.goals), [])
                call.assert_called_once()
        with patch.object(local_model, "complete", side_effect=[
                {"action": "goal"}, local_model.InferenceUnavailable()]) as call:
            with self.assertRaises(local_model.InferenceUnavailable):
                grounded.infer("Reading to 7", self.goals)
            self.assertEqual(call.call_count, 2)

    def test_wrong_kind_id_and_unsupported_fields(self):
        for spec in ({"action": "first", "target": "Travel"},
                     {"action": "zone", "target": "a", "zone": "Europe/Paris", "place": "Paris"},
                     {"action": "zone", "target": "Travel", "place": "Paris", "zone": "Europe/Paris", "x": 1}):
            with patch.object(local_model, "complete", side_effect=[dict(action="zone"), spec]):
                with self.assertRaises(ValueError):
                    grounded.infer("Change Travel to Paris time", self.clocks)

    def test_protected_goal_and_unmentioned_value(self):
        self.assertEqual(self.ask("Bajá a tres la meta de Jogging sin tocar Reading", self.goals,
                                  "goal", target="Jogging", amount="tres"),
                         [["update", "count", "run", "Jogging", "3"]])
        for amount in ("cuatro", "4", "03", "3000"):
            self.assertEqual(self.ask("Jogging a tres", self.goals,
                                      "goal", target="Jogging", amount=amount), [])

    def test_clarify_without_guessing_and_reject_collision(self):
        with patch.object(local_model, "complete", return_value={"action": "zone"}) as call:
            with self.assertRaises(ClarificationNeeded):
                grounded.infer("Make one clock show Paris time", self.clocks)
            call.assert_called_once()
        layout = self.clocks + [["clock", "c", "Wórk", "Europe/Berlin"]]
        self.assertEqual(self.ask("Put Work first", layout, "first", target="Work"), [])

    def test_source_for_place_and_literal_text(self):
        text = "Have Work show Oslo time"
        self.assertEqual(self.ask(text, self.clocks, "zone", target="Work", place="Oslo", zone="Europe/Oslo"),
                         [["update", "clock", "b", "Work", "Europe/Oslo"]])
        for place, zone in (("Toronto", "America/Toronto"), ("Work", "Europe/Oslo"), ("Oslo", "bad/path")):
            self.assertEqual(self.ask(text, self.clocks, "zone", target="Work", place=place, zone=zone), [])
        text = "Add a note saying “Call Jo and email Sam”"
        self.assertEqual(self.ask(text, self.empty, "note", text="Call Jo and email Sam")[0][3],
                         "Call Jo and email Sam")
        self.assertEqual(self.ask(text, self.empty, "note", text="Call Pat"), [])

    def test_complete_ordered_list(self):
        text = "Gorra, Mate y Té van en casillas"
        items = ["Gorra", "Mate", "Té"]
        self.assertEqual([x[3] for x in self.ask(text, self.empty, "checklist", items=items)], items)
        for subset in (items[1:], items[:2], items[::2], items[::-1], ["Gorra, Mate", "Té"], ["Mate", "Mate"]):
            self.assertEqual(self.ask(text, self.empty, "checklist", items=subset), [])

    def test_explicit_list_cannot_be_rerouted_to_a_note(self):
        with patch.object(local_model, "complete", return_value={
                "action": "checklist", "items": ["Plums", "Apples"]}) as call:
            edits = grounded.infer("Shopping list: Plums, Apples", self.empty)
        self.assertEqual(len(edits), 2)
        call.assert_called_once()
        self.assertEqual(set(call.call_args.args[2]), {"request"})

    def test_other_demand_checked_apart_from_the_proposed_answer(self):
        prompt = "Plums and Apples need boxes. Have them delivered."
        for effect in grounded.EFFECT["properties"]["effect"]["enum"]:
            replies = [{"action": "checklist"}, {"action": "checklist", "items": ["Plums", "Apples"]},
                       {"effect": effect}]
            with patch.object(local_model, "complete", side_effect=replies) as call:
                edits = grounded.infer(prompt, self.empty)
            self.assertEqual(bool(edits), effect == "layout_only")
            self.assertEqual(call.call_args.args[2],
                             {"fragments": ["Have them delivered", "<items> need boxes"]})

    def test_invalid_audit_may_not_add_edits(self):
        replies = [dict(action="first"),
                   dict(effect="layout_only", edits=[["first", "a"]])]
        with patch.object(local_model, "complete", side_effect=replies), self.assertRaises(ValueError):
            grounded.infer("Move Work first and leave its name", self.clocks)

    def test_instruction_cannot_be_its_own_note(self):
        text = "Increase my goal"
        self.assertEqual(self.ask(text, self.empty, "note", text=text), [])

    def test_explicit_and_partial_source_goals(self):
        for text, amount in (("Set Jogging to 5. Keep Reading alone", "5"),
                             ("Make 5 the new goal for Jogging", "five")):
            self.assertEqual(self.ask(text, self.goals, "goal", target="Jogging", amount=amount),
                             [["update", "count", "run", "Jogging", "5"]])

    def test_move_only_uses_the_named_card(self):
        with patch.object(local_model, "complete", return_value={"action": "first"}) as call:
            self.assertEqual(grounded.infer("Put Work on top", self.clocks), [["first", "b"]])
            call.assert_called_once()

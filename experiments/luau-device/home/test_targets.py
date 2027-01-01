"""Regression controls for a goal change that must leave another card alone."""
import unittest

from local_model import review


class GoalScopeTest(unittest.TestCase):
    base = [["v1", "blue", "Home"], ["count", "dog", "Dog walks", "3"],
            ["count", "swim", "Natación", "5"], ["count", "cook", "Meals", "6"]]
    edit = [["update", "count", "dog", "Dog walks", "7"]]

    def test_explicit_target_and_protection(self):
        for prompt in ("Raise Dog walks to seven. Leave Natación alone.",
                       "Leave Meals unchanged, then raise Dog walks to seven",
                       "Set Dog walks to seven and don't touch Meals",
                       "Subí Dog walks a siete. No me toques Natación.",
                       "No cambies Natacion, pero subí Dog walks a siete"):
            with self.subTest(prompt=prompt):
                self.assertIs(review(prompt, self.base, self.edit), self.edit)

    def test_do_not_guess_or_ignore_other_instructions(self):
        for prompt in ("Leave Dog walks alone",
                       "No me toques Natación. No cambies Dog walks.",
                       "Set Dog walks to seven. Leave Dog walks alone.",
                       "Don't increase Dog walks. Leave Meals alone.",
                       "Raise the goal to seven. Leave Natación alone.",
                       "Set Dog walks to seven. Leave an unknown counter alone.",
                       "Set Dog walks to seven. Leave Meals and Natación alone.",
                       "Set Dog walks and Meals to seven. Leave Natación alone.",
                       "Leave Meals alone. Email me the Dog walks goal.",
                       "Set Dog walks to seven. Leave Meals alone. Email Pat."):
            with self.subTest(prompt=prompt):
                self.assertEqual(review(prompt, self.base, self.edit), [])

    def test_only_one_goal_may_change(self):
        prompt = "Set Dog walks to seven. Leave Meals alone."
        for edits in ([["update", "count", "cook", "Meals", "7"]],
                      [["update", "count", "unknown", "Dog walks", "7"]],
                      [["update", "count", "dog", "Dog", "7"]],
                      [["update", "count", "dog", "Dog walks", "0"]],
                      [["update", *self.base[1]]],
                      [["remove", "dog"]], [["first", "dog"]],
                      [["add", "count", "other", "Other", "7"]],
                      [*self.edit, ["remove", "cook"]]):
            with self.subTest(edits=edits):
                self.assertEqual(review(prompt, self.base, edits), [])

    def test_single_counter_and_accent_collisions(self):
        only = self.base[:2]
        self.assertEqual(review("Leave Dog walks alone.", only, self.edit), [])
        self.assertEqual(review("Leave Dog walks alone. Raise the goal to seven.", only, self.edit), [])
        pair = self.base + [["count", "laps", "Natacion", "6"]]
        self.assertEqual(review("Dog walks to seven. Leave Natación alone.", pair, self.edit), [])
        self.assertEqual(review("Natación a cuatro. No toques Meals.", pair,
                                [["update", "count", "swim", "Natación", "4"]]), [])

    def test_ordinary_counter_and_note_requests(self):
        self.assertEqual(review("Count to seven", self.base, self.edit), [])
        self.assertIs(review("Count to seven", self.base[:2], self.edit), self.edit)
        note = [["add", "note", "memo", "Leave Meals alone", "-"]]
        self.assertIs(review("Note: Leave Meals alone", self.base, note), note)

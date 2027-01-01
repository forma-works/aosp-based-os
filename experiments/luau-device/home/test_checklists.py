"""Offline controls for list completeness and ambiguous target handling."""
import json
import unittest
from unittest.mock import patch

import local_model as model


class ChecklistTest(unittest.TestCase):
    blank = [["v1", "blue", "Today"]]
    bag = blank + [["check", "case", "Case", "-"], ["check", "keys", "Keys", "-"]]

    def compile(self, labels, base=None, answer=None):
        intent = dict(action="checklist", items=labels if answer is None else answer)
        return model.compile_list(intent, labels, base or self.blank)

    def test_exact_items_and_ids(self):
        labels = ["Café", "USB cable", "Paper"]
        self.assertEqual(model.list_labels("Lista de compras: Café, USB cable y Paper."), labels)
        base = self.blank + [["note", "cafe", "Buy coffee", "-"]]
        edits = self.compile(labels, base)
        self.assertEqual([op[3] for op in edits], labels)
        self.assertEqual(len({"cafe", *(op[2] for op in edits)}), 4)
        self.assertTrue(all(op[:2] == ["add", "check"] and op[4] == "-" for op in edits))
        for changed in [labels[:2], labels[::-1], labels + ["Oil"], ["Cafe", *labels[1:]]]:
            self.assertEqual(self.compile(labels, base, changed), [])

    def test_list_before_instruction(self):
        for prompt in ("Tea, Coffee and Cake as checkboxes.",
                       "For the train I need Tea, Coffee and Cake as three items I can tick off.",
                       "Para mañana dejame Tea, Coffee y Cake para ir tildando.",
                       "Quiero Tea, Coffee y Cake como casillas"):
            with self.subTest(prompt=prompt):
                labels = model.list_labels(prompt)
                self.assertEqual(labels, ["Tea", "Coffee", "Cake"])
                self.assertEqual(self.compile(labels, answer=labels[1:]), [])
                self.assertEqual(len(self.compile(labels)), 3)
        for prompt in ("I need A and B as three items I can tick off.",
                       "Send mail and add A and B as checkboxes",
                       "Agregame A y B y avisame para ir tachando.",
                       "Call me. A and B as checkboxes"):
            self.assertEqual(model.list_labels(prompt), [], prompt)
        for prompt in ("Note: Tea and Coffee as checkboxes", "Buy Tea and Coffee"):
            self.assertIsNone(model.list_labels(prompt), prompt)

    def test_atomic_limits(self):
        labels = [f"Bag {i}" for i in range(8)]
        self.assertEqual(len(self.compile(labels)), 8)
        self.assertEqual(self.compile(labels, self.bag), [])
        for bad in ["KEYS", "Socks", "", "x" * 37, "🎒" * 19, "email Ana", "avisame a las tres"]:
            with self.subTest(bad=bad):
                self.assertEqual(self.compile(["Socks", bad], self.bag), [])
        with self.assertRaises(ValueError):
            model.compile_list({"action": "title", "value": "X"}, labels, self.blank)
        self.assertEqual(model.compile_list({"action": "decline"}, labels, self.blank), [])

    def test_request_only(self):
        prompt = "Shopping list: Pears and Apples"
        with patch.object(model.http.client, "HTTPConnection") as factory:
            conn = factory.return_value
            response = conn.getresponse.return_value
            response.status = 200
            body = json.dumps(dict(action="checklist", items=["Pears", "Apples"]))
            choice = dict(finish_reason="stop", message=dict(content=body))
            response.read.return_value = json.dumps(dict(choices=[choice])).encode()
            self.assertEqual(len(model.infer(prompt, self.bag)), 2)
            wire = json.loads(conn.request.call_args.args[2])
            self.assertEqual(json.loads(wire["messages"][1]["content"]), {"request": prompt})
            self.assertEqual(wire["response_format"]["json_schema"]["schema"], model.LIST_SCHEMA)

    def test_multiple_possible_targets(self):
        for verb in ("first", "remove"):
            op = [[verb, "keys"]]
            for ambiguous in ("Hide my packed item", "Move Case", "Case and Keys first"):
                self.assertEqual(model.review(ambiguous, self.bag, op), [])
            self.assertEqual(model.review("Keys first", self.bag, op), op)
        near = self.blank + [["check", "one", "Café", "-"], ["check", "two", "Cafe", "-"]]
        self.assertFalse(model.names_target("Move Café first", near, "two"))
        self.assertTrue(model.names_target("Move Café first", near, "one"))

    def test_check_rename(self):
        intent = dict(action="rename", old="Case", new="Pouch")
        self.assertEqual(model.compile_intent(intent, self.bag), [["update", "check", "case", "Pouch", "-"]])
        duplicate = self.bag + [["check", "other", "Case", "-"]]
        with self.assertRaises(ValueError):
            model.compile_intent(intent, duplicate)


    def test_scoped_clock(self):
        clocks = self.blank + [["clock", "office", "Office", "Europe/London"],
                               ["clock", "home", "Home", "Asia/Tokyo"]]
        for prompt in ["Set Office to Paris time", "Cambiá Office a la hora de París"]:
            self.assertEqual(model.clock_target(prompt, clocks), clocks[1])
        for prompt in ["Change my clock", "Set Home and Office to Paris time", "Office first"]:
            self.assertIsNone(model.clock_target(prompt, clocks))
        zone = dict(action="zone", value="Europe/Paris")
        self.assertEqual(model.compile_zone(zone, clocks[1], clocks),
                         [["update", "clock", "office", "Office", "Europe/Paris"]])
        for key in ["Atlantis/City", "Europe/London", "../localtime"]:
            self.assertEqual(model.compile_zone(dict(zone, value=key), clocks[1], clocks), [])
        with self.assertRaises(ValueError):
            model.compile_zone(dict(zone, id="home"), clocks[1], clocks)

    def test_partial_clock_reply_with_alarm(self):
        # Force the model to return just the zone, even on mixed requests.
        # A model decline would mask a missing review on the clock route.
        clocks = self.blank + [["clock", "desk", "Desk", "Europe/London"]]
        edit = [["update", "clock", "desk", "Desk", "Europe/Paris"]]
        with patch.object(model.http.client, "HTTPConnection") as factory:
            response = factory.return_value.getresponse.return_value
            response.status = 200
            body = json.dumps(dict(action="zone", value="Europe/Paris"))
            choice = dict(finish_reason="stop", message=dict(content=body))
            response.read.return_value = json.dumps(dict(choices=[choice])).encode()
            for prompt, extras in [
                ("Change Desk to Paris time", [" and wake me up at eight", ", then set an alarm",
                                               " and please set my alarm for six"]),
                ("Cambiá Desk a la hora de París", [" y despertame temprano", "; después despiértame",
                                                    " y poneme el despertador a las seis",
                                                    " y programá una alarma"])
            ]:
                self.assertEqual(model.infer(prompt, clocks), edit)
                for extra in extras:
                    with self.subTest(extra=extra):
                        self.assertEqual(model.infer(prompt + extra, clocks), [])

    def test_alarm_text_is_not_always_an_instruction(self):
        for label, prompt in [("Alarm", "Set Alarm to Paris time"),
                              ("Alarm", "Set the Alarm clock to Paris time"),
                              ("Despertador", "Poné el Despertador en la hora de París")]:
            base = self.blank + [["clock", "work", label, "Europe/London"]]
            edit = [["update", "clock", "work", label, "Europe/Paris"]]
            self.assertEqual(model.review(prompt, base, edit), edit)
        note = [["add", "note", "memo", "Rest and set an alarm", "-"]]
        self.assertEqual(model.review("Note: Rest and set an alarm", self.blank, note), note)
        self.assertEqual(model.review("Note: Rest and set an alarm and wake me up", self.blank, note), [])

    def test_previous_prompts_use_the_same_schema(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval/home"))
        from evaluate import cases
        for paired in (True, False):
            from evaluate import layout
            for kind, lang, prompt in cases(paired):
                self.assertIsNone(model.list_labels(prompt), prompt)
                self.assertIsNone(model.clock_target(prompt, layout(kind, lang)), prompt)


if __name__ == "__main__":
    unittest.main()

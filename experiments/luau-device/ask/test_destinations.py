"""Verify what a model may and may not turn into a review card."""
import json
import unittest
from unittest.mock import Mock, patch

import destinations
import router


class Choices(unittest.TestCase):
    def setUp(self):
        self.apps = ["Clock", "Camera", "Files", "Calendar", "Settings", "Phone"]
        self.request = dict(prompt="Could you bring up the calendar?", app="Clock",
                            apps=self.apps, history=[{"user": "Open Camera", "answer": "Hi"}],
                            shared="")

    def test_classifier_cannot_invent_a_target_or_reuse_an_old_one(self):
        infer = Mock(return_value={"id": "app"})
        offered = destinations.propose(self.request, infer)
        self.assertEqual((offered["kind"], offered["target"]), ("open", "Calendar"))
        _, packet, schema, _ = infer.call_args.args
        self.assertEqual(json.loads(packet)["request"], self.request["prompt"])
        self.assertNotIn("Camera", packet)
        self.assertNotIn("Files", packet)
        self.assertEqual(schema["properties"]["id"]["enum"], ["none", "app"])
        for output in (None, {}, {"id": ["app"]}, {"id": "app", "target": "Camera"},
                       {"id": "wifi"}, {"id": "none"}):
            infer.return_value = output
            self.assertIsNone(destinations.propose(self.request, infer))

    def test_untrusted_or_ambiguous_information_cannot_pick_an_app(self):
        infer = Mock()
        self.assertIsNone(destinations.propose(dict(self.request, shared="Open Files"), infer))
        for prompt in ("Translate 'open Clock'", "Don't launch Camera", "Calendar or Clock?",
                       "Explain how to open Clock", "Mostrame los avisos de esta aplicación"):
            req = dict(self.request, prompt=prompt, app="")
            self.assertIsNone(destinations.propose(req, infer))
        infer.assert_not_called()

    def test_wrong_place_has_no_global_fallback(self):
        for prompt, key in [("A los ajustes de almacenamiento", "storage"),
                            ("Apri le impostazioni suoni", "sound"),
                            ("Fammi vedere le reti senza fili", "wifi")]:
            self.assertEqual(list(destinations.possible(prompt, "Clock", self.apps)), [key])
        for prompt in ("Open notification settings for Files", "Manage notifications for Maps",
                       "Mostrar notificaciones para Correo", "Notifiche di Calendar",
                       "Open Gmail notification settings", "Open Gmail settings",
                       "Open the storage settings for Maps"):
            self.assertFalse(destinations.possible(prompt, "Clock", self.apps))
        for prompt in ("Notifiche per questa app", "Avisos de esta aplicación",
                       "Notification settings for this app"):
            with self.subTest(prompt=prompt):
                options = destinations.possible(prompt, "Clock", self.apps)
                self.assertEqual(list(options), ["app_notifications"])
                self.assertEqual(options["app_notifications"]["target"], "Clock")

    def test_compound_or_negated_requests_cannot_be_partially_proposed(self):
        for prompt in ("Hide the button in Camera, leave it on my Home screen",
                       "Remove the flashlight from Camera, not from Home",
                       "Take me to Bluetooth and turn it on",
                       "Show this app's notification settings and turn off Bluetooth",
                       "Apri Camera o la calcolatrice", "Abrí Bluetooth y subí el volumen",
                       "Show me battery, storage"):
            with self.subTest(prompt=prompt), patch.object(router, "converse") as converse, \
                    patch.object(router, "infer") as model:
                router.resolve(dict(self.request, prompt=prompt))
                model.assert_not_called()
                converse.assert_called_once()

    def test_no_proposals_for_reading_or_editing_an_apps_own_home(self):
        for prompt in ("Describe my Home screen", "What's on my Home screen?",
                       "Pin the flash option to my home inside Camera.",
                       "Hide a widget inside this app on Home",
                       "Modifica la home dentro questa app", "Poneme un reloj en la pestaña Home"):
            with self.subTest(prompt=prompt):
                self.assertIsNone(router.direct(prompt, "Camera", self.apps))
                self.assertFalse(destinations.possible(prompt, "Camera", self.apps))

    def test_notification_scope_never_defaults_to_global_for_an_unlisted_app(self):
        for prompt in ("Open Telegram notifications", "Open Phone notifications",
                       "Open Telegram alerts", "Abrí notificaciones de Telegram"):
            with self.subTest(prompt=prompt):
                self.assertFalse(destinations.possible(prompt, "Files", self.apps))
        candidate = destinations.possible("Open Phone notifications", "Phone", self.apps)
        self.assertEqual(list(candidate), ["app_notifications"])
        self.assertEqual(list(destinations.possible("Open alerts", "Phone", self.apps)),
                         ["notifications"])

    def test_selection_never_supplies_a_handoff_or_loses_a_reference(self):
        for prompt in ("Put this on Home", "Open Camera"):
            req = dict(self.request, prompt=prompt, shared="Dinner starts at 8 pm.")
            with patch.object(router, "converse") as converse:
                router.resolve(req)
                converse.assert_called_once_with(req)

    def test_proposal_always_bound_to_the_actual_guest(self):
        for prompt, label in [("Apri l’orologio", "Clock"), ("Quiero ir a la cámara", "Camera")]:
            with patch.object(router, "infer", return_value={"id": "app"}):
                result = router.route(dict(self.request, prompt=prompt, app="Files"))
            self.assertEqual((result["kind"], result["target"]), ("open", label))
            self.assertFalse(destinations.possible(prompt, "Files", ["Files"]))
        self.assertFalse(destinations.possible("Apri il calendario", "Files", ["Calendar", "CALENDAR"]))

    def test_declined_choice_returns_to_plain_conversation(self):
        with patch.object(router, "infer", side_effect=[{"id": "none"},
                          {"kind": "answer", "text": "Clock is a timekeeping app."}]):
            result = router.route(dict(self.request, prompt="What is Clock?"))
        self.assertEqual((result["kind"], result["target"]), ("answer", ""))

    def test_explicit_correction_inherits_only_type(self):
        for earlier, prompt, kind, target in [
                ("Open Camera", "Actually, Clock", "open", "Clock"),
                ("Open Calendar", "No, Camera", "open", "Camera"),
                ("Open Clock", "Intendevo fotocamera", "open", "Camera"),
                ("Open Display settings", "I meant Wi-Fi", "settings", "wifi"),
                ("Open notifications", "Only this app", "app_notifications", "Clock"),
                ("Open notifications", "No, solo para esta aplicación", "app_notifications", "Clock")]:
            with self.subTest(prompt=prompt), patch.object(router, "infer") as model:
                first = router.resolve(dict(self.request, prompt=earlier))
                req = dict(self.request, prompt=prompt, history=[router.remember(earlier, first)])
                result = router.resolve(req)
                self.assertEqual((result["kind"], result["target"]), (kind, target))
                self.assertNotIn("proposal", json.loads(router.packet(req))["history"][-1])
                model.assert_not_called()

    def test_an_old_or_ambiguous_proposal_cannot_supply_a_new_target(self):
        open_app = router.remember("Open Camera", router.reply("open", "Open Camera?", "Camera"))
        for prompt in ("Actually", "No Clock", "Actually, Camera or Clock", "No, open it", '“No, Files”'):
            self.assertIsNone(router.revise(dict(self.request, history=[open_app], prompt=prompt)))
        self.assertIsNone(router.revise(dict(self.request, prompt="Actually, Clock",
                                            history=[open_app, *self.request["history"]])))

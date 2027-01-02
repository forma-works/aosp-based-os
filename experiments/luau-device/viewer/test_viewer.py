"""Viewer checks that need neither adb nor an Android guest."""
import http.client
from http.server import ThreadingHTTPServer
import json
import shlex
import struct
import threading
import unittest
from unittest.mock import Mock, patch

import viewer


class Input(unittest.TestCase):
    def command(self, **args):
        return viewer.input_command(args, (1080, 2400))

    def test_positions(self):
        self.assertEqual(self.command(action="tap", x=.5, y=1), "input tap 540 2399")
        self.assertEqual(self.command(action="swipe", x=1, y=0, endX=.25, endY=.5, duration=120),
                         "input swipe 1079 0 270 1200 120")
        self.assertEqual(self.command(action="key", key="APP_SWITCH"), "input keyevent KEYCODE_APP_SWITCH")

    def test_return_to_forma(self):
        self.assertEqual(self.command(action="key", key="FORMA"), "am start -n works.forma.home/.Home")

    def test_foreground_component(self):
        self.assertEqual(viewer.foreground_package(
            b"  mCurrentFocus=Window{2baba u0 com.android.settings/.Settings$DisplaySettingsActivity}\n"),
            "com.android.settings")
        for value in (b"null", b"Window{1 u0 NotificationShade}",
                      b"Window{1 u0 com.android.systemui/.Panel}", b"Window{1 u10 example.other/.Work}",
                      b"Window{1 u0 example.app;cmd/.Screen}", b"Window{1 u0 example.app/.Screen} extra"):
            with self.subTest(value=value):
                self.assertIsNone(viewer.foreground_package(b"mCurrentFocus=" + value))

    @patch.object(viewer.Guest, "run")
    def test_ask_uses_live_focus_only(self, run):
        run.side_effect = [
            b"vsoc_x86_64", b"Physical size: 720x1348",
            b"mCurrentFocus=Window{2ba u0 example.clock/.Clock}", b"Status: ok\nComplete\n",
            b"mCurrentFocus=Window{abc u0 works.forma.ask/.Ask}",
            b"mCurrentFocus=null", b"Status: ok\n",
            b"mCurrentFocus=null", b"Error type 3",
        ]
        guest = viewer.Guest("virtual")
        event = {"action": "key", "key": "ASK", "origin": "untrusted.example"}
        start = "am start -W -n works.forma.ask/.Ask"
        guest.send(event)
        run.assert_called_with("shell", "-T", start + " --es origin example.clock")
        before = run.call_count
        guest.send(event)
        self.assertEqual(run.call_count, before + 1)  # Already open. No relaunch.
        guest.send(event)
        run.assert_called_with("shell", "-T", start)
        with self.assertRaises(viewer.AskUnavailable):
            guest.send(event)

    def test_text_stays_one_argument(self):
        text = """It's "A & B"!  $HOME $(echo unsafe); echo > x | cat # \\"""
        self.assertEqual(shlex.split(self.command(action="text", text=text)), ["input", "text", text])
        self.assertEqual(self.command(action="text", text="a%sb"), "input text a% && input text sb")

    def test_reject_invalid(self):
        for event in (None, {}, {"action": "shell"}, {"action": "key", "key": "POWER"},
                      {"action": "key", "key": ["HOME"]}, {"action": "text", "text": "a\nb"},
                      {"action": "text", "text": "x"*241}, {"action": "tap", "x": True, "y": 1},
                      {"action": "tap", "x": -1, "y": 0}, {"action": "tap", "x": float("nan"), "y": 0},
                      {"action": "swipe", "x": 1, "y": 1, "endX": 1, "endY": 1, "duration": 2001}):
            with self.subTest(event=event), self.assertRaises(ValueError):
                viewer.input_command(event, (100, 100))

    @patch.object(viewer, "CONVERT", None)
    @patch.object(viewer, "Image", None)
    @patch.object(viewer.Guest, "run")
    def test_display_override_and_rotation(self, run):
        frame = b"\x89PNG\r\n\x1a\n" + b"\x00"*8 + struct.pack(">II", 1920, 1080)
        run.side_effect = [b"vsoc_x86_64", b"Physical size: 720x1280\nOverride size: 1080x1920\n",
                           frame, b""]
        guest = viewer.Guest("virtual")
        self.assertEqual(guest.size, (1080, 1920))
        self.assertEqual(guest.screen(), ("image/png", frame))
        guest.send(dict(action="tap", x=1, y=1))
        run.assert_called_with("shell", "-T", "input tap 1919 1079")

    def test_browser_origins(self):
        host = "8080-cs-example.cs-europe-west1-example.cloudshell.dev"
        self.assertTrue(viewer.allowed({"Host": "8080-test.cloudshell.dev"}))
        self.assertFalse(viewer.allowed({"Host": host + ".example.org"}))
        self.assertTrue(viewer.allowed({"Host": host, "Origin": "https://" + host}))
        self.assertTrue(viewer.allowed({"Host": "localhost:8080", "Origin": "https://" + host}))
        self.assertFalse(viewer.allowed({"Host": "attacker.example"}))
        self.assertFalse(viewer.allowed({"Host": host, "Origin": "https://8080-other.cloudshell.dev"}))
        self.assertFalse(viewer.allowed({"Host": "127.0.0.1:8080", "Sec-Fetch-Site": "cross-site"}))

    def test_http_input_gate(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), viewer.Viewer) as server:
            server.guest = Mock()
            worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .03})
            worker.start()
            try:
                def post(key="BACK", **headers):
                    client = http.client.HTTPConnection(*server.server_address, timeout=3)
                    try:
                        client.request("POST", "/input", json.dumps(dict(action="key", key=key)), headers)
                        reply = client.getresponse()
                        return reply.status, json.loads(reply.read())["ok"]
                    finally:
                        client.close()

                headers = {"Content-Type": "application/json", "X-Forma": "1"}
                self.assertEqual(post(), (403, False))
                self.assertEqual(post(**{"X-Forma": "1"}), (415, False))
                self.assertEqual(post(Origin="https://attacker.example", **headers), (403, False))
                server.guest.send.assert_not_called()
                self.assertEqual(post(**headers), (200, True))
                server.guest.send.assert_called_once_with({"action": "key", "key": "BACK"})
                server.guest.send.side_effect = viewer.AskUnavailable
                self.assertEqual(post(key="ASK", **headers), (409, False))
            finally:
                server.shutdown()
                worker.join()

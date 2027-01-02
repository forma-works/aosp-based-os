import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import Mock, patch
import uuid

import listen

TICKET = str(uuid.uuid4())
DEST = "files/reply-" + TICKET
REQUEST = dict(prompt="Which app is this?", app="Clock", history=[], apps=["Clock", "Calculator"])
ANSWER = dict(kind="answer", text="Clock ⏱", target="")


def packet(ticket=TICKET, **fields):
    return (ticket + "\n" + json.dumps({**REQUEST, **fields}, ensure_ascii=False)).encode()


class Relay(unittest.TestCase):
    def setUp(self):
        self.files = {"files/ask": packet()}
        self.props = {"ro.kernel.qemu": b"0", "ro.product.device": b"vsoc_x86_64_only",
                      "sys.boot_completed": b"1", "ro.product.cpu.abi": b"x86_64"}
        self.route = Mock(return_value=ANSWER)
        patcher = patch.object(listen.Guest, "shell", side_effect=self.shell)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.guest = listen.Guest("synthetic")

    def shell(self, command, *args, data=b"", check=True):
        if command == "getprop":
            return self.props[args[0]]
        if command == "head":
            return self.files.get(args[-1], b"")[:int(args[1])]
        if command == "tee":
            self.assertNotEqual(args[0], DEST)
            self.files[args[0]] = data
        elif command == "mv":
            self.assertNotIn(args[1], self.files)
            self.files[args[1]] = self.files.pop(args[0])
        elif command == "rm":
            self.files.pop(args[-1], None)
        else:
            self.fail("Unexpected command")

    def test_guest_selection_and_package(self):
        self.assertEqual(self.guest.adb, ["adb", "-s", "synthetic", "shell", "-T",
                                          "run-as", "works.forma.ask"])
        for key, value in [("ro.product.device", b"physical"), ("sys.boot_completed", b"0"),
                           ("ro.product.cpu.abi", b"arm64-v8a")]:
            with patch.dict(self.props, {key: value}), self.assertRaises(ValueError):
                listen.Guest("other")
        self.props.update({"ro.kernel.qemu": b"1", "ro.product.device": b"other"})
        listen.Guest("emulator")

    def test_bad_request_never_reaches_router(self):
        turn = dict(user="hello", answer="hello")
        for raw in [b"bad", packet("invalid"), packet(TICKET.upper()), packet("../../../"),
                    packet(prompt=" \t"), packet(prompt="x"*501), packet(app=1),
                    packet(shared="x"*2001), packet(apps="Clock"), packet(apps=["a"]*81),
                    packet(apps=[""]), packet(history=[turn]*4), packet(history=["hello"]),
                    packet(history=[{**turn, "extra": True}]), packet(history=[dict(turn, answer="x"*4001)]),
                    packet(history=[dict(turn, user=None)]), packet(private="other"),
                    packet() + b"\xff", packet() + b" " * listen.MAX_BYTES]:
            self.files["files/ask"] = raw
            with self.assertRaises(ValueError):
                self.guest.poll(self.route)
        self.route.assert_not_called()
        self.assertEqual(list(self.files), ["files/ask"])

    def test_atomic_reply_and_no_duplicate_on_restart(self):
        self.guest.poll(self.route)
        self.guest.poll(self.route)
        listen.Guest("synthetic").poll(self.route)
        self.route.assert_called_once_with({**REQUEST, "shared": ""})
        self.assertEqual(set(self.files), {"files/ask", DEST})
        ticket, body = self.files[DEST].decode().split("\n", 1)
        self.assertEqual((ticket, json.loads(body)), (TICKET, ANSWER))

    def test_cancel_before_inference(self):
        self.guest.pending = Mock(side_effect=[packet(), b""])
        self.guest.poll(self.route)
        self.route.assert_not_called()
        self.assertNotIn(DEST, self.files)

    def test_new_question_during_inference(self):
        new = str(uuid.uuid4())

        def replace(request):
            self.files["files/ask"] = packet(new, shared="Lunedì\n☀", history=[dict(user="a", answer="b")])
            return ANSWER

        self.guest.poll(replace)
        self.assertEqual(list(self.files), ["files/ask"])
        self.guest.poll(self.route)
        self.assertEqual(self.route.call_args.args[0]["shared"], "Lunedì\n☀")
        self.assertIn("files/reply-" + new, self.files)

    def test_error_reply_leaks_no_message(self):
        self.route.side_effect = TimeoutError("private content")
        with contextlib.redirect_stderr(io.StringIO()) as log:
            self.guest.poll(self.route)
        self.assertNotIn("private content", log.getvalue())
        self.assertEqual(json.loads(self.files[DEST].split(b"\n", 1)[1]), listen.ERROR)

    def test_targets_are_scoped_to_the_request(self):
        for kind, allowed, invalid in [("open", "Calculator", "Unlisted"), ("home", "", "Clock"),
                                       ("settings", "display", "unsupported"), ("app_info", "Clock", ""),
                                       ("app_notifications", "Clock", "Calculator")]:
            listen.validate_reply(dict(ANSWER, kind=kind, target=allowed), REQUEST)
            with self.assertRaises(ValueError):
                listen.validate_reply(dict(ANSWER, kind=kind, target=invalid), REQUEST)
        for result in [dict(ANSWER, kind="shell"), dict(ANSWER, url="https://example.com"),
                       dict(ANSWER, text="x"*4001), dict(ANSWER, target=1)]:
            with self.assertRaises(ValueError):
                listen.validate_reply(result, REQUEST)

    def test_transport_timeout_cleans_unpublished_file(self):
        self.guest.pending = Mock(side_effect=[packet(), packet(), subprocess.TimeoutExpired("adb", 1)])
        with self.assertRaises(subprocess.TimeoutExpired):
            self.guest.poll(self.route)
        self.assertEqual(list(self.files), ["files/ask"])

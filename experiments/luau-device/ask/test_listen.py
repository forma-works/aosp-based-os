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
TOP = b"ActivityRecord{47415443 u0 works.forma.ask/.Ask t18}"
CLOCK = b"ActivityRecord{215856598 u0 com.android.deskclock/.DeskClock t14}"
VISIBLE = b"mVisibleRequested=true mVisible=true mClientVisible=true reportedDrawn=true reportedVisible=true"
HIDDEN = VISIBLE.replace(b"true", b"false")


def entry(record, flags=VISIBLE):
    return b"    * Hist #0: " + record + b"\n       " + flags + b"\n"


STACK = b"  topResumedActivity=" + TOP + b"\n" + entry(TOP) + entry(CLOCK)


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
                           ("ro.product.cpu.abi", b"x86")]:
            with patch.dict(self.props, {key: value}), self.assertRaises(ValueError):
                listen.Guest("other")
        self.props.update({"ro.kernel.qemu": b"1", "ro.product.device": b"other"})
        listen.Guest("emulator")

    def test_arm64_emulator_only(self):
        self.props.update({"ro.kernel.qemu": b"1", "ro.product.device": b"emu64a",
                           "ro.product.cpu.abi": b"arm64-v8a"})
        listen.Guest("emulator")
        self.props["ro.kernel.qemu"] = b"0"
        with self.assertRaises(ValueError):
            listen.Guest("physical")

    def test_one_visible_owner_package(self):
        other = CLOCK.replace(b"deskclock", b"calendar")
        system = CLOCK.replace(b"deskclock", b"systemui")
        self.assertEqual(listen.tile_origin(STACK + entry(other, HIDDEN) + entry(system)),
                         "com.android.deskclock")
        self.assertEqual(listen.tile_origin(STACK + entry(CLOCK)), "com.android.deskclock")
        # Android 17 aligns the history index. Test the device-side filter too.
        padded = STACK.replace(b"Hist #", b"Hist  #")
        projection = subprocess.run(["sh", "-c", listen.PROJECTION.partition(" | ")[2]],
                                    input=padded, capture_output=True, check=True).stdout
        self.assertEqual(listen.tile_origin(projection), "com.android.deskclock")
        for ambiguous in (b"", STACK.replace(TOP, CLOCK, 1), STACK.replace(entry(TOP), b""),
                          STACK.replace(entry(TOP), entry(TOP, HIDDEN)), STACK + STACK,
                          STACK + entry(other), STACK + entry(other.replace(b"u0", b"u10")),
                          STACK.replace(CLOCK, system), STACK.replace(CLOCK, CLOCK.replace(b"u0", b"u10")),
                          STACK.replace(entry(CLOCK), entry(CLOCK, HIDDEN)),
                          STACK.replace(b"deskclock", b"bad;command"),
                          STACK.replace(b"mVisible=true", b"mVisible=false"),
                          STACK.replace(entry(CLOCK), entry(CLOCK, b""))):
            with self.subTest(stack=ambiguous):
                self.assertEqual(listen.tile_origin(ambiguous), "")

    @patch("listen.subprocess.run")
    def test_origin_requires_exact_new_id_and_no_inference(self, run):
        self.guest.poll(self.route)
        self.files.clear()
        self.guest.poll(self.route)
        self.route.reset_mock()
        for malformed in (b"\xff", TICKET.upper().encode(), TICKET.encode() + b"\n", b"bad"):
            self.files["files/origin"] = malformed
            with self.assertRaises(ValueError):
                self.guest.poll(self.route)
        run.assert_not_called()
        ticket = str(uuid.uuid4())
        self.files["files/origin"] = ticket.encode()
        run.return_value.stdout = STACK
        self.guest.poll(self.route)
        self.guest.poll(self.route)
        run.assert_called_once()
        self.assertEqual(run.call_args.args[0], ["adb", "-s", "synthetic", "shell", "-T", listen.PROJECTION])
        self.route.assert_not_called()
        self.assertEqual(self.files["files/reply-" + ticket],
                         ticket.encode() + b'\n{"package":"com.android.deskclock"}')

    def test_tile_cancel_before_and_during_lookup(self):
        self.files.clear()
        ticket = TICKET.encode()
        self.guest.origin_request = Mock(side_effect=[ticket, b"", ticket, ticket, b""])
        with patch("listen.subprocess.run") as run:
            run.return_value.stdout = STACK
            self.guest.poll(self.route)
            run.assert_not_called()
            self.guest.poll(self.route)
            run.assert_called_once()
        self.route.assert_not_called()
        self.assertEqual(self.files, {})

    def test_tile_projection_failure_falls_back_to_general(self):
        self.files = {"files/origin": TICKET.encode()}
        with patch("listen.subprocess.run", side_effect=subprocess.TimeoutExpired("adb", 3)):
            self.guest.poll(self.route)
        self.assertEqual(self.files[DEST], TICKET.encode() + b'\n{"package":""}')
        self.route.assert_not_called()

    def test_bad_request_never_reaches_router(self):
        turn = dict(user="hello", answer="hello")
        for raw in [b"bad", packet("invalid"), packet(TICKET.upper()), packet("../../../"),
                    packet(prompt=" \t"), packet(prompt="x"*501), packet(app=1),
                    packet(shared="x"*2001), packet(apps="Clock"), packet(apps=["a"]*81),
                    packet(apps=[""]), packet(history=[turn]*4), packet(history=["hello"]),
                    packet(history=[{**turn, "extra": True}]), packet(history=[dict(turn, answer="x"*4001)]),
                    packet(history=[dict(turn, user=None)]), packet(private="other"),
                    packet(history=[dict(turn, proposal="Clock")]),
                    packet() + b"\xff", packet() + b" " * listen.MAX_BYTES]:
            self.files["files/ask"] = raw
            with self.assertRaises(ValueError):
                self.guest.poll(self.route)
        self.route.assert_not_called()
        self.assertEqual(list(self.files), ["files/ask"])

    def test_accept_only_known_proposal_categories(self):
        for value in ("open", "notifications", "settings"):
            turn = dict(user="Open Clock", answer="Open Clock?", proposal=value)
            self.assertEqual(listen.parse_request(packet(history=[turn]))[1]["history"], [turn])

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

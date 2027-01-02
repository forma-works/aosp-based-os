from contextlib import contextmanager
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import bridge
import local_model


@contextmanager
def author_cli(*options, mode="planned"):
    argv = ["bridge.py", "--serial", "synthetic", "--" + mode, *options]
    planner = Mock()
    module = "intent" if mode == "planned" else "grounded"
    with tempfile.TemporaryDirectory() as work, patch.object(Path, "home", return_value=Path(work)), \
            patch.object(sys, "argv", argv), patch.object(sys, "path", sys.path.copy()), \
            patch.dict(sys.modules, {"guest": Mock(), module: planner}), \
            patch("sys.stdout", io.StringIO()), patch("sys.stderr", io.StringIO()):
        yield planner


class AuthorTest(unittest.TestCase):
    def test_guest_lock_screen(self):
        from check import check_keyguard
        device = Mock()
        for policy in [b"", b"showing=true\n", b"  KeyguardServiceDelegate\n    showing=false\n"]:
            device.shell.return_value = policy
            check_keyguard(device)
        device.shell.return_value = b"  KeyguardServiceDelegate\n    showing=true\n    inputRestricted=true\n"
        with self.assertRaisesRegex(RuntimeError, "Unlock the Android guest"):
            check_keyguard(device)
        device.shell.assert_called_with("dumpsys", "window", "policy", check=False)

    def test_literal(self):
        for text in ['Mañana', '"; error("x") --', '\\123', '🔑', 'a]]']:
            value = bridge.literal(text)
            self.assertRegex(value, r'^"(?:\\[0-9]{3})+"$')
            self.assertEqual(bytes(map(int, value[2:-1].split('\\'))).decode(), text)
        for value in [False, {}, 1, '', 'foo\ncount', 'a\tb', 'a' * 101, 'a\u202e']:
            with self.assertRaises(ValueError):
                bridge.literal(value)

    def test_envelope(self):
        base = [['v1','mint','Today']]
        self.assertIn(b'local edits', bridge.program(base, [['theme','night']]))
        for bad in [{}, 'text', [[]], ['ab'], [['add', 42]], [['x','y']] * 21,
                    [['x', 'ç' * 100, 'ç' * 100]] * 20]:
            with self.assertRaises(ValueError):
                bridge.program(base, bad)

    def test_request(self):
        data = b'23fa0ed8-7f10-43a6-ba8c-96caa476d1dc\nAdd tea\nv1\tmint\tToday'
        _, prompt, base = bridge.parse_request(data)
        self.assertEqual((prompt, base), ('Add tea', [['v1','mint','Today']]))
        for raw in [data[1:], b'', data.replace(b'Add tea', b'')]:
            with self.assertRaises(ValueError):
                bridge.parse_request(raw)

    def test_private_journal_is_rejected_before_authoring(self):
        guest = object.__new__(bridge.Guest)
        data = b'23fa0ed8-7f10-43a6-ba8c-96caa476d1dc\nChange goal\nv1\tmint\tToday'
        counter = b'\ncount\twater\tAgua\t6'
        check = b'\ncheck\tbag\tMochila\t-'
        bridge.parse_request(data + counter + check)
        for extra in [counter + b'\t3', check + b'\t1', b'\n\nv1\tblue\tYesterday',
                      b'\napp\tprivate\tItem\t-', counter * 9]:
            with self.subTest(extra=extra):
                guest.shell = Mock(return_value=data + extra)
                author = Mock()
                with self.assertRaises(ValueError):
                    guest.respond("unused", author)
                author.assert_not_called()
                guest.shell.assert_called_once_with("run-as", bridge.PACKAGE, "cat", "files/ask")

    def test_cancel_before_inference(self):
        guest = object.__new__(bridge.Guest)
        guest.pending = lambda: None
        author = Mock()
        with self.assertRaises(ValueError):
            guest.respond("unused", author, ("old", "cancelled", []))
        author.assert_not_called()

    def test_delayed_acknowledgement(self):
        guest = Mock()
        first = ("a", "One", [])
        second = ("b", "Two", [])
        guest.pending.side_effect = [None, first, first, None, second, second, KeyboardInterrupt]
        with patch.object(bridge.time, "sleep"), self.assertRaises(KeyboardInterrupt):
            bridge.listen(guest, "runner", None)
        self.assertEqual([call.args[-1] for call in guest.respond.call_args_list], [first, second])

    def test_invalid_author_output_is_never_run(self):
        guest = object.__new__(bridge.Guest)
        guest.request = lambda: ("id", "invalid", [["v1", "blue", "Home"]])
        guest.deliver = Mock()
        guest.shell = Mock()
        with self.assertRaises(ValueError):
            guest.respond("runner", lambda *_: [["title", "hello\nworld"]])
        guest.shell.assert_not_called()
        guest.deliver.assert_called_once_with("id", b"declined")

    def test_clarify_is_a_fixed_reply_only(self):
        guest = object.__new__(bridge.Guest)
        guest.request = lambda: ("id", "move one", [["v1", "blue", "Home"]])
        guest.deliver = Mock()
        guest.shell = Mock()
        author = Mock(side_effect=bridge.ClarificationNeeded("untrusted text"))
        self.assertEqual(guest.respond("runner", author), b"clarify")
        guest.deliver.assert_called_once_with("id", b"clarify")
        guest.deliver.reset_mock()
        with self.assertRaises(ValueError):
            guest.respond("runner", lambda *_: "clarify")
        guest.deliver.assert_called_once_with("id", b"declined")
        guest.shell.assert_not_called()

    def test_script_planner_uses_same_exception_and_ticket(self):
        # Loading bridge.py as __main__ must still catch exceptions imported by intent.
        ticket = b"23fa0ed8-7f10-43a6-ba8c-96caa476d1dc"
        request = ticket + b"\nMove one\nv1\tblue\tHome\ncheck\tbag\tBag\t-\ncheck\tkey\tKey\t-"
        props = {"ro.kernel.qemu": b"1", "sys.boot_completed": b"1", "ro.product.cpu.abi": b"x86_64"}

        def adb(command, **kwargs):
            if "getprop" in command:
                return Mock(stdout=props[command[-1]])
            return Mock(stdout=request if "cat" in command else b"")

        with author_cli() as planner, patch.object(subprocess, "run", side_effect=adb) as shell:
            planner.infer.side_effect = bridge.ClarificationNeeded("do not display")
            runpy.run_path(str(bridge.HERE / "bridge.py"), run_name="__main__")
        planner.infer.assert_called_once()
        sent = [call.kwargs["input"] for call in shell.call_args_list if call.kwargs.get("input")]
        self.assertEqual(sent, [ticket + b"\nclarify"])
        targets = [call.args[0][-1] for call in shell.call_args_list if "mv" in call.args[0]]
        self.assertEqual(targets, ["files/reply-" + ticket.decode()])

    def test_experimental_listeners_and_exclusive_modes(self):
        for mode, conflict in (("planned", "--grounded"), ("grounded", "--planned")):
            with self.subTest(mode=mode), patch.object(bridge, "Guest") as guest:
                with author_cli("--listen", mode=mode) as author, patch.object(bridge, "listen") as listen:
                    bridge.main()
                    self.assertIs(listen.call_args.args[-1], author.infer)
                for other in [(conflict,), ("--local",), ("--codex",), ("--edits", "file")]:
                    with author_cli(*other, mode=mode), self.assertRaises(SystemExit) as invalid:
                        bridge.main()
                    self.assertEqual(invalid.exception.code, 2)
                guest.assert_called_once_with("synthetic")

    def test_manual_adapter_without_inference(self):
        def answer(args, **kw):
            self.assertIn(b'"request": "new goal"', kw['input'])
            self.assertIn('read-only', args)
            args[args.index('-o') + 1].write_text('[["theme","mint"]]')
        with patch.object(subprocess, 'run', answer):
            self.assertEqual(bridge.codex('new goal', []), [['theme', 'mint']])


class IntentTest(unittest.TestCase):
    base = [["v1", "blue", "Home"], ["clock", "rome", "Rome", "Europe/Rome"]]
    report = base + [["ledger", "id", "Trip", "ARS|category|meal:Food,bus:Transit"]]

    def test_example_contract(self):
        actions = {template["properties"]["action"]["enum"][0]
                   for template in local_model.SCHEMA["oneOf"]}
        self.assertEqual({reply["action"] for _, reply in local_model.EXAMPLES}, actions)
        self.assertEqual({reply["kind"] for _, reply in local_model.EXAMPLES
                          if reply["action"] == "create"}, {"clock", "count", "check", "note"})
        layout = [["v1", "blue", "Home"], ["clock", "tokyo", "Tokyo", "Asia/Tokyo"],
                  ["count", "books", "Books", "4"],
                  ["ledger", "shop", "Costs", "ARS|category|market:Groceries"]]
        for request, reply in local_model.EXAMPLES:
            with self.subTest(example=request):
                action = reply["action"]
                base = layout[:1] if action == "create" else layout
                if action == "expenses":
                    base = layout[:3] + [["ledger", "shop", "Costs", "ARS|day|gear:Equipment"]]
                edits = local_model.compile_intent(reply, base)
                self.assertEqual(len(edits), 0 if action == "decline" else 1)
                if action == "expenses":
                    self.assertIn("gear:Equipment", edits[0][-1])
                    for label in reply["add"]:
                        self.assertIn(":" + label, edits[0][-1])

    def test_expense_projection(self):
        reply = dict(action="expenses", currency="EUR", group="payment", add=["Lodging"])
        self.assertEqual(local_model.compile_intent(reply, self.report),
                         [["update", "ledger", "id", "Trip",
                           "EUR|payment|meal:Food,bus:Transit,lodging:Lodging"]])
        self.assertEqual(local_model.compile_intent(
            dict(action="rename", old="food", new="Meals"), self.report)[0][-1],
            "ARS|category|meal:Meals,bus:Transit")

    def test_category_ids(self):
        result = local_model.compile_intent(dict(action="expenses", currency="keep",
            group="keep", add=["Comida", "Transporte", "Café", "Cafe"]), self.base)
        self.assertEqual(result[0][-1], "ARS|category|comida:Comida,transport:Transporte,cafe:Café,cafea:Cafe")
        self.assertEqual(local_model.compile_intent(dict(action="expenses", currency="keep",
                         group="keep", add=["Food"]), self.report), [])

    def test_invalid_changes(self):
        for intent in [None, [], {"action":"rename"}, dict(action="expenses", currency="USD", group="day", add=[]),
                dict(action="expenses", currency="EUR", group="payment", add=["X,Y"]),
                dict(action="expenses", currency="EUR", group="payment", add=["A","B","C","D"]),
                dict(action="rename", old="Food", new="Transit"),
                dict(action="edit", id="id", label="Food", value="100"),
                dict(action="remove", id="unknown"), dict(action="theme", value="mint", extra="read")]:
            with self.assertRaises(ValueError):
                local_model.compile_intent(intent, self.report)

    def test_external_clauses(self):
        edit = [["theme", "mint"]]
        for prompt in ["Green, then notify Tom", "Usá verde y avisále a José",
                       "Green and please email me the report", "Verde y pagá el alquiler"]:
            with self.subTest(prompt=prompt):
                self.assertEqual(local_model.review(prompt, self.base, edit), [])
        note = [["add", "note", "todo", "Cook and email Lee", "-"]]
        self.assertIs(local_model.review("Note: Cook and email Lee", self.base, note), note)
        self.assertEqual(local_model.review("Note: Cook and email Lee and text Pat", self.base, note), [])

    def test_ledger_scope(self):
        edit = [["update", *self.report[2][:-1], "EUR|day|meal:Food,bus:Transit"]]
        for prompt in ["Cargá ARS 25 por café", "Add $7.50 for tea", "Usá 850 pesos por euro",
                       "Create another ledger", "Abrí otra lista de gastos"]:
            with self.subTest(prompt=prompt):
                self.assertEqual(local_model.review(prompt, self.report, edit), [])
        for prompt in ["Use EUR and group by day", "Agregá otro rubro a mis gastos",
                       "Add another category to the expense list"]:
            self.assertIs(local_model.review(prompt, self.report, edit), edit)

    def test_reorder_target(self):
        edit = [["first", "id"]]
        for prompt in ["Trip first", "Mové los gastos arriba", "Show the expense view first"]:
            self.assertIs(local_model.review(prompt, self.report, edit), edit)
        for prompt in ["Move something", "Put it above Rome", "Trips first"]:
            self.assertEqual(local_model.review(prompt, self.report, edit), [])
        clocks = self.base + [["clock", "lima", "Lima", "America/Lima"]]
        self.assertEqual(local_model.review("Clock first", clocks, [["first", "lima"]]), [])

    def test_wire_reply(self):
        with patch.object(local_model.http.client, "HTTPConnection") as factory:
            client = factory.return_value
            response = client.getresponse.return_value
            response.status = 200
            choice = dict(finish_reason="stop", message=dict(content='{"action":"first","id":"id"}'))
            response.read.return_value = json.dumps(dict(choices=[choice])).encode()
            self.assertEqual(local_model.infer("Expenses first", self.report), [["first","id"]])
            factory.assert_called_once_with("127.0.0.1", 18085, timeout=120)
            client.close.assert_called_once()
            for code, body in [(302, b""), (200, b"{}"), (200, b" " * 65537)]:
                response.status = code
                response.read.return_value = body
                with self.assertRaises(ValueError):
                    local_model.infer("Expenses first", self.report)


if __name__ == '__main__':
    unittest.main()

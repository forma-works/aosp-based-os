import subprocess
import unittest
from unittest.mock import Mock, patch
import bridge


class AuthorTest(unittest.TestCase):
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

    def test_manual_adapter_without_inference(self):
        def answer(args, **kw):
            self.assertIn(b'"request": "new goal"', kw['input'])
            self.assertIn('read-only', args)
            args[args.index('-o') + 1].write_text('[["theme","mint"]]')
        with patch.object(subprocess, 'run', answer):
            self.assertEqual(bridge.codex('new goal', []), [['theme', 'mint']])


if __name__ == '__main__':
    unittest.main()

import subprocess
import unittest
from unittest.mock import patch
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

    def test_manual_adapter_without_inference(self):
        def answer(args, **kw):
            self.assertIn(b'"request": "new goal"', kw['input'])
            self.assertIn('read-only', args)
            args[args.index('-o') + 1].write_text('[["theme","mint"]]')
        with patch.object(subprocess, 'run', answer):
            self.assertEqual(bridge.codex('new goal', []), [['theme', 'mint']])


if __name__ == '__main__':
    unittest.main()

import json
import unittest
from unittest.mock import patch

from author import infer, packet
from evaluate import cases
from grammar import grammar


class ConstrainedTest(unittest.TestCase):
    def test_exact_width_and_count(self):
        for width in range(1, 4):
            for count in range(1, 4):
                rules = grammar(width, count).splitlines()
                self.assertIn(')? "]}"', rules[0])
                self.assertEqual(rules[0].count(" rule") + 1, count)
                self.assertIn("var ::= [" + "xyz"[:width] + "]", rules)
                self.assertEqual(len(rules[6:]), 2**width - 1)
        with self.assertRaises(ValueError):
            grammar(4, 1)

    @patch("author.http.client.HTTPConnection")
    def test_only_decoding_changes(self, client):
        response = client.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"choices":[{"message":{"content":"{}"},"finish_reason":"stop"}]}'
        data = packet(cases("controls")[1], "es", True)
        def request(mode):
            infer(data, mode)
            return json.loads(client.return_value.request.call_args.args[2])
        original, constrained = request(False), request(True)
        self.assertIn("json_schema", original.pop("response_format"))
        self.assertEqual(constrained.pop("grammar"), grammar(2, 2))
        self.assertEqual(original, constrained)

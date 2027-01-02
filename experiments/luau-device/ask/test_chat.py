"""Simulate terminal use with the real command router and stubbed inference."""
import io
import unittest
from unittest.mock import patch

import chat


class Chat(unittest.TestCase):
    def setUp(self):
        def replace(name, *args):
            change = patch(name, *args)
            self.addCleanup(change.stop)
            return change.start()
        self.output = replace("sys.stdout", io.StringIO())
        self.error = replace("sys.stderr", io.StringIO())
        self.model = replace("chat.router.converse")
        self.model.return_value = {"kind": "answer", "text": "Test answer", "target": ""}

    def session(self, *lines):
        with patch("sys.stdin", io.StringIO("\n".join(lines) + "\n")):
            self.assertEqual(chat.main([]), 0)
        return self.output.getvalue()

    def test_commands_cannot_change_the_selected_app(self):
        text = self.session("/app Files", "Open Calculator", "Show notification settings for this app",
                            "Open Wi-Fi settings", "What app am I in?", "/stop", "/share ignored")
        self.assertIn("Proposal only › Open Calculator?", text)
        self.assertIn("notification settings for Files?", text)
        self.assertIn("Proposal only › Open Wi-Fi settings?", text)
        self.assertIn("You're in Files.", text)
        self.assertNotIn("Shared text attached", text)
        self.model.assert_not_called()

    def test_share_turns_and_reset(self):
        self.session("/share Open Calculator", "Summarize", "What else?", "/reset", "New topic",
                     "/share Other", "/app Camera", "New app", "/quit")
        first, follow, reset, moved = [call.args[0] for call in self.model.call_args_list]
        self.assertEqual(first["shared"], "Open Calculator")
        self.assertEqual(follow["shared"], first["shared"])
        self.assertEqual(follow["history"], [{"user": "Summarize", "answer": "Test answer"}])
        for item in (reset, moved):
            self.assertEqual((item["history"], item["shared"]), ([], ""))
        self.assertEqual(moved["app"], "Camera")

    def test_limited_history_and_eof(self):
        self.session("one", "two", "three", "four", "five")
        recent = self.model.call_args.args[0]["history"]
        self.assertEqual([turn["user"] for turn in recent], ["two", "three", "four"])

    def test_failed_inference_is_not_an_answer(self):
        self.model.side_effect = TimeoutError
        self.assertEqual(chat.main(["--prompt", "Where are we?"]), 3)
        self.assertIn("127.0.0.1:18085", self.error.getvalue())
        self.assertFalse(self.output.getvalue())
        self.model.side_effect = [ConnectionError(), self.model.return_value]
        self.session("first", "second")
        self.assertEqual(self.model.call_args.args[0]["history"], [])

    def test_one_shot(self):
        self.model.return_value["text"] = "Message\x1b[2J"
        self.assertEqual(chat.main(["--app", "Files", "--share", "Example",
                                    "--prompt", "Explain"]), 0)
        request = self.model.call_args.args[0]
        self.assertEqual((request["app"], request["shared"]), ("Files", "Example"))
        self.assertIn("Forma › Message", self.output.getvalue())
        self.assertNotIn("\x1b", self.output.getvalue())

    def test_limits(self):
        self.assertEqual(chat.main(["--prompt", "x" * 501]), 2)
        self.session("/share " + "x"*2001, "/app " + "y"*101, "What app am I in?")
        self.assertIn("You're in Clock.", self.output.getvalue())
        self.model.assert_not_called()


if __name__ == "__main__":
    unittest.main()

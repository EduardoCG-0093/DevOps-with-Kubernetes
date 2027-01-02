"""Offline tests. No external requests."""
import json
import unittest
from unittest.mock import patch

import reminder

ENV = dict(WIKI_RANDOM="https://en.wikipedia.org/wiki/Special:Random",
           WIKI_API="https://en.wikipedia.org/w/api.php", TODO_MAX_LENGTH="140",
           TODO_ORIGIN="http://todo-backend-svc", TODO_PATH="/todos")


class ReminderTests(unittest.TestCase):
    def test_location(self):
        source = ENV["WIKI_RANDOM"]
        for path in ["/wiki/Linux", "https://en.wikipedia.org/wiki/Linux"]:
            self.assertEqual(reminder.article(source, path, 140), "Read https://en.wikipedia.org/wiki/Linux")
        for path in ["//other.example/wiki/X", "/wiki/Special%3ARandom", "/wiki/", "/wiki/" + "a"*140]:
            self.assertIsNone(reminder.article(source, path, 140))

    @patch("reminder.request")
    def test_single_post(self, request):
        text = "Read https://en.wikipedia.org/wiki/History"
        request.side_effect = [(302, "/wiki/History", b""), (201, None, json.dumps(dict(id=10, text=text)))]
        reminder.main(ENV)
        self.assertEqual(request.call_count, 2)
        request.assert_called_with("http://todo-backend-svc/todos", ENV, {"text": text})

    @patch("reminder.request")
    def test_long_title(self, request):
        request.side_effect = [(302, "/wiki/" + "a"*140, b""),
                               (200, None, b'{"query":{"random":[{"title":"Mexico City"}]}}')]
        self.assertEqual(reminder.choose(ENV), "Read https://en.wikipedia.org/wiki/Mexico_City")

    @patch("reminder.request")
    def test_rate_limit(self, request):
        request.return_value = (429, None, b"")
        with self.assertRaises(RuntimeError):
            reminder.main(ENV)
        self.assertEqual(request.call_count, 1)

    @patch("reminder.request")
    def test_no_duplicate_on_timeout(self, request):
        request.side_effect = [(302, "/wiki/Linux", b""), TimeoutError()]
        with self.assertRaises(TimeoutError):
            reminder.main(ENV)
        self.assertEqual(request.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)

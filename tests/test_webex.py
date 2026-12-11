"""Tests for webex.py. requests.post is mocked, so nothing is really sent."""

import os
import unittest
from unittest import mock

import requests

from tests.helpers import fake_response, make_result
from veriapi import webex
from veriapi.models import CheckOutcome
from veriapi.webex import WebexError

SETTINGS = {"WEBEX_BOT_TOKEN": "token123", "WEBEX_ROOM_ID": "room456"}


class SummaryTests(unittest.TestCase):
    def test_empty_session(self):
        self.assertIn("No requests", webex.build_summary([]))

    def test_counts_requests_and_checks(self):
        good = make_result(status=200, checks=[CheckOutcome("status 200", True)])
        good.elapsed_ms = 100
        bad = make_result(status=404, reason="Not Found", checks=[CheckOutcome("status 200", False)])
        bad.elapsed_ms = 300
        text = webex.build_summary([good, bad])
        self.assertIn("Requests: **2** (1 successful", text)
        self.assertIn("1/2", text)
        self.assertIn("slowest: 300 ms", text)
        self.assertIn("→ 404", text)

    def test_jenkins_message(self):
        env = {"BUILD_NUMBER": "12", "GIT_COMMIT": "abcdef1234", "BUILD_URL": "http://localhost:8080/job/12/"}
        text = webex.build_jenkins_message("SUCCESS", env, "Add XML parser", "Micah")
        self.assertIn("build #12 passed", text)
        self.assertIn("abcdef1", text)
        self.assertIn("Add XML parser", text)
        self.assertIn("Micah", text)
        self.assertIn("FAILED", webex.build_jenkins_message("FAILURE", env))


@mock.patch.dict(os.environ, SETTINGS, clear=True)
@mock.patch("veriapi.webex.requests.post")
class SendMessageTests(unittest.TestCase):
    # The message goes to the right room with the bot token
    def test_sends_markdown(self, post):
        post.return_value = fake_response(200, body='{"id": "msg1"}')
        post.return_value.json.return_value = {"id": "msg1"}
        self.assertEqual(webex.send_message("**hi**"), "msg1")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer token123")
        self.assertEqual(post.call_args.kwargs["json"], {"roomId": "room456", "markdown": "**hi**"})
        self.assertTrue(post.call_args.args[0].startswith("https://"))

    def test_bad_token(self, post):
        post.return_value = fake_response(401, "Unauthorized")
        with self.assertRaises(WebexError) as ctx:
            webex.send_message("hi")
        self.assertIn("token", str(ctx.exception))

    def test_unknown_room(self, post):
        post.return_value = fake_response(404, "Not Found")
        with self.assertRaises(WebexError) as ctx:
            webex.send_message("hi")
        self.assertIn("WEBEX_ROOM_ID", str(ctx.exception))

    def test_no_internet(self, post):
        post.side_effect = requests.exceptions.ConnectionError()
        with self.assertRaises(WebexError):
            webex.send_message("hi")

    def test_command_line(self, post):
        post.return_value = fake_response(200)
        post.return_value.json.return_value = {"id": "x"}
        self.assertEqual(webex.main(["--text", "hello"]), 0)


class MissingSettingsTests(unittest.TestCase):
    @mock.patch.dict(os.environ, {}, clear=True)
    def test_missing_token(self):
        with self.assertRaises(WebexError) as ctx:
            webex.send_message("hi")
        self.assertIn("WEBEX_BOT_TOKEN", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

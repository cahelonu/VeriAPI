"""Tests for cli.py (commands and one-shot mode). The network is mocked."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rich.console import Console

from tests.helpers import fake_response
from veriapi.cli import VeriApiShell, build_request, run_once


def quiet_console():
    buffer = io.StringIO()
    return Console(file=buffer, width=120, color_system=None), buffer


class BuildRequestTests(unittest.TestCase):
    def test_get(self):
        req = build_request("get", "https://api.github.com/users/octocat", {})
        self.assertEqual((req.method, req.url, req.body), ("GET", "https://api.github.com/users/octocat", None))

    def test_post_body(self):
        req = build_request("POST", 'https://x.com {"name": "veritas", "n": 1}', {"A": "b"})
        self.assertEqual(req.body, {"name": "veritas", "n": 1})
        self.assertEqual(req.headers, {"A": "b"})

    def test_bad_body(self):
        with self.assertRaises(ValueError):
            build_request("POST", "https://x.com {nope}", {})

    def test_missing_url(self):
        with self.assertRaises(ValueError):
            build_request("GET", "   ", {})


@mock.patch("veriapi.rest_client.requests.request")
class ShellTests(unittest.TestCase):
    def setUp(self):
        self.console, self.output = quiet_console()
        self.folder = tempfile.TemporaryDirectory()
        self.shell = VeriApiShell(console=self.console, saved_file=Path(self.folder.name) / "saved.json")

    def tearDown(self):
        self.folder.cleanup()

    # Typing a request sends it and keeps it in the history
    def test_request_and_history(self, request):
        request.return_value = fake_response()
        self.shell.onecmd("GET https://api.github.com/users/octocat")
        self.shell.onecmd("get https://api.github.com/users/octocat")   # lower case works too
        self.assertEqual(len(self.shell.history), 2)
        self.assertIn("200 OK", self.output.getvalue())

    # expect runs a check on the last response
    def test_expect(self, request):
        request.return_value = fake_response()
        self.shell.onecmd("GET https://x.com")
        self.shell.onecmd('expect json.login == "octocat"')
        self.assertTrue(self.shell.last.checks[0].passed)
        self.assertIn("PASS", self.output.getvalue())

    def test_expect_before_request(self, request):
        self.shell.onecmd("expect status 200")
        self.assertIn("Send a request first", self.output.getvalue())

    # Headers set with the header command are sent with requests
    def test_header_command(self, request):
        request.return_value = fake_response()
        self.shell.onecmd("header Accept application/json")
        self.shell.onecmd("GET https://x.com")
        self.assertEqual(request.call_args.kwargs["headers"]["Accept"], "application/json")
        self.shell.onecmd("header clear")
        self.assertEqual(self.shell.headers, {})

    # save and run repeat a request
    def test_save_and_run(self, request):
        request.return_value = fake_response()
        self.shell.onecmd("GET https://x.com/saved")
        self.shell.onecmd("save mine")
        self.shell.onecmd("run mine")
        self.assertEqual(len(self.shell.history), 2)
        self.assertEqual(request.call_args.args[1], "https://x.com/saved")

    def test_export(self, request):
        request.return_value = fake_response()
        self.shell.onecmd("GET https://x.com")
        target = Path(self.folder.name) / "report.json"
        self.shell.onecmd(f"export {target}")
        self.assertEqual(json.loads(target.read_text())[0]["status_code"], 200)

    # A crash inside a module never closes the prompt
    def test_unexpected_error_is_caught(self, request):
        request.side_effect = RuntimeError("boom")
        self.shell.onecmd("GET https://x.com")
        self.assertIn("boom", self.shell.last.error)

    def test_unknown_command(self, request):
        self.shell.onecmd("dance")
        self.assertIn("Unknown command", self.output.getvalue())

    def test_exit_returns_true(self, request):
        self.assertTrue(self.shell.onecmd("exit"))


@mock.patch("veriapi.rest_client.requests.request")
class RunOnceTests(unittest.TestCase):
    # Exit code 0 when the request works and every check passes
    def test_success(self, request):
        request.return_value = fake_response()
        console, _ = quiet_console()
        code = run_once(["GET", "https://x.com", "--expect", "status 200"], console)
        self.assertEqual(code, 0)

    # Exit code 1 when a check fails
    def test_failed_check(self, request):
        request.return_value = fake_response()
        console, _ = quiet_console()
        self.assertEqual(run_once(["GET", "https://x.com", "--expect", "status 404"], console), 1)

    # Exit code 2 for bad input
    def test_bad_body(self, request):
        console, _ = quiet_console()
        self.assertEqual(run_once(["POST", "https://x.com", "--data", "{bad"], console), 2)
        request.assert_not_called()

    def test_headers_option(self, request):
        request.return_value = fake_response()
        console, _ = quiet_console()
        run_once(["GET", "https://x.com", "-H", "Accept: text/plain"], console)
        self.assertEqual(request.call_args.kwargs["headers"]["Accept"], "text/plain")


if __name__ == "__main__":
    unittest.main()

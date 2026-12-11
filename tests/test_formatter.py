"""Tests for formatter.py. Output goes to a string, without colours."""

import io
import unittest

from rich.console import Console

from tests.helpers import make_result
from veriapi import formatter
from veriapi.models import CheckOutcome
from veriapi.parser import parse_result


def capture(function, *args, **kwargs) -> str:
    """Run a render function and return what it printed."""
    buffer = io.StringIO()
    console = Console(file=buffer, width=100, color_system=None, force_terminal=False)
    function(*args, console, **kwargs)
    return buffer.getvalue()


class StatusStyleTests(unittest.TestCase):
    def test_colours_by_status_class(self):
        self.assertIn("green", formatter.status_style(200))
        self.assertIn("cyan", formatter.status_style(301))
        self.assertIn("yellow", formatter.status_style(404))
        self.assertIn("red", formatter.status_style(500))
        self.assertIn("red", formatter.status_style(None))

    def test_format_size(self):
        self.assertEqual(formatter.format_size(512), "512 B")
        self.assertEqual(formatter.format_size(2048), "2.0 KB")


class RenderResultTests(unittest.TestCase):
    # The status line, time and pretty JSON body are shown
    def test_json_result(self):
        result = parse_result(make_result(body='{"login": "octocat"}', size_bytes=20))
        result.elapsed_ms = 42
        text = capture(formatter.render_result, result)
        self.assertIn("200 OK", text)
        self.assertIn("42 ms", text)
        self.assertIn('"login": "octocat"', text)
        self.assertIn("JSON", text)

    # Warnings are shown with a "!" mark
    def test_warnings_shown(self):
        result = parse_result(make_result(body="x", content_type="text/plain"))
        result.warnings.append("URL is not HTTPS")
        self.assertIn("! URL is not HTTPS", capture(formatter.render_result, result))

    # Errors are shown instead of a status line
    def test_error_shown(self):
        result = make_result(status=None, error="could not connect")
        text = capture(formatter.render_result, result)
        self.assertIn("could not connect", text)
        self.assertIn("ERROR", text)

    # Headers only appear when asked for
    def test_headers_optional(self):
        result = parse_result(make_result(body="{}"))
        self.assertNotIn("Content-Type  ", capture(formatter.render_result, result))
        self.assertIn("Content-Type", capture(formatter.render_result, result, show_headers=True))

    # Long bodies are cut with a note
    def test_long_body_is_cut(self):
        body = "\n".join(f"line {n}" for n in range(100))
        result = parse_result(make_result(body=body, content_type="text/plain"))
        text = capture(formatter.render_result, result, max_lines=10)
        self.assertIn("90 more lines hidden", text)
        self.assertNotIn("line 50", text)


class OtherRenderTests(unittest.TestCase):
    def test_checks_summary(self):
        outcomes = [CheckOutcome("status 200", True, "ok"), CheckOutcome("time < 5", False, "slow")]
        text = capture(formatter.render_checks, outcomes)
        self.assertIn("PASS", text)
        self.assertIn("FAIL", text)
        self.assertIn("1/2 checks passed", text)

    def test_history_table(self):
        result = parse_result(make_result(body="{}"))
        text = capture(formatter.render_history, [result])
        self.assertIn("Request history", text)
        self.assertIn("https://api.example.com/test", text)

    def test_empty_history(self):
        self.assertIn("No requests yet", capture(formatter.render_history, []))

    def test_interfaces_table(self):
        interfaces = [{"name": "GigabitEthernet1", "enabled": True, "ipv4": "10.0.0.1 / 255.255.255.0",
                       "description": "uplink"}]
        text = capture(formatter.render_interfaces, "csr1kv", interfaces)
        self.assertIn("GigabitEthernet1", text)
        self.assertIn("csr1kv", text)
        self.assertIn("10.0.0.1", text)


if __name__ == "__main__":
    unittest.main()

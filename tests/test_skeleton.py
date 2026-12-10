"""Starter unit tests for the skeleton. No internet needed: requests is mocked.

Each owner adds their own test file (test_rest_client.py, test_parser.py,
test_formatter.py, test_cli.py, test_netconf_client.py, test_webex.py).
Run all tests with:  python -m unittest discover -v
"""

import unittest
from unittest import mock

from veriapi.cli import build_request
from veriapi.formatter import format_result
from veriapi.models import ApiRequest, ApiResult
from veriapi.parser import parse_result
from veriapi.rest_client import send_request


def fake_response(status=200, reason="OK", body='{"login": "octocat"}',
                  content_type="application/json"):
    """Build a stand-in for requests.Response."""
    response = mock.Mock()
    response.status_code = status
    response.reason = reason
    response.text = body
    response.headers = {"Content-Type": content_type}
    return response


# The CLI turns typed text into a request object
class BuildRequestTests(unittest.TestCase):
    def test_get_with_url(self):
        req = build_request("get", "https://api.github.com/users/octocat", {})
        self.assertEqual(req.method, "GET")
        self.assertEqual(req.url, "https://api.github.com/users/octocat")
        self.assertIsNone(req.body)

    def test_post_with_json_body(self):
        req = build_request("POST", 'https://httpbin.org/post {"name": "veritas"}', {})
        self.assertEqual(req.body, {"name": "veritas"})

    def test_invalid_json_body_is_rejected(self):
        with self.assertRaises(ValueError):
            build_request("POST", "https://httpbin.org/post {not json}", {})

    def test_missing_url_is_rejected(self):
        with self.assertRaises(ValueError):
            build_request("GET", "", {})


# The REST client sends the request and records the response
class SendRequestTests(unittest.TestCase):
    @mock.patch("veriapi.rest_client.requests.request")
    def test_successful_get(self, request):
        request.return_value = fake_response()
        result = send_request(ApiRequest("GET", "https://api.github.com/users/octocat"))
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.ok)
        self.assertEqual(result.content_type, "application/json")


# The parser decides the body format and decodes it
class ParserTests(unittest.TestCase):
    def test_json_body(self):
        result = ApiResult(ApiRequest("GET", "https://x"), status_code=200,
                           content_type="application/json", raw_body='{"a": 1}')
        parse_result(result)
        self.assertEqual(result.body_format, "json")
        self.assertEqual(result.parsed_body, {"a": 1})

    def test_text_body(self):
        result = ApiResult(ApiRequest("GET", "https://x"), status_code=200,
                           content_type="text/plain", raw_body="hello")
        parse_result(result)
        self.assertEqual(result.body_format, "text")


# The formatter shows the status and the body
class FormatterTests(unittest.TestCase):
    def test_shows_status_and_body(self):
        result = ApiResult(ApiRequest("GET", "https://x"), status_code=404,
                           reason="Not Found", content_type="text/plain",
                           raw_body="missing", body_format="text", parsed_body="missing")
        text = format_result(result)
        self.assertIn("404 Not Found", text)
        self.assertIn("missing", text)

    def test_shows_error(self):
        result = ApiResult(ApiRequest("GET", "https://x"), error="could not connect")
        self.assertIn("ERROR: could not connect", format_result(result))


if __name__ == "__main__":
    unittest.main()

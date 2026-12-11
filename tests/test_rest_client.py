import unittest
from unittest import mock

import requests

from tests.helpers import fake_response
from veriapi.models import ApiRequest
from veriapi.rest_client import check_url, send_request

class CheckUrlTests(unittest.TestCase):
    # HTTPS addresses produce no warning
    def test_https_is_fine(self):
        self.assertEqual(check_url("https://api.github.com"), [])

    # Plain HTTP works but is flagged as insecure
    def test_http_gives_warning(self):
        self.assertIn("not HTTPS", check_url("http://httpbin.org/get")[0])

    # Text that is not a web address is rejected
    def test_invalid_url_rejected(self):
        for bad in ("api.github.com", "ftp://x.com/file", "https://", "hello"):
            with self.subTest(url=bad):
                with self.assertRaises(ValueError):
                    check_url(bad)

@mock.patch("veriapi.rest_client.requests.request")
class SendRequestTests(unittest.TestCase):
    # A normal GET fills in status, headers, body and size
    def test_successful_get(self, request):
        request.return_value = fake_response()
        result = send_request(ApiRequest("GET", "https://api.github.com/users/octocat"))
        self.assertTrue(result.ok)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.content_type, "application/json")
        self.assertEqual(result.raw_body, '{"login": "octocat"}')
        self.assertEqual(result.size_bytes, len('{"login": "octocat"}'))
        self.assertIsNone(result.error)
        self.assertGreaterEqual(result.elapsed_ms, 0)

    # JSON body is sent for POST
    def test_post_sends_json_body(self, request):
        request.return_value = fake_response(201, "Created")
        send_request(ApiRequest("POST", "https://x.com/items", body={"name": "veritas"}))
        self.assertEqual(request.call_args.kwargs["json"], {"name": "veritas"})

    # body on GET is not sent, and the user is warned
    def test_get_body_not_sent(self, request):
        request.return_value = fake_response()
        result = send_request(ApiRequest("GET", "https://x.com", body={"a": 1}))
        self.assertIsNone(request.call_args.kwargs["json"])
        self.assertTrue(any("no body" in warning for warning in result.warnings))

    # Our User-Agent is sent, and user headers are added
    def test_headers_sent(self, request):
        request.return_value = fake_response()
        send_request(ApiRequest("GET", "https://x.com", headers={"Accept": "application/json"}))
        sent = request.call_args.kwargs["headers"]
        self.assertIn("VeriAPI", sent["User-Agent"])
        self.assertEqual(sent["Accept"], "application/json")

    # 404 is a response, not an error
    def test_404_is_not_an_error(self, request):
        request.return_value = fake_response(404, "Not Found", "missing", "text/plain")
        result = send_request(ApiRequest("GET", "https://x.com/nope"))
        self.assertIsNone(result.error)
        self.assertFalse(result.ok)
        self.assertEqual(result.status_code, 404)

    # Network problems become friendly errors instead of crashes
    def test_timeout(self, request):
        request.side_effect = requests.exceptions.Timeout()
        result = send_request(ApiRequest("GET", "https://x.com", timeout=3))
        self.assertIn("3 seconds", result.error)

    def test_connection_error(self, request):
        request.side_effect = requests.exceptions.ConnectionError()
        result = send_request(ApiRequest("GET", "https://x.com"))
        self.assertIn("could not connect", result.error)

    def test_ssl_error(self, request):
        request.side_effect = requests.exceptions.SSLError()
        result = send_request(ApiRequest("GET", "https://x.com"))
        self.assertIn("certificate", result.error)

    # Bad input is rejected before anything is sent
    def test_invalid_url_not_sent(self, request):
        result = send_request(ApiRequest("GET", "not-a-url"))
        self.assertIsNotNone(result.error)
        request.assert_not_called()

    def test_unsupported_method(self, request):
        result = send_request(ApiRequest("TRACE", "https://x.com"))
        self.assertIn("unsupported method", result.error)
        request.assert_not_called()

if __name__ == "__main__":
    unittest.main()

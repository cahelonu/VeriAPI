#tests for parser.py (JSON / XML / text detection)
import unittest

from tests.helpers import make_result
from veriapi.parser import parse_result, parse_xml

class ParserTests(unittest.TestCase):
    # JSON bodies are decoded into Python objects
    def test_json(self):
        result = parse_result(make_result(body='{"a": [1, 2]}'))
        self.assertEqual(result.body_format, "json")
        self.assertEqual(result.parsed_body, {"a": [1, 2]})

    # Content types like "application/vnd.github+json" count as JSON
    def test_vendor_json_type(self):
        result = parse_result(make_result(body="[]", content_type="application/vnd.github+json"))
        self.assertEqual(result.body_format, "json")

    # Invalid JSON falls back to text with a warning
    def test_invalid_json(self):
        result = parse_result(make_result(body="{oops"))
        self.assertEqual(result.body_format, "text")
        self.assertTrue(result.warnings)

    # XML bodies are validated and indented
    def test_xml(self):
        result = parse_result(make_result(body="<a><b>hi</b></a>", content_type="application/xml"))
        self.assertEqual(result.body_format, "xml")
        self.assertIn("  <b>hi</b>", result.parsed_body)

    # Invalid XML falls back to text with a warning
    def test_invalid_xml(self):
        result = parse_result(make_result(body="<a><b></a>", content_type="text/xml"))
        self.assertEqual(result.body_format, "text")
        self.assertTrue(result.warnings)

    def test_parse_xml_raises_for_bad_xml(self):
        with self.assertRaises(ValueError):
            parse_xml("<open>")

    # Plain text stays text
    def test_text(self):
        result = parse_result(make_result(body="hello", content_type="text/plain"))
        self.assertEqual(result.body_format, "text")
        self.assertEqual(result.parsed_body, "hello")

    # Without a Content-Type the body itself is inspected
    def test_detect_json_without_content_type(self):
        result = parse_result(make_result(body='{"x": 1}', content_type=""))
        self.assertEqual(result.body_format, "json")

    def test_html_is_not_treated_as_xml(self):
        result = parse_result(make_result(body="<!DOCTYPE html><p>", content_type=""))
        self.assertEqual(result.body_format, "text")

    # An empty body is fine
    def test_empty_body(self):
        result = parse_result(make_result(status=204, body=""))
        self.assertEqual(result.body_format, "text")
        self.assertEqual(result.parsed_body, "")

if __name__ == "__main__":
    unittest.main()

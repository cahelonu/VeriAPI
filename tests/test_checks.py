"""Tests for checks.py (the `expect` command)."""

import unittest

from tests.helpers import make_result
from veriapi.checks import _MISSING, get_json_path, run_check, run_checks, split_expression
from veriapi.parser import parse_result

BODY = '{"login": "octocat", "id": 583231, "tags": ["a", "b"], "items": [{"id": 7}]}'


def sample():
    result = parse_result(make_result(body=BODY))
    result.elapsed_ms = 120.0
    return result


class SplitExpressionTests(unittest.TestCase):
    # "expect status 200" is short for "status == 200"
    def test_default_operator(self):
        self.assertEqual(split_expression("status 200"), ("status", "==", 200))

    def test_quoted_string_value(self):
        self.assertEqual(split_expression('json.login == "octocat"'), ("json.login", "==", "octocat"))

    def test_header_subject(self):
        self.assertEqual(split_expression("header Content-Type contains json"),
                         ("header:Content-Type", "contains", "json"))

    def test_invalid_expressions(self):
        for bad in ("", "status", "status ==", "header X"):
            with self.subTest(expression=bad):
                with self.assertRaises(ValueError):
                    split_expression(bad)


class JsonPathTests(unittest.TestCase):
    def test_nested_and_list_index(self):
        data = {"items": [{"id": 7}]}
        self.assertEqual(get_json_path(data, "items.0.id"), 7)

    def test_missing_path(self):
        self.assertIs(get_json_path({"a": 1}, "b"), _MISSING)
        self.assertIs(get_json_path({"items": []}, "items.0"), _MISSING)


class RunCheckTests(unittest.TestCase):
    def assertCheck(self, expression, expected):
        outcome = run_check(sample(), expression)
        self.assertEqual(outcome.passed, expected, f"{expression}: {outcome.detail}")

    # Checks that should pass
    def test_passing_checks(self):
        for expression in ("status 200", "status < 300", "time < 500", 'json.login == "octocat"',
                           "json.id == 583231", "json.items.0.id exists", "json.tags contains a",
                           "header Content-Type contains json", "body contains octo",
                           "json.login != bob"):
            with self.subTest(expression=expression):
                self.assertCheck(expression, True)

    # Checks that should fail, with a helpful detail
    def test_failing_checks(self):
        for expression in ("status 404", "time < 50", 'json.login == "bob"', "json.missing exists",
                           "header X-Nope contains a"):
            with self.subTest(expression=expression):
                self.assertCheck(expression, False)

    def test_failure_detail_shows_actual_value(self):
        outcome = run_check(sample(), "status 404")
        self.assertIn("got 200", outcome.detail)

    # A request that never got an answer fails every check
    def test_no_response(self):
        result = make_result(status=None, error="could not connect")
        self.assertFalse(run_check(result, "status 200").passed)

    def test_unknown_subject(self):
        with self.assertRaises(ValueError):
            run_check(sample(), "colour == red")

    # run_checks stores the outcomes on the result
    def test_run_checks_stores_outcomes(self):
        result = sample()
        run_checks(result, ["status 200", "status 500"])
        self.assertEqual(len(result.checks), 2)
        self.assertFalse(result.checks_passed)


if __name__ == "__main__":
    unittest.main()

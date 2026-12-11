"""Response checks (`expect ...`).  OWNER: Emcel

Lets the user test an API response, like a mini unit test, from the prompt:

    expect status 200                 status code equals 200
    expect status < 400               status code is below 400
    expect time < 500                 response time below 500 ms
    expect json.login == "octocat"    a JSON field has this value
    expect json.items.0.id exists     a JSON field exists (lists use numbers)
    expect json.name contains Cat     text inside a JSON field
    expect header Content-Type contains json
    expect body contains hello        text anywhere in the body

Operators: ==  !=  <  <=  >  >=  contains  exists
"""

from __future__ import annotations

import json
import shlex
from typing import Any, List, Tuple

from .models import ApiResult, CheckOutcome

OPERATORS = ("==", "!=", "<=", ">=", "<", ">", "contains", "exists")
_MISSING = object()


def get_json_path(data: Any, path: str) -> Any:
    """Follow a dotted path like 'items.0.name' into parsed JSON.

    Returns _MISSING when any part of the path does not exist.
    """
    current = data
    for part in path.split("."):
        if part == "":
            continue
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.lstrip("-").isdigit() and -len(current) <= int(part) < len(current):
            current = current[int(part)]
        else:
            return _MISSING
    return current


def _parse_value(text: str) -> Any:
    """Turn the expected value text into a Python value (200 -> int, "a" -> str)."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def split_expression(expression: str) -> Tuple[str, str, Any]:
    """Split 'json.name == "x"' into (subject, operator, expected value).

    Raises ValueError for anything that is not a valid check.
    """
    try:
        words = shlex.split(expression)
    except ValueError as exc:
        raise ValueError(f"could not read the check: {exc}") from None
    if not words:
        raise ValueError("empty check, e.g. 'expect status 200'")

    if words[0].lower() == "header":
        if len(words) < 3:
            raise ValueError("usage: expect header <Name> contains <text>")
        subject, rest = f"header:{words[1]}", words[2:]
    else:
        subject, rest = words[0], words[1:]

    if not rest:
        raise ValueError(f"missing operator after '{subject}' (use {' '.join(OPERATORS)})")
    if rest[0] not in OPERATORS:
        rest = ["==", *rest]          # "expect status 200" means "status == 200"
    operator, value_words = rest[0], rest[1:]

    if operator == "exists":
        return subject, operator, None
    if not value_words:
        raise ValueError(f"missing value after '{operator}'")
    return subject, operator, _parse_value(" ".join(value_words))


def _actual_value(result: ApiResult, subject: str) -> Any:
    """Read the value the check is about from the result."""
    name = subject.lower()
    if name == "status":
        return result.status_code
    if name == "time":
        return round(result.elapsed_ms, 1)
    if name == "body":
        return result.raw_body
    if name.startswith("header:"):
        wanted = subject.split(":", 1)[1].lower()
        for key, value in result.headers.items():
            if key.lower() == wanted:
                return value
        return _MISSING
    if name == "json" or name.startswith("json."):
        if result.body_format != "json":
            return _MISSING
        return get_json_path(result.parsed_body, subject[5:] if name.startswith("json.") else "")
    raise ValueError(f"unknown subject '{subject}' (use status, time, body, header or json.<path>)")


def _compare(actual: Any, operator: str, expected: Any) -> bool:
    if operator == "exists":
        return actual is not _MISSING
    if actual is _MISSING:
        return False
    if operator == "==":
        return actual == expected
    if operator == "!=":
        return actual != expected
    if operator == "contains":
        if isinstance(actual, (list, dict)):
            return expected in actual
        return str(expected).lower() in str(actual).lower()
    try:
        if operator == "<":
            return actual < expected
        if operator == "<=":
            return actual <= expected
        if operator == ">":
            return actual > expected
        if operator == ">=":
            return actual >= expected
    except TypeError:
        return False
    return False


def run_check(result: ApiResult, expression: str) -> CheckOutcome:
    """Run one check against a result and return its outcome.

    Raises ValueError when the expression itself is invalid.
    """
    subject, operator, expected = split_expression(expression)
    if result.error is not None:
        return CheckOutcome(expression, False, f"no response: {result.error}")
    actual = _actual_value(result, subject)
    passed = _compare(actual, operator, expected)
    shown = "missing" if actual is _MISSING else json.dumps(actual, ensure_ascii=False)
    if isinstance(shown, str) and len(shown) > 60:
        shown = shown[:57] + "..."
    if passed:
        detail = f"{subject} = {shown}" if operator != "exists" else f"{subject} exists"
    elif operator == "exists":
        detail = f"{subject} is missing"
    else:
        detail = f"expected {subject} {operator} {json.dumps(expected, ensure_ascii=False)}, got {shown}"
    return CheckOutcome(expression, passed, detail)


def run_checks(result: ApiResult, expressions: List[str]) -> List[CheckOutcome]:
    """Run several checks, store them on the result and return them."""
    outcomes = [run_check(result, expression) for expression in expressions]
    result.checks.extend(outcomes)
    return outcomes

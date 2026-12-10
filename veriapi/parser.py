"""Response parser.  OWNER: Micah

Looks at an ApiResult's content type and body, and fills in
result.body_format ("json", "xml" or "text") and result.parsed_body.

STARTER VERSION - handles JSON and plain text only.

TODO (owner):
  [ ] XML bodies -> parse with xml.etree.ElementTree (or xmltodict)
  [ ] If the content type says JSON but the body is invalid, add a warning
      and fall back to "text" instead of crashing
  [ ] Unit tests in tests/test_parser.py
"""

from __future__ import annotations

import json

from .models import ApiResult


def parse_result(result: ApiResult) -> ApiResult:
    """Fill in body_format and parsed_body, then return the same result."""
    content_type = result.content_type.lower()
    if "json" in content_type:
        result.body_format = "json"
        result.parsed_body = json.loads(result.raw_body) if result.raw_body else None
    else:
        result.body_format = "text"
        result.parsed_body = result.raw_body
    return result

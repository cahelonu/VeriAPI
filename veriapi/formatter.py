"""Output formatter.  OWNER: Emcel

Turns an ApiResult into text for the terminal.

STARTER VERSION - plain text, no colours.

TODO (owner):
  [ ] Use the `rich` library: coloured status line (2xx green, 4xx yellow,
      5xx red), a headers table, and syntax-highlighted JSON / XML bodies
  [ ] Show result.warnings and result.error clearly
  [ ] Shorten very long bodies with a "--- N more lines ---" note
  [ ] Unit tests in tests/test_formatter.py
"""

from __future__ import annotations

import json

from .models import ApiResult


def format_result(result: ApiResult) -> str:
    """Return a plain-text summary of one result."""
    req = result.request
    lines = [f"{req.method} {req.url}"]
    if result.error:
        lines.append(f"ERROR: {result.error}")
        return "\n".join(lines)

    lines.append(f"Status : {result.status_code} {result.reason}")
    lines.append(f"Time   : {result.elapsed_ms:.0f} ms")
    lines.append(f"Type   : {result.content_type or 'unknown'}")
    for warning in result.warnings:
        lines.append(f"Warning: {warning}")

    if result.body_format == "json":
        body = json.dumps(result.parsed_body, indent=2, ensure_ascii=False)
    else:
        body = str(result.parsed_body if result.parsed_body is not None else result.raw_body)
    lines.append("")
    lines.append(body)
    return "\n".join(lines)

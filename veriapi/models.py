"""Shared data model: the "contract" between every module.

Every part of VeriAPI passes these objects around:

* ApiRequest   : what the user asked for (built by cli.py)
* ApiResult    : what came back (built by rest_client.py, completed by
                 parser.py and checks.py, displayed by formatter.py and
                 summarised by webex.py)
* CheckOutcome : the result of one `expect ...` check (checks.py)

If you need a new field, add it here in a pull request so everyone sees it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

SUPPORTED_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")


@dataclass
class ApiRequest:
    """One REST request typed by the user."""

    method: str                                   # e.g. "GET"
    url: str                                      # e.g. "https://api.github.com/users/octocat"
    headers: Dict[str, str] = field(default_factory=dict)
    params: Dict[str, str] = field(default_factory=dict)
    body: Optional[Any] = None                    # JSON body for POST/PUT/PATCH
    timeout: float = 10.0                         # seconds

    def to_dict(self) -> Dict[str, Any]:
        """Plain dictionary, used when saving requests to a file."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ApiRequest":
        """Rebuild a request that was saved with to_dict()."""
        return cls(**data)


@dataclass
class CheckOutcome:
    """The result of one `expect ...` check against a response."""

    expression: str                               # what the user typed, e.g. "status == 200"
    passed: bool
    detail: str = ""                              # e.g. "expected 200, got 404"


@dataclass
class ApiResult:
    """The outcome of one request, successful or not."""

    request: ApiRequest
    status_code: Optional[int] = None             # None when no response arrived
    reason: str = ""                              # e.g. "OK", "Not Found"
    headers: Dict[str, str] = field(default_factory=dict)
    content_type: str = ""                        # e.g. "application/json"
    raw_body: str = ""                            # body exactly as received
    parsed_body: Any = None                       # filled in by parser.py
    body_format: str = ""                         # "json", "xml" or "text" (parser.py)
    elapsed_ms: float = 0.0                       # response time in milliseconds
    size_bytes: int = 0                           # length of the body in bytes
    error: Optional[str] = None                   # human-readable error, if any
    warnings: List[str] = field(default_factory=list)          # e.g. "URL is not HTTPS"
    checks: List[CheckOutcome] = field(default_factory=list)   # filled in by checks.py

    @property
    def ok(self) -> bool:
        """True when a response arrived with a 2xx status code."""
        return self.error is None and self.status_code is not None and 200 <= self.status_code < 300

    @property
    def checks_passed(self) -> bool:
        """True when every check on this result passed (or there were none)."""
        return all(check.passed for check in self.checks)

    def to_dict(self) -> Dict[str, Any]:
        """Summary used for JSON export (the full body is left out)."""
        return {
            "method": self.request.method,
            "url": self.request.url,
            "status_code": self.status_code,
            "reason": self.reason,
            "elapsed_ms": round(self.elapsed_ms, 1),
            "size_bytes": self.size_bytes,
            "body_format": self.body_format,
            "error": self.error,
            "warnings": list(self.warnings),
            "checks": [asdict(check) for check in self.checks],
        }

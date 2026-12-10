"""Shared data model: the "contract" between every module.

Every part of VeriAPI passes these two objects around:

* ApiRequest : what the user asked for (built by cli.py)
* ApiResult  : what came back (built by rest_client.py, read by
               parser.py, formatter.py and webex.py)

Agree on these fields as a team BEFORE writing your module. If you need a
new field, add it here in a pull request so everyone sees the change.
"""

from __future__ import annotations

from dataclasses import dataclass, field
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
    error: Optional[str] = None                   # human-readable error, if any
    warnings: List[str] = field(default_factory=list)  # e.g. "URL is not HTTPS"

    @property
    def ok(self) -> bool:
        """True when a response arrived with a 2xx status code."""
        return self.error is None and self.status_code is not None and 200 <= self.status_code < 300

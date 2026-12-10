"""REST request engine.  OWNER: Micah

Sends an ApiRequest over HTTP(S) and returns an ApiResult.
This is the ONLY module that talks to the network for REST calls.

STARTER VERSION - it already works for a basic GET so the rest of the team
can test their modules. The owner should finish the TODOs below.

TODO (owner):
  [ ] Catch timeouts, connection errors and invalid URLs and put a friendly
      message in result.error instead of crashing
  [ ] Add a warning to result.warnings when the URL is not HTTPS
  [ ] Send the JSON body for POST / PUT / PATCH
  [ ] Measure the response time into result.elapsed_ms
  [ ] Unit tests in tests/test_rest_client.py (mock requests, no internet)
"""

from __future__ import annotations

import requests

from .models import ApiRequest, ApiResult

USER_AGENT = "VeriAPI/0.1 (IT26210 student project)"


def send_request(req: ApiRequest) -> ApiResult:
    """Send one request and describe the outcome as an ApiResult."""
    headers = {"User-Agent": USER_AGENT, **req.headers}
    response = requests.request(
        req.method, req.url, headers=headers, params=req.params, timeout=req.timeout
    )
    return ApiResult(
        request=req,
        status_code=response.status_code,
        reason=response.reason,
        headers=dict(response.headers),
        content_type=response.headers.get("Content-Type", ""),
        raw_body=response.text,
    )

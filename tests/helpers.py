"""Shared helpers for the unit tests. No test here touches the internet."""

from unittest import mock

from veriapi.models import ApiRequest, ApiResult


def fake_response(status=200, reason="OK", body='{"login": "octocat"}',
                  content_type="application/json"):
    """A stand-in for requests.Response."""
    response = mock.Mock()
    response.status_code = status
    response.reason = reason
    response.text = body
    response.content = body.encode()
    response.headers = {"Content-Type": content_type} if content_type else {}
    response.ok = 200 <= status < 400
    return response


def make_result(status=200, body="", content_type="application/json", **extra):
    """An ApiResult as rest_client.py would return it."""
    return ApiResult(
        request=ApiRequest("GET", "https://api.example.com/test"),
        status_code=status,
        reason=extra.pop("reason", "OK"),
        content_type=content_type,
        raw_body=body,
        headers={"Content-Type": content_type} if content_type else {},
        **extra,
    )

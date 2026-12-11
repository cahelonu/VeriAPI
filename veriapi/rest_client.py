#Rest client for sending HTTP requests and receiving responses.

from __future__ import annotations

import time
from urllib.parse import urlparse

import requests

from .models import SUPPORTED_METHODS, ApiRequest, ApiResult

USER_AGENT = "VeriAPI/1.0 (IT26210 student project)"

# Methods that are allowed to carry a JSON body.
METHODS_WITH_BODY = ("POST", "PUT", "PATCH")

def check_url(url: str) -> list:
    #return a list of warnings about the URL, or raise ValueError if the URL is invalid
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"'{url}' is not a valid web address (it must start with https://)")
    warnings = []
    if parsed.scheme == "http":
        warnings.append("URL is not HTTPS: data is sent unencrypted")
    return warnings

def send_request(req: ApiRequest) -> ApiResult:
    #send one request and describe the outcome as an ApiResult
    #result.error is set for network problems, so the interactive prompt keeps running
    result = ApiResult(request=req)

    method = req.method.upper()
    if method not in SUPPORTED_METHODS:
        result.error = f"unsupported method '{req.method}' (use {', '.join(SUPPORTED_METHODS)})"
        return result

    try:
        result.warnings.extend(check_url(req.url))
    except ValueError as exc:
        result.error = str(exc)
        return result

    if req.body is not None and method not in METHODS_WITH_BODY:
        result.warnings.append(f"{method} requests usually have no body; the body was not sent")

    headers = {"User-Agent": USER_AGENT, **req.headers}
    body = req.body if method in METHODS_WITH_BODY else None

    start = time.perf_counter()
    try:
        response = requests.request(
            method,
            req.url,
            headers=headers,
            params=req.params or None,
            json=body,
            timeout=req.timeout,
        )
    except requests.exceptions.Timeout:
        result.error = f"no answer within {req.timeout:g} seconds (timeout)"
    except requests.exceptions.SSLError:
        result.error = "the HTTPS certificate could not be verified"
    except requests.exceptions.ConnectionError:
        result.error = "could not connect (check the address and your internet connection)"
    except requests.exceptions.RequestException as exc:
        result.error = f"the request failed: {exc}"
    else:
        result.status_code = response.status_code
        result.reason = response.reason or ""
        result.headers = dict(response.headers)
        result.content_type = response.headers.get("Content-Type", "")
        result.raw_body = response.text
        result.size_bytes = len(response.content or b"")
    finally:
        result.elapsed_ms = (time.perf_counter() - start) * 1000

    return result

"""Webex Teams integration.  OWNER: Emcel

Posts messages to the team's Webex space through the Webex REST API
(POST https://webexapis.com/v1/messages) over HTTPS, authenticated with a
bot token.

Used in two places:
* the `send-report` command in the CLI (summary of this session's tests)
* the Jenkins pipeline, which runs
      python -m veriapi.webex --build-status SUCCESS
  after every build (the message includes build number, commit and author)

Settings come from environment variables (never commit the token):
    WEBEX_BOT_TOKEN, WEBEX_ROOM_ID
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from typing import List, Optional

import requests

from .models import ApiResult

WEBEX_MESSAGES_URL = "https://webexapis.com/v1/messages"
TIMEOUT = 10


class WebexError(Exception):
    """Raised when a message cannot be sent to Webex."""


def settings() -> dict:
    """Read the bot token and room ID from the environment."""
    token = os.environ.get("WEBEX_BOT_TOKEN", "").strip()
    room_id = os.environ.get("WEBEX_ROOM_ID", "").strip()
    missing = [name for name, value in (("WEBEX_BOT_TOKEN", token), ("WEBEX_ROOM_ID", room_id)) if not value]
    if missing:
        raise WebexError(f"missing settings: {', '.join(missing)} (put them in your .env file)")
    return {"token": token, "room_id": room_id}


def build_summary(results: List[ApiResult], title: str = "VeriAPI test report") -> str:
    """Turn this session's results into a short Markdown message."""
    if not results:
        return f"**{title}**\n\nNo requests were sent."
    succeeded = sum(result.ok for result in results)
    checks = [check for result in results for check in result.checks]
    checks_passed = sum(check.passed for check in checks)
    timed = [result for result in results if result.error is None]

    lines = [f"**{title}**", ""]
    lines.append(f"- Requests: **{len(results)}** ({succeeded} successful, {len(results) - succeeded} failed or non-2xx)")
    if checks:
        mark = "✅" if checks_passed == len(checks) else "❌"
        lines.append(f"- Checks: {mark} **{checks_passed}/{len(checks)}** passed")
    if timed:
        slowest = max(timed, key=lambda result: result.elapsed_ms)
        average = sum(result.elapsed_ms for result in timed) / len(timed)
        lines.append(f"- Average time: {average:.0f} ms, slowest: {slowest.elapsed_ms:.0f} ms ({slowest.request.method} {slowest.request.url})")
    lines.append("")
    for result in results[-10:]:
        status = "ERROR" if result.error else str(result.status_code)
        icon = "✅" if result.ok and result.checks_passed else "❌"
        lines.append(f"{icon} `{result.request.method} {result.request.url}` → {status}")
    if len(results) > 10:
        lines.append(f"_(showing the last 10 of {len(results)} requests)_")
    return "\n".join(lines)


def send_message(markdown: str, token: Optional[str] = None, room_id: Optional[str] = None) -> str:
    """Post a Markdown message to the Webex space and return its message ID."""
    if token is None or room_id is None:
        config = settings()
        token = token or config["token"]
        room_id = room_id or config["room_id"]
    try:
        response = requests.post(
            WEBEX_MESSAGES_URL,
            headers={"Authorization": f"Bearer {token}"},
            json={"roomId": room_id, "markdown": markdown},
            timeout=TIMEOUT,
        )
    except requests.exceptions.RequestException as exc:
        raise WebexError(f"could not reach Webex: {exc}") from None

    if response.status_code == 401:
        raise WebexError("Webex rejected the bot token (401): check WEBEX_BOT_TOKEN")
    if response.status_code == 404:
        raise WebexError("Webex could not find the space (404): check WEBEX_ROOM_ID and that the bot is in it")
    if not response.ok:
        raise WebexError(f"Webex answered HTTP {response.status_code}: {response.text[:200]}")
    return response.json().get("id", "")


def _git(*args: str) -> str:
    """Run a git command and return its output ('' when git is unavailable)."""
    try:
        return subprocess.run(["git", *args], capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def build_jenkins_message(status: str, env: Optional[dict] = None,
                          commit_message: str = "", author: str = "") -> str:
    """Markdown message about a Jenkins build, from Jenkins' environment variables."""
    env = env if env is not None else dict(os.environ)
    status = status.upper()
    icon = {"SUCCESS": "✅", "FAILURE": "❌", "UNSTABLE": "⚠️"}.get(status, "ℹ️")
    word = {"SUCCESS": "passed", "FAILURE": "FAILED", "UNSTABLE": "is unstable"}.get(status, status.lower())
    number = env.get("BUILD_NUMBER", "?")
    commit = env.get("GIT_COMMIT", "")[:7]
    lines = [f"{icon} **VeriAPI build #{number} {word}**"]
    if commit or commit_message:
        lines.append(f"- Commit: `{commit}` {commit_message}".rstrip())
    if author:
        lines.append(f"- Author: {author}")
    if env.get("BUILD_URL"):
        lines.append(f"- Details: {env['BUILD_URL']}")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    """Command-line entry used by Jenkins.

    python -m veriapi.webex --text "any message"
    python -m veriapi.webex --build-status SUCCESS     (message built from Jenkins variables)
    """
    parser = argparse.ArgumentParser(description="Send a message to the team's Webex space.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="Markdown text to send")
    group.add_argument("--build-status", help="Jenkins build result: SUCCESS, FAILURE or UNSTABLE")
    args = parser.parse_args(argv)
    if args.build_status:
        text = build_jenkins_message(args.build_status,
                                     commit_message=_git("log", "-1", "--pretty=%s"),
                                     author=_git("log", "-1", "--pretty=%an"))
    else:
        text = args.text
    try:
        send_message(text)
    except WebexError as exc:
        print(f"Webex notification failed: {exc}", file=sys.stderr)
        return 1
    print("Webex notification sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

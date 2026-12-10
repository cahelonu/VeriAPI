"""Webex Teams integration.  OWNER: Emcel

Posts a short test summary to the team's Webex room through the Webex REST
API (https://webexapis.com/v1/messages) over HTTPS.

Settings come from environment variables (never commit the token):
  WEBEX_BOT_TOKEN, WEBEX_ROOM_ID

TODO (owner):
  [ ] build_summary(results): turn a list of ApiResult into a short
      Markdown message (how many passed / failed, slowest request)
  [ ] send_message(markdown): POST it to /v1/messages with the bot token;
      raise WebexError with a friendly message on 401 / 404 / no internet
  [ ] Unit tests in tests/test_webex.py (mock requests.post)
"""

from __future__ import annotations

import os

WEBEX_MESSAGES_URL = "https://webexapis.com/v1/messages"


class WebexError(Exception):
    """Raised when a message cannot be sent to Webex."""


def settings() -> dict:
    """Read the bot token and room ID from the environment."""
    return {
        "token": os.environ.get("WEBEX_BOT_TOKEN", ""),
        "room_id": os.environ.get("WEBEX_ROOM_ID", ""),
    }


def send_message(markdown: str) -> None:
    """Post a message to the Webex room. Not implemented yet."""
    raise WebexError("Webex support is not implemented yet")

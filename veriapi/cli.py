"""Interactive command line.  OWNER: Emcel

Reads what the user types, builds an ApiRequest, and connects the other
modules:  cli -> rest_client -> parser -> formatter  (-> webex / netconf).

Uses Python's built-in `cmd` module: every method called do_<name> becomes a
command the user can type. `help <name>` prints that method's docstring.

STARTER VERSION - working prompt with GET/POST/PUT/PATCH/DELETE, headers,
history and exit.

TODO (owner):
  [ ] `expect status 200` / `expect json.<key> == <value>` checks with pass/fail
  [ ] `netconf interfaces` once netconf_client.py is ready
  [ ] `send-report` once webex.py is ready
  [ ] `save <name>` / `run <name>` for saved requests
  [ ] Unit tests in tests/test_cli.py
"""

from __future__ import annotations

import cmd
import json
import shlex
from typing import Dict, List, Optional

from .formatter import format_result
from .models import SUPPORTED_METHODS, ApiRequest, ApiResult
from .parser import parse_result
from .rest_client import send_request

BANNER = """VeriAPI - Interactive REST API tester (Team Veritas)
Type a request like:  GET https://api.github.com/users/octocat
Type 'help' for all commands, 'exit' to quit."""


def build_request(method: str, arg_line: str, headers: Dict[str, str]) -> ApiRequest:
    """Turn 'URL [JSON body]' into an ApiRequest.

    Raises ValueError with a friendly message for bad input.
    """
    parts = shlex.split(arg_line, posix=False)
    if not parts:
        raise ValueError(f"usage: {method} <url> [json-body]")
    url = parts[0]
    body: Optional[object] = None
    if len(parts) > 1:
        body_text = arg_line[arg_line.index(url) + len(url):].strip()
        try:
            body = json.loads(body_text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"the request body is not valid JSON ({exc.msg})") from None
    return ApiRequest(method=method.upper(), url=url, headers=dict(headers), body=body)


class VeriApiShell(cmd.Cmd):
    """The interactive prompt."""

    intro = BANNER
    prompt = "veriapi> "

    def __init__(self) -> None:
        super().__init__()
        self.headers: Dict[str, str] = {}      # sent with every request
        self.history: List[ApiResult] = []     # every result this session

    # --- requests ---------------------------------------------------------
    def _run(self, method: str, arg: str) -> None:
        try:
            req = build_request(method, arg, self.headers)
        except ValueError as exc:
            print(f"Error: {exc}")
            return
        try:
            result = parse_result(send_request(req))
        except Exception as exc:  # safety net: one bad request must not close the prompt
            result = ApiResult(request=req, error=f"{type(exc).__name__}: {exc}")
        self.history.append(result)
        print(format_result(result))

    def do_GET(self, arg: str) -> None:
        """GET <url>  - fetch a resource."""
        self._run("GET", arg)

    def do_POST(self, arg: str) -> None:
        """POST <url> <json-body>  - create a resource."""
        self._run("POST", arg)

    def do_PUT(self, arg: str) -> None:
        """PUT <url> <json-body>  - replace a resource."""
        self._run("PUT", arg)

    def do_PATCH(self, arg: str) -> None:
        """PATCH <url> <json-body>  - update part of a resource."""
        self._run("PATCH", arg)

    def do_DELETE(self, arg: str) -> None:
        """DELETE <url>  - delete a resource."""
        self._run("DELETE", arg)

    # --- headers & history ------------------------------------------------
    def do_header(self, arg: str) -> None:
        """header <Name> <value>  - send this header with every request.
header clear              - remove all headers."""
        parts = arg.split(maxsplit=1)
        if parts == ["clear"]:
            self.headers.clear()
            print("All headers removed.")
        elif len(parts) == 2:
            self.headers[parts[0]] = parts[1]
            print(f"Header set: {parts[0]}: {parts[1]}")
        else:
            print(f"Current headers: {self.headers or 'none'}")

    def do_history(self, arg: str) -> None:
        """history  - list the requests sent in this session."""
        if not self.history:
            print("No requests yet.")
        for number, result in enumerate(self.history, start=1):
            status = result.status_code if result.error is None else "ERROR"
            print(f"{number:>3}. {result.request.method:<6} {status}  {result.request.url}")

    # --- leaving ----------------------------------------------------------
    def do_exit(self, arg: str) -> bool:
        """exit  - quit VeriAPI."""
        print("Bye!")
        return True

    do_quit = do_exit
    do_EOF = do_exit

    def emptyline(self) -> None:
        """Do nothing when the user presses Enter on an empty line."""

    def default(self, line: str) -> None:
        """Accept lower-case methods too, e.g. 'get https://...'."""
        method, _, rest = line.partition(" ")
        if method.upper() in SUPPORTED_METHODS:
            self._run(method.upper(), rest)
        else:
            print(f"Unknown command: {method}. Type 'help' to see all commands.")


def main() -> int:
    """Start the interactive prompt."""
    VeriApiShell().cmdloop()
    return 0

"""Interactive command line.  OWNER: Emcel

Connects all the other modules:

    what the user types -> build_request() -> rest_client.send_request()
        -> parser.parse_result() -> checks.run_checks() -> formatter

Two ways to use it:

1. Interactive prompt (python main.py). Built on Python's `cmd` module:
   every method called do_<name> becomes a command, and `help <name>`
   prints that method's docstring.
2. One-shot mode for scripts and Jenkins, e.g.
       python main.py GET https://api.github.com/users/octocat --expect "status 200"
   Exit code 0 = success and all checks passed, 1 = failed, 2 = bad input.
"""

from __future__ import annotations

import argparse
import cmd
import json
import os
import shlex
from pathlib import Path
from typing import Dict, List, Optional

from rich.console import Console

from . import __version__, formatter
from .checks import run_check, run_checks
from .models import SUPPORTED_METHODS, ApiRequest, ApiResult
from . import netconf_client
from .parser import parse_result
from .rest_client import send_request
from .webex import WebexError, build_summary, send_message

SAVED_FILE = Path("saved_requests.json")   # git-ignored, per user

BANNER = f"""[bold cyan]VeriAPI {__version__}[/bold cyan] - interactive REST API tester ([bold]Team Veritas[/bold])
Try:  [green]GET https://api.github.com/users/octocat[/green]   then   [green]expect status 200[/green]
Type [bold]help[/bold] for all commands, [bold]exit[/bold] to quit."""


def build_request(method: str, arg_line: str, headers: Dict[str, str],
                  timeout: float = 10.0) -> ApiRequest:
    """Turn 'URL [JSON body]' into an ApiRequest.

    Raises ValueError with a friendly message for bad input.
    """
    arg_line = arg_line.strip()
    if not arg_line:
        raise ValueError(f"usage: {method.upper()} <url> [json-body]")
    url, _, body_text = arg_line.partition(" ")
    body: Optional[object] = None
    if body_text.strip():
        try:
            body = json.loads(body_text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"the request body is not valid JSON ({exc.msg}). "
                             'Example: POST https://httpbin.org/post {"name": "veritas"}') from None
    return ApiRequest(method=method.upper(), url=url, headers=dict(headers), body=body, timeout=timeout)


def execute(req: ApiRequest) -> ApiResult:
    """Send a request and parse the answer. Never raises."""
    try:
        return parse_result(send_request(req))
    except Exception as exc:  # safety net: one bad request must not close the prompt
        return ApiResult(request=req, error=f"unexpected problem: {type(exc).__name__}: {exc}")


def load_saved(path: Path = SAVED_FILE) -> Dict[str, dict]:
    """Read saved requests from disk (empty when the file does not exist)."""
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class VeriApiShell(cmd.Cmd):
    """The interactive prompt."""

    prompt = "veriapi> "

    def __init__(self, console: Optional[Console] = None, saved_file: Path = SAVED_FILE) -> None:
        super().__init__()
        self.console = console or Console()
        self.saved_file = saved_file
        self.headers: Dict[str, str] = {}      # sent with every request
        self.timeout = 10.0                    # seconds
        self.show_headers = False
        self.history: List[ApiResult] = []     # every result this session

    # --- helpers ----------------------------------------------------------
    def say(self, message: str, kind: str = "info") -> None:
        formatter.render_message(self.console, message, kind)

    def preloop(self) -> None:
        self.console.print(BANNER)

    @property
    def last(self) -> Optional[ApiResult]:
        return self.history[-1] if self.history else None

    def _run(self, method: str, arg: str) -> None:
        try:
            req = build_request(method, arg, self.headers, self.timeout)
        except ValueError as exc:
            self.say(f"Error: {exc}", "error")
            return
        self._send(req)

    def _send(self, req: ApiRequest) -> ApiResult:
        with self.console.status(f"Sending {req.method} {req.url} ..."):
            result = execute(req)
        self.history.append(result)
        formatter.render_result(result, self.console, show_headers=self.show_headers)
        return result

    # --- requests ---------------------------------------------------------
    def do_GET(self, arg: str) -> None:
        """GET <url>  - fetch a resource.  Example: GET https://api.github.com/users/octocat"""
        self._run("GET", arg)

    def do_POST(self, arg: str) -> None:
        """POST <url> <json-body>  - create a resource.
Example: POST https://jsonplaceholder.typicode.com/posts {"title": "hi", "userId": 1}"""
        self._run("POST", arg)

    def do_PUT(self, arg: str) -> None:
        """PUT <url> <json-body>  - replace a resource."""
        self._run("PUT", arg)

    def do_PATCH(self, arg: str) -> None:
        """PATCH <url> <json-body>  - change part of a resource."""
        self._run("PATCH", arg)

    def do_DELETE(self, arg: str) -> None:
        """DELETE <url>  - delete a resource."""
        self._run("DELETE", arg)

    # --- checks -----------------------------------------------------------
    def do_expect(self, arg: str) -> None:
        """expect <check>  - test the last response. Examples:
  expect status 200
  expect time < 800
  expect json.login == "octocat"
  expect json.items.0.id exists
  expect header Content-Type contains json
  expect body contains hello"""
        if self.last is None:
            self.say("Send a request first, then use expect.", "warning")
            return
        try:
            outcome = run_check(self.last, arg)
        except ValueError as exc:
            self.say(f"Error: {exc}", "error")
            return
        self.last.checks.append(outcome)
        formatter.render_checks([outcome], self.console)

    # --- settings ---------------------------------------------------------
    def do_header(self, arg: str) -> None:
        """header <Name> <value>  - send this header with every request.
header remove <Name>     - stop sending one header.
header clear             - remove all headers.
header                   - list the current headers."""
        parts = arg.split(maxsplit=1)
        if not parts:
            if self.headers:
                for name, value in self.headers.items():
                    shown = value if name.lower() != "authorization" else value[:12] + "..."
                    self.console.print(f"  [cyan]{name}[/cyan]: {shown}")
            else:
                self.say("No custom headers.")
        elif parts == ["clear"]:
            self.headers.clear()
            self.say("All headers removed.", "success")
        elif parts[0] == "remove" and len(parts) == 2:
            removed = self.headers.pop(parts[1], None)
            self.say(f"Removed {parts[1]}." if removed else f"No header called {parts[1]}.")
        elif len(parts) == 2:
            self.headers[parts[0]] = parts[1]
            self.say(f"Header set: {parts[0]}", "success")
        else:
            self.say("usage: header <Name> <value>", "error")

    def do_timeout(self, arg: str) -> None:
        """timeout <seconds>  - how long to wait for an answer (default 10)."""
        try:
            value = float(arg)
            if value <= 0:
                raise ValueError
        except ValueError:
            self.say(f"Current timeout: {self.timeout:g} s. Usage: timeout <seconds>")
            return
        self.timeout = value
        self.say(f"Timeout set to {value:g} s.", "success")

    def do_show(self, arg: str) -> None:
        """show headers on|off  - show response headers with every result."""
        words = arg.split()
        if len(words) == 2 and words[0] == "headers" and words[1] in ("on", "off"):
            self.show_headers = words[1] == "on"
            self.say(f"Response headers {'shown' if self.show_headers else 'hidden'}.", "success")
        else:
            self.say("usage: show headers on|off", "error")

    # --- history, saving, export -----------------------------------------
    def do_history(self, arg: str) -> None:
        """history  - list the requests sent in this session."""
        formatter.render_history(self.history, self.console)

    def do_save(self, arg: str) -> None:
        """save <name>  - save the last request so you can run it again later."""
        name = arg.strip()
        if not name or self.last is None:
            self.say("usage: save <name>  (after sending a request)", "error")
            return
        saved = load_saved(self.saved_file)
        saved[name] = self.last.request.to_dict()
        self.saved_file.write_text(json.dumps(saved, indent=2), encoding="utf-8")
        self.say(f"Saved as '{name}'.", "success")

    def do_run(self, arg: str) -> None:
        """run <name>  - send a saved request again.  run (no name) lists them."""
        saved = load_saved(self.saved_file)
        name = arg.strip()
        if not name:
            if saved:
                for key, data in saved.items():
                    self.console.print(f"  [cyan]{key}[/cyan]: {data['method']} {data['url']}")
            else:
                self.say("No saved requests yet. Use save <name>.")
            return
        if name not in saved:
            self.say(f"No saved request called '{name}'.", "error")
            return
        self._send(ApiRequest.from_dict(saved[name]))

    def do_export(self, arg: str) -> None:
        """export <file.json>  - save a summary of this session's results."""
        target = arg.strip() or "veriapi_report.json"
        if not self.history:
            self.say("Nothing to export yet.", "warning")
            return
        data = [result.to_dict() for result in self.history]
        Path(target).write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.say(f"Exported {len(data)} results to {target}.", "success")

    # --- NETCONF and Webex -----------------------------------------------
    def do_netconf(self, arg: str) -> None:
        """netconf  - show the device's hostname and interfaces over NETCONF.
Settings: NETCONF_HOST, NETCONF_PORT, NETCONF_USER, NETCONF_PASSWORD in .env"""
        get_summary = getattr(netconf_client, "get_device_summary", None)
        if get_summary is None:
            self.say("The NETCONF module is not finished yet (netconf_client.py).", "warning")
            return
        try:
            with self.console.status("Connecting to the device over NETCONF ..."):
                summary = get_summary()
        except netconf_client.NetconfError as exc:
            self.say(f"NETCONF error: {exc}", "error")
            return
        formatter.render_interfaces(summary["hostname"], summary["interfaces"], self.console)
        self.say(f"{summary['capabilities']} NETCONF capabilities advertised by the device.")

    def do_send_report(self, arg: str) -> None:
        """send_report  - post a summary of this session to the Webex space.
(You can also type: send-report)"""
        message = build_summary(self.history)
        try:
            with self.console.status("Sending the report to Webex ..."):
                send_message(message)
        except WebexError as exc:
            self.say(f"Webex error: {exc}", "error")
            return
        self.say("Report sent to Webex.", "success")

    # --- misc -------------------------------------------------------------
    def do_clear(self, arg: str) -> None:
        """clear  - clear the screen."""
        self.console.clear()

    def do_exit(self, arg: str) -> bool:
        """exit  - quit VeriAPI."""
        self.say("Bye!")
        return True

    do_quit = do_exit

    def do_EOF(self, arg: str) -> bool:
        """Ctrl+Z / Ctrl+D quits too."""
        self.console.print()
        return self.do_exit(arg)

    def emptyline(self) -> None:
        """Do nothing when the user presses Enter on an empty line."""

    def default(self, line: str) -> None:
        """Accept lower-case methods (get https://...) and send-report."""
        word, _, rest = line.partition(" ")
        if word.upper() in SUPPORTED_METHODS:
            self._run(word.upper(), rest)
        elif word == "send-report":
            self.do_send_report(rest)
        else:
            self.say(f"Unknown command: {word}. Type 'help' to see all commands.", "error")


def run_once(argv: List[str], console: Optional[Console] = None) -> int:
    """One-shot mode: send one request, run checks, return an exit code."""
    parser = argparse.ArgumentParser(prog="python main.py", description="VeriAPI - REST API tester")
    parser.add_argument("method", type=str.upper, choices=SUPPORTED_METHODS, help="HTTP method")
    parser.add_argument("url", help="full URL, e.g. https://api.github.com/users/octocat")
    parser.add_argument("--data", help="JSON body for POST/PUT/PATCH")
    parser.add_argument("-H", "--header", action="append", default=[], metavar="NAME:VALUE",
                        help="extra header, can be repeated")
    parser.add_argument("--expect", action="append", default=[], metavar="CHECK",
                        help='check to run, e.g. "status 200" (can be repeated)')
    parser.add_argument("--headers", action="store_true", help="show response headers")
    parser.add_argument("--timeout", type=float, default=10.0, help="seconds to wait (default 10)")
    args = parser.parse_args(argv)
    console = console or Console()

    headers = {}
    for item in args.header:
        name, sep, value = item.partition(":")
        if not sep:
            console.print(f"[red]Bad header '{item}' (use NAME:VALUE)[/red]")
            return 2
        headers[name.strip()] = value.strip()

    try:
        req = build_request(args.method, f"{args.url} {args.data or ''}", headers, args.timeout)
    except ValueError as exc:
        console.print(f"[red]Error: {exc}[/red]")
        return 2

    result = execute(req)
    formatter.render_result(result, console, show_headers=args.headers)
    if args.expect:
        try:
            outcomes = run_checks(result, args.expect)
        except ValueError as exc:
            console.print(f"[red]Error: {exc}[/red]")
            return 2
        formatter.render_checks(outcomes, console)
    return 0 if result.ok and result.checks_passed else 1


def main(argv: Optional[List[str]] = None) -> int:
    """Start the prompt, or run one request when arguments are given."""
    if argv:
        return run_once(argv)
    if os.name == "nt":
        os.system("")  # turn on colour codes in older Windows terminals
    VeriApiShell().cmdloop()
    return 0

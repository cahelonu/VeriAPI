"""Output formatter.  OWNER: Emcel

Everything VeriAPI prints goes through this module, using the `rich` library
for colours, tables, panels and syntax highlighting.

Colour rules for status codes:
    2xx green (success)   3xx cyan (redirect)
    4xx yellow (client error)   5xx red (server error)

Every function takes a rich Console, so tests can pass a Console that writes
to a string and check the text without colours.
"""

from __future__ import annotations

import json
from typing import Iterable, List, Optional

from rich.console import Console, Group
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from .models import ApiResult, CheckOutcome

MAX_BODY_LINES = 60          # longer bodies are cut, with a note
THEME = "monokai"


def status_style(status_code: Optional[int]) -> str:
    """Pick a colour for a status code."""
    if status_code is None:
        return "bold red"
    if 200 <= status_code < 300:
        return "bold green"
    if 300 <= status_code < 400:
        return "bold cyan"
    if 400 <= status_code < 500:
        return "bold yellow"
    return "bold red"


def format_size(size_bytes: int) -> str:
    """Show a byte count as B or KB."""
    return f"{size_bytes} B" if size_bytes < 1024 else f"{size_bytes / 1024:.1f} KB"


def body_text(result: ApiResult) -> str:
    """The body as display text (pretty JSON, indented XML or plain text)."""
    if result.body_format == "json":
        return json.dumps(result.parsed_body, indent=2, ensure_ascii=False)
    if result.parsed_body is not None:
        return str(result.parsed_body)
    return result.raw_body or ""


def _cut(text: str, max_lines: int) -> tuple:
    """Keep the first max_lines lines; return (text, lines_hidden)."""
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return text, 0
    return "\n".join(lines[:max_lines]), len(lines) - max_lines


def render_result(result: ApiResult, console: Console, show_headers: bool = False,
                  max_lines: int = MAX_BODY_LINES) -> None:
    """Print one response: status line, warnings, optional headers, body."""
    req = result.request
    title = Text.assemble((f"{req.method} ", "bold"), (req.url, "underline"))

    if result.error:
        console.print(Panel(Text(result.error, style="red"), title=title,
                            subtitle="ERROR", border_style="red", expand=False))
        return

    status = Text.assemble(
        (f"{result.status_code} {result.reason}", status_style(result.status_code)),
        ("   ", ""),
        (f"{result.elapsed_ms:.0f} ms", "magenta"),
        ("   ", ""),
        (format_size(result.size_bytes), "blue"),
        ("   ", ""),
        (result.body_format.upper() or "?", "bold white"),
    )
    parts: List = [status]
    for warning in result.warnings:
        parts.append(Text(f"! {warning}", style="yellow"))

    if show_headers and result.headers:
        table = Table(show_header=True, header_style="bold cyan", box=None, pad_edge=False)
        table.add_column("Header")
        table.add_column("Value", overflow="fold")
        for key, value in result.headers.items():
            table.add_row(key, value)
        parts.append(Text(""))
        parts.append(table)

    text = body_text(result)
    if text.strip():
        shown, hidden = _cut(text, max_lines)
        parts.append(Text(""))
        if result.body_format in ("json", "xml"):
            parts.append(Syntax(shown, result.body_format, theme=THEME, word_wrap=True,
                                background_color="default"))
        else:
            parts.append(Text(shown))
        if hidden:
            parts.append(Text(f"--- {hidden} more lines hidden ---", style="dim"))

    console.print(Panel(Group(*parts), title=title, title_align="left",
                        border_style=status_style(result.status_code).replace("bold ", "")))


def render_checks(outcomes: Iterable[CheckOutcome], console: Console) -> None:
    """Print each check as PASS or FAIL, then a total."""
    outcomes = list(outcomes)
    for outcome in outcomes:
        mark = Text(" PASS ", style="bold black on green") if outcome.passed \
            else Text(" FAIL ", style="bold white on red")
        console.print(Text.assemble(mark, " ", outcome.expression, ("  " + outcome.detail, "dim")))
    passed = sum(outcome.passed for outcome in outcomes)
    style = "green" if passed == len(outcomes) else "red"
    console.print(Text(f"{passed}/{len(outcomes)} checks passed", style=f"bold {style}"))


def render_history(results: List[ApiResult], console: Console) -> None:
    """Print a table of every request sent this session."""
    if not results:
        console.print("[dim]No requests yet.[/dim]")
        return
    table = Table(title="Request history", header_style="bold cyan")
    table.add_column("#", justify="right")
    table.add_column("Method")
    table.add_column("Status")
    table.add_column("Time", justify="right")
    table.add_column("Checks")
    table.add_column("URL", overflow="fold")
    for number, result in enumerate(results, start=1):
        status = Text("ERROR", style="bold red") if result.error else \
            Text(str(result.status_code), style=status_style(result.status_code))
        if result.checks:
            passed = sum(check.passed for check in result.checks)
            checks = Text(f"{passed}/{len(result.checks)}",
                          style="green" if result.checks_passed else "red")
        else:
            checks = Text("-", style="dim")
        table.add_row(str(number), result.request.method, status,
                      f"{result.elapsed_ms:.0f} ms", checks, result.request.url)
    console.print(table)


def render_interfaces(hostname: str, interfaces: List[dict], console: Console) -> None:
    """Print the interfaces returned by netconf_client.get_interfaces()."""
    table = Table(title=f"Interfaces on {hostname or 'device'} (NETCONF)", header_style="bold cyan")
    table.add_column("Interface")
    table.add_column("Enabled")
    table.add_column("IPv4 address")
    table.add_column("Description", overflow="fold")
    for iface in interfaces:
        enabled = Text("yes", style="green") if iface.get("enabled") else Text("no", style="red")
        address = iface.get("ipv4") or "-"
        table.add_row(iface.get("name", "?"), enabled, address, iface.get("description") or "")
    console.print(table)


def render_message(console: Console, message: str, kind: str = "info") -> None:
    """Print a one-line message: info (cyan), success (green), error (red)."""
    style = {"info": "cyan", "success": "green", "error": "bold red", "warning": "yellow"}.get(kind, "")
    console.print(Text(message, style=style))

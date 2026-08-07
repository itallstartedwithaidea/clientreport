"""Command-line interface for clientreport.

    clientreport demo                 # instant sample report, no setup
    clientreport init acme            # scaffold a client config
    clientreport run acme.toml        # build the real report
    clientreport connectors           # list data sources + required config
"""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path

from . import __version__
from .config import ConfigError
from .connectors import ConnectorError, available_connectors
from .render import render_html
from .report import build_demo_report, build_report

_GREEN = "\033[32m"
_RED = "\033[31m"
_DIM = "\033[2m"
_BOLD = "\033[1m"
_RESET = "\033[0m"


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0
    try:
        return args.func(args)
    except (ConfigError, ConnectorError) as exc:
        print(f"{_RED}error:{_RESET} {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:  # pragma: no cover
        return 130


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clientreport",
        description="Open-source, self-hosted client reporting for agencies.",
    )
    parser.add_argument("--version", action="version", version=f"clientreport {__version__}")
    sub = parser.add_subparsers(dest="command")

    p_demo = sub.add_parser("demo", help="build a sample report with no setup")
    p_demo.add_argument("-o", "--output", default="demo-report.html")
    p_demo.add_argument("--no-open", action="store_true", help="don't open in a browser")
    p_demo.set_defaults(func=_cmd_demo)

    p_init = sub.add_parser("init", help="scaffold a client config file")
    p_init.add_argument("name", help="client name / slug, e.g. acme")
    p_init.add_argument("-o", "--output", help="config path (default: <name>.toml)")
    p_init.set_defaults(func=_cmd_init)

    p_run = sub.add_parser("run", help="build a report from a config file")
    p_run.add_argument("config", help="path to the client .toml config")
    p_run.add_argument("-o", "--output", help="output HTML path")
    p_run.add_argument("--pdf", action="store_true", help="also export a PDF (needs the 'pdf' extra)")
    p_run.add_argument("--open", action="store_true", help="open the report when done")
    p_run.set_defaults(func=_cmd_run)

    p_conn = sub.add_parser("connectors", help="list available data sources")
    p_conn.set_defaults(func=_cmd_connectors)

    return parser


def _cmd_demo(args) -> int:
    report = build_demo_report()
    out = Path(args.output)
    out.write_text(render_html(report), encoding="utf-8")
    _done(out, report.total_kpis, len(report.sections))
    if not args.no_open:
        _open(out)
    return 0


def _cmd_init(args) -> int:
    out = Path(args.output or f"{args.name}.toml")
    if out.exists():
        print(f"{_RED}error:{_RESET} {out} already exists.", file=sys.stderr)
        return 1
    out.write_text(_TEMPLATE.format(name=args.name.title()), encoding="utf-8")
    print(f"{_GREEN}✓{_RESET} Wrote {_BOLD}{out}{_RESET}")
    print(f"{_DIM}  Edit it, then run:{_RESET} clientreport run {out}")
    return 0


def _cmd_run(args) -> int:
    report = build_report(args.config)
    out = Path(args.output or f"{_slug(report.client)}-report.html")
    html = render_html(report)
    out.write_text(html, encoding="utf-8")
    _done(out, report.total_kpis, len(report.sections))
    if args.pdf:
        _export_pdf(out)
    if args.open:
        _open(out)
    return 0


def _cmd_connectors(args) -> int:
    print(f"{_BOLD}Available data sources{_RESET}\n")
    for conn in available_connectors():
        req = ", ".join(conn.required) if conn.required else "—"
        print(f"  {_GREEN}{conn.key:<12}{_RESET} {conn.name}")
        print(f"  {_DIM}{'':<12} config: {req}{_RESET}")
    print(f"\n{_DIM}Use as `type = \"<key>\"` inside a [[source]] block.{_RESET}")
    return 0


def _export_pdf(html_path: Path) -> None:
    pdf_path = html_path.with_suffix(".pdf")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            f"{_DIM}  PDF export needs the 'pdf' extra: "
            f"pip install 'clientreport[pdf]' && playwright install chromium{_RESET}",
            file=sys.stderr,
        )
        return
    with sync_playwright() as p:  # pragma: no cover - requires browser binary
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(html_path.resolve().as_uri())
        page.pdf(path=str(pdf_path), format="A4", print_background=True)
        browser.close()
    print(f"{_GREEN}✓{_RESET} PDF exported to {_BOLD}{pdf_path}{_RESET}")


def _done(out: Path, kpis: int, sections: int) -> None:
    print(f"{_GREEN}✓{_RESET} Report written to {_BOLD}{out}{_RESET}")
    print(f"{_DIM}  {sections} sections · {kpis} KPIs{_RESET}")


def _open(path: Path) -> None:
    try:
        webbrowser.open(path.resolve().as_uri())
    except Exception:  # pragma: no cover - headless envs
        pass


def _slug(text: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in text.lower()).strip("-") or "client"


_TEMPLATE = '''# clientreport config for {name}
# Docs: https://github.com/nawazxz/clientreport

[client]
name = "{name}"
period = "last_30_days"   # or set explicit start/end = "2026-01-01"
# logo = "https://example.com/logo.png"

[agency]
name = "Your Agency"
brand_color = "#4f46e5"
footer = "Confidential — prepared for {name}"

# --- Data sources -----------------------------------------------------------
# Run `clientreport connectors` to see every option and its required config.
# Secrets use env: references so this file is safe to commit.

[[source]]
type = "ga4"
property_id = "123456789"
access_token = "env:GA4_ACCESS_TOKEN"

[[source]]
type = "hubspot"
token = "env:HUBSPOT_TOKEN"

# [[source]]
# type = "callrail"
# account_id = "ACCxxxxxxxx"
# api_key = "env:CALLRAIL_KEY"
'''


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

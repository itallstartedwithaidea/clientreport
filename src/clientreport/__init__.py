"""clientreport — open-source, self-hosted client reporting for agencies.

Turn one config file into a branded, print-ready report that pulls from the
tools marketing agencies actually use: Google Analytics 4, Google Ads, Meta
Ads, HubSpot and CallRail. No SaaS subscription, no data leaving your machine.

Public API
----------
    from clientreport import build_report, render_html, Report

    report = build_report("clients/acme.toml")
    html = render_html(report)
"""

from .model import Metric, Series, Table, Section, Report, Period
from .report import build_report, build_demo_report
from .render import render_html

__version__ = "0.1.0"

__all__ = [
    "Metric",
    "Series",
    "Table",
    "Section",
    "Report",
    "Period",
    "build_report",
    "build_demo_report",
    "render_html",
    "__version__",
]

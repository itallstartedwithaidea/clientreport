"""Render a Report into a single self-contained, print-ready HTML document.

No templating engine, no external CSS/JS/fonts, no network requests at view
time — the output is one file you can email, host, or print to PDF and it looks
identical everywhere. That portability is the whole point.
"""

from __future__ import annotations

import html

from .charts import render_series, render_donut
from .format import format_delta, format_value
from .model import Metric, Report, Section, Series, Table


def render_html(report: Report) -> str:
    """Return the full HTML document for a report."""
    color = report.brand_color
    body = "\n".join(_section(s, color) for s in report.sections)
    return _DOCUMENT.format(
        title=html.escape(f"{report.client} — Report"),
        css=_css(color),
        header=_header(report),
        body=body,
        footer=_footer(report),
    )


def _header(report: Report) -> str:
    logo = (
        f'<img class="cr-logo" src="{html.escape(report.logo)}" alt="logo"/>'
        if report.logo
        else ""
    )
    agency = (
        f'<div class="cr-agency">Prepared by {html.escape(report.agency)}</div>'
        if report.agency
        else ""
    )
    return f"""<header class="cr-header">
  <div class="cr-head-left">
    {logo}
    <div>
      <div class="cr-client">{html.escape(report.client)}</div>
      <div class="cr-period">{html.escape(report.period.label)}</div>
    </div>
  </div>
  <div class="cr-head-right">
    {agency}
    <div class="cr-dates">{html.escape(f"{report.period.start:%b %d} – {report.period.end:%b %d, %Y}")}</div>
  </div>
</header>"""


def _section(section: Section, color: str) -> str:
    kpis = (
        f'<div class="cr-kpis">{"".join(_kpi(m) for m in section.kpis)}</div>'
        if section.kpis
        else ""
    )
    charts = "".join(_chart_card(c, color) for c in section.charts)
    charts_block = f'<div class="cr-charts">{charts}</div>' if charts else ""
    tables = "".join(_table(t) for t in section.tables)
    note = (
        f'<p class="cr-note">{html.escape(section.note)}</p>' if section.note else ""
    )
    return f"""<section class="cr-section">
  <h2 class="cr-section-title"><span class="cr-dot-mark"></span>{html.escape(section.title)}</h2>
  {kpis}
  {charts_block}
  {tables}
  {note}
</section>"""


def _kpi(metric: Metric) -> str:
    value = format_value(metric.value, metric.fmt, metric.unit)
    delta = metric.delta
    if delta is None:
        trend = '<span class="cr-delta cr-flat">—</span>'
    else:
        good = metric.is_positive
        cls = "cr-up" if good else ("cr-down" if good is False else "cr-flat")
        arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "•")
        trend = f'<span class="cr-delta {cls}">{arrow} {format_delta(delta)}</span>'
    return f"""<div class="cr-kpi">
  <div class="cr-kpi-label">{html.escape(metric.label)}</div>
  <div class="cr-kpi-value">{value}</div>
  {trend}
</div>"""


def _chart_card(series: Series, color: str) -> str:
    return f"""<div class="cr-chart-card">
  <div class="cr-chart-title">{html.escape(series.label)}</div>
  {render_series(series, color)}
</div>"""


def _table(table: Table) -> str:
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in table.columns)
    rows = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in row) + "</tr>"
        for row in table.rows
    )
    title = (
        f'<div class="cr-chart-title">{html.escape(table.title)}</div>'
        if table.title
        else ""
    )
    return f"""<div class="cr-table-card">
  {title}
  <table class="cr-table"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>
</div>"""


def _footer(report: Report) -> str:
    parts = []
    if report.footer:
        parts.append(html.escape(report.footer))
    if report.generated_at:
        parts.append(f"Generated {html.escape(report.generated_at)}")
    parts.append('Built with clientreport')
    return '<footer class="cr-footer">' + " · ".join(parts) + "</footer>"


# --------------------------------------------------------------------------- #
# Styling
# --------------------------------------------------------------------------- #

def _css(color: str) -> str:
    return _CSS.replace("__BRAND__", color)


_CSS = """
:root { --brand: __BRAND__; }
* { box-sizing: border-box; }
body {
  margin: 0; background: #f4f5f7; color: #1a1d24;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.cr-page { max-width: 900px; margin: 0 auto; padding: 32px 24px 64px; }
.cr-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 24px 28px; background: #fff; border-radius: 16px;
  box-shadow: 0 1px 3px rgba(16,24,40,.06); margin-bottom: 22px;
  border-top: 4px solid var(--brand);
}
.cr-head-left { display: flex; align-items: center; gap: 16px; }
.cr-logo { height: 44px; width: auto; border-radius: 8px; }
.cr-client { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
.cr-period { color: #667085; font-size: 13px; margin-top: 2px; }
.cr-head-right { text-align: right; }
.cr-agency { font-size: 13px; font-weight: 600; color: var(--brand); }
.cr-dates { font-size: 12px; color: #98a2b3; margin-top: 2px; }

.cr-section {
  background: #fff; border-radius: 16px; padding: 22px 24px; margin-bottom: 20px;
  box-shadow: 0 1px 3px rgba(16,24,40,.06);
}
.cr-section-title {
  font-size: 15px; font-weight: 700; margin: 0 0 18px; letter-spacing: -0.01em;
  display: flex; align-items: center; gap: 8px; text-transform: none;
}
.cr-dot-mark {
  width: 9px; height: 9px; border-radius: 3px; background: var(--brand);
  display: inline-block;
}

.cr-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.cr-kpi {
  background: #fafbfc; border: 1px solid #eef0f4; border-radius: 12px; padding: 14px 16px;
}
.cr-kpi-label { font-size: 12px; color: #667085; font-weight: 500; }
.cr-kpi-value { font-size: 26px; font-weight: 700; margin: 6px 0 4px; letter-spacing: -0.02em; }
.cr-delta { font-size: 12px; font-weight: 600; }
.cr-up { color: #0a8f5b; }
.cr-down { color: #d1453b; }
.cr-flat { color: #98a2b3; }

.cr-charts { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-top: 18px; }
.cr-chart-card { border: 1px solid #eef0f4; border-radius: 12px; padding: 14px 16px 8px; }
.cr-chart-title { font-size: 13px; font-weight: 600; color: #344054; margin-bottom: 6px; }
.cr-chart { width: 100%; height: auto; }
.cr-grid { stroke: #eef0f4; stroke-width: 1; }
.cr-ylabel { fill: #98a2b3; font-size: 10px; text-anchor: end; }
.cr-xlabel { fill: #98a2b3; font-size: 10px; text-anchor: middle; }
.cr-dot { fill: #fff; stroke: var(--brand); stroke-width: 2; }
.cr-donut { width: 140px; height: 140px; }
.cr-donut-value { font-size: 26px; font-weight: 700; text-anchor: middle; fill: #1a1d24; }
.cr-donut-label { font-size: 11px; text-anchor: middle; fill: #667085; }

.cr-table-card { margin-top: 18px; border: 1px solid #eef0f4; border-radius: 12px; padding: 14px 16px; }
.cr-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.cr-table th {
  text-align: left; color: #667085; font-weight: 600; font-size: 11px;
  text-transform: uppercase; letter-spacing: .03em; padding: 8px 10px;
  border-bottom: 1px solid #eef0f4;
}
.cr-table td { padding: 9px 10px; border-bottom: 1px solid #f4f5f7; }
.cr-table tr:last-child td { border-bottom: none; }

.cr-note { font-size: 13px; color: #667085; margin: 16px 0 0; line-height: 1.5; }
.cr-footer { text-align: center; color: #98a2b3; font-size: 12px; padding: 12px 0; }

@media (max-width: 640px) {
  .cr-kpis { grid-template-columns: repeat(2, 1fr); }
  .cr-charts { grid-template-columns: 1fr; }
  .cr-header { flex-direction: column; align-items: flex-start; gap: 12px; }
  .cr-head-right { text-align: left; }
}
@media print {
  body { background: #fff; }
  .cr-page { max-width: none; padding: 0; }
  .cr-section, .cr-header { box-shadow: none; border: 1px solid #eef0f4; break-inside: avoid; }
}
"""

_DOCUMENT = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<meta name="generator" content="clientreport"/>
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<div class="cr-page">
{header}
{body}
{footer}
</div>
</body>
</html>
"""

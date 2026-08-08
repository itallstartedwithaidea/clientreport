from datetime import date

from clientreport import build_demo_report, render_html
from clientreport.charts import render_donut, render_series
from clientreport.model import Series


def test_demo_report_shape():
    report = build_demo_report(today=date(2026, 2, 1))
    assert report.client
    assert len(report.sections) == 4
    assert report.total_kpis == 16


def test_render_html_is_self_contained():
    report = build_demo_report(today=date(2026, 2, 1))
    html = render_html(report)
    assert html.startswith("<!DOCTYPE html>")
    # brand colour injected into CSS
    assert report.brand_color in html
    # no external assets — fully portable
    assert "http://" not in html.split("<style>")[1].split("</style>")[0]
    assert "<script" not in html  # static, safe to email
    assert html.count("<svg") >= 4


def test_render_escapes_client_name():
    report = build_demo_report(today=date(2026, 2, 1))
    report.client = "<script>alert(1)</script>"
    html = render_html(report)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_chart_svg_output():
    s = Series("Sessions", ["Jan 01", "Jan 02", "Jan 03"], [10, 20, 15])
    svg = render_series(s, "#4f46e5")
    assert svg.startswith("<svg")
    assert "polyline" in svg  # line chart

    bar = render_series(Series("x", ["a", "b"], [1, 2], kind="bar"), "#000")
    assert "<rect" in bar


def test_donut_clamps_range():
    assert "100%" in render_donut(150, "#000")
    assert "0%" in render_donut(-10, "#000")

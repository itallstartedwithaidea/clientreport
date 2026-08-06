"""Inline SVG charts, hand-built with zero dependencies.

Why SVG-by-hand instead of matplotlib/plotly? Because the whole report is a
single self-contained HTML file with no external assets — it emails cleanly,
prints crisply to PDF, and renders identically everywhere. Inline SVG is the
only charting approach that survives all three.

Every function returns an SVG string sized to fit the report's card layout.
Colours flow from the agency's brand colour so charts match the client's deck.
"""

from __future__ import annotations

from .model import Series

# Chart canvas geometry (viewBox units; scales fluidly via CSS width).
_W = 520
_H = 220
_PAD_L = 44
_PAD_R = 16
_PAD_T = 18
_PAD_B = 34


def _nice_max(value: float) -> float:
    """Round an axis maximum up to a clean number (10, 25, 50, 100, ...)."""
    if value <= 0:
        return 1.0
    import math

    magnitude = 10 ** math.floor(math.log10(value))
    for step in (1, 2, 2.5, 5, 10):
        candidate = step * magnitude
        if candidate >= value:
            return candidate
    return 10 * magnitude


def _x(i: int, n: int) -> float:
    if n <= 1:
        return _PAD_L + (_W - _PAD_L - _PAD_R) / 2
    span = _W - _PAD_L - _PAD_R
    return _PAD_L + span * i / (n - 1)


def _y(value: float, vmax: float) -> float:
    span = _H - _PAD_T - _PAD_B
    return _PAD_T + span * (1 - (value / vmax if vmax else 0))


def _axis(vmax: float, categories: list[str]) -> str:
    """Gridlines, y labels and a thinned set of x labels."""
    parts: list[str] = []
    for frac in (0, 0.5, 1.0):
        y = _PAD_T + (_H - _PAD_T - _PAD_B) * frac
        value = vmax * (1 - frac)
        parts.append(
            f'<line x1="{_PAD_L}" y1="{y:.1f}" x2="{_W - _PAD_R}" y2="{y:.1f}" '
            f'class="cr-grid"/>'
        )
        parts.append(
            f'<text x="{_PAD_L - 8}" y="{y + 4:.1f}" class="cr-ylabel">'
            f"{_short(value)}</text>"
        )
    n = len(categories)
    step = max(1, n // 6)
    for i in range(0, n, step):
        x = _x(i, n)
        parts.append(
            f'<text x="{x:.1f}" y="{_H - 12}" class="cr-xlabel">{categories[i]}</text>'
        )
    return "".join(parts)


def _short(value: float) -> str:
    if abs(value) >= 1000:
        return f"{value / 1000:.1f}".rstrip("0").rstrip(".") + "k"
    if value % 1:
        return f"{value:.1f}"
    return f"{value:.0f}"


def render_series(series: Series, color: str) -> str:
    """Dispatch to a bar or line chart based on the series kind."""
    if series.kind == "bar":
        return _bar_chart(series, color)
    return _line_chart(series, color)


def _line_chart(series: Series, color: str) -> str:
    vmax = _nice_max(max(series.points, default=1))
    n = len(series.points)
    pts = [(_x(i, n), _y(v, vmax)) for i, v in enumerate(series.points)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    # Area fill under the line, closed to the baseline.
    baseline = _H - _PAD_B
    area = (
        f"{pts[0][0]:.1f},{baseline:.1f} "
        + line
        + f" {pts[-1][0]:.1f},{baseline:.1f}"
    )
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" class="cr-dot"/>' for x, y in pts
    )
    gid = f"grad{abs(hash(series.label)) % 100000}"
    return f"""<svg viewBox="0 0 {_W} {_H}" class="cr-chart" role="img" aria-label="{_esc(series.label)}">
  <defs>
    <linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{color}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{color}" stop-opacity="0.02"/>
    </linearGradient>
  </defs>
  {_axis(vmax, series.categories)}
  <polygon points="{area}" fill="url(#{gid})" stroke="none"/>
  <polyline points="{line}" fill="none" stroke="{color}" stroke-width="2.5"
    stroke-linejoin="round" stroke-linecap="round"/>
  {dots}
</svg>"""


def _bar_chart(series: Series, color: str) -> str:
    vmax = _nice_max(max(series.points, default=1))
    n = len(series.points)
    span = _W - _PAD_L - _PAD_R
    slot = span / max(n, 1)
    bw = slot * 0.62
    bars: list[str] = []
    baseline = _H - _PAD_B
    for i, v in enumerate(series.points):
        x = _PAD_L + slot * i + (slot - bw) / 2
        y = _y(v, vmax)
        h = baseline - y
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{max(h, 0):.1f}" '
            f'rx="3" fill="{color}"/>'
        )
    return f"""<svg viewBox="0 0 {_W} {_H}" class="cr-chart" role="img" aria-label="{_esc(series.label)}">
  {_axis(vmax, series.categories)}
  {"".join(bars)}
</svg>"""


def render_donut(percent: float, color: str, label: str = "") -> str:
    """A single-value donut/gauge, e.g. goal completion rate."""
    percent = max(0.0, min(100.0, percent))
    r = 52
    cx = cy = 70
    circumference = 2 * 3.141592653589793 * r
    filled = circumference * percent / 100.0
    return f"""<svg viewBox="0 0 140 140" class="cr-donut" role="img" aria-label="{_esc(label)} {percent:.0f}%">
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#eef0f4" stroke-width="14"/>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="14"
    stroke-linecap="round" stroke-dasharray="{filled:.1f} {circumference:.1f}"
    transform="rotate(-90 {cx} {cy})"/>
  <text x="{cx}" y="{cy + 2}" class="cr-donut-value">{percent:.0f}%</text>
  <text x="{cx}" y="{cy + 22}" class="cr-donut-label">{_esc(label)}</text>
</svg>"""


def _esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )

"""Value formatting helpers shared by the renderer and the CLI.

Kept dependency-free and locale-agnostic on purpose: agency reports need to be
predictable and identical across machines, not surprised by a server's locale.
"""

from __future__ import annotations


def format_value(value: float, fmt: str, unit: str = "") -> str:
    """Render a raw metric value the way it should appear on the report."""
    if fmt == "currency":
        return f"{unit or '$'}{_thousands(value, 2 if value % 1 else 0)}"
    if fmt == "percent":
        return f"{value:,.1f}%"
    if fmt == "duration":
        return _duration(value)
    if fmt == "compact":
        return _compact(value) + (f" {unit}" if unit else "")
    # plain number
    text = _thousands(value, 2 if value % 1 else 0)
    return f"{text} {unit}".strip()


def format_delta(delta: float | None) -> str:
    """Format a percentage change with an explicit sign, e.g. '+12.4%'."""
    if delta is None:
        return "—"
    sign = "+" if delta >= 0 else "−"  # note: proper minus sign, not hyphen
    return f"{sign}{abs(delta):,.1f}%"


def _thousands(value: float, decimals: int) -> str:
    return f"{value:,.{decimals}f}"


def _compact(value: float) -> str:
    """1_234 -> '1.2K', 2_500_000 -> '2.5M'. Great for big KPI cards."""
    n = float(value)
    for suffix, threshold in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(n) >= threshold:
            trimmed = n / threshold
            return f"{trimmed:.1f}".rstrip("0").rstrip(".") + suffix
    return f"{n:,.0f}"


def _duration(seconds: float) -> str:
    """Seconds -> 'm:ss', e.g. average session duration."""
    seconds = int(round(seconds))
    minutes, secs = divmod(seconds, 60)
    if minutes >= 60:
        hours, minutes = divmod(minutes, 60)
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"

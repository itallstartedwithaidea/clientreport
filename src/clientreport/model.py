"""Core data model for a client report.

Everything a connector produces is expressed with these small, JSON-friendly
dataclasses. The renderer only ever sees this model, so any new data source can
be wired in without touching the templating layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta


# --------------------------------------------------------------------------- #
# Reporting period
# --------------------------------------------------------------------------- #

# Human-friendly period presets an agency actually uses on client reports.
PERIOD_PRESETS = {
    "last_7_days": 7,
    "last_14_days": 14,
    "last_28_days": 28,
    "last_30_days": 30,
    "last_90_days": 90,
    "last_quarter": 90,
    "last_month": 30,
}


@dataclass(frozen=True)
class Period:
    """A reporting window plus the comparison window immediately before it."""

    start: date
    end: date
    label: str

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    @property
    def previous(self) -> "Period":
        """The equal-length window directly before this one (for deltas)."""
        length = self.days
        prev_end = self.start - timedelta(days=1)
        prev_start = prev_end - timedelta(days=length - 1)
        return Period(prev_start, prev_end, "Previous period")

    @classmethod
    def preset(cls, name: str, today: date | None = None) -> "Period":
        today = today or date.today()
        if name not in PERIOD_PRESETS:
            raise ValueError(
                f"Unknown period preset {name!r}. "
                f"Choose one of: {', '.join(sorted(PERIOD_PRESETS))}, "
                f"or set explicit start/end dates."
            )
        length = PERIOD_PRESETS[name]
        end = today - timedelta(days=1)  # yesterday; today is usually partial
        start = end - timedelta(days=length - 1)
        label = name.replace("_", " ").title()
        return cls(start, end, label)

    @classmethod
    def between(cls, start: date, end: date, label: str | None = None) -> "Period":
        if end < start:
            raise ValueError("Period end date is before its start date.")
        label = label or f"{start:%b %d, %Y} – {end:%b %d, %Y}"
        return cls(start, end, label)


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #

# Supported value formats. Kept as plain strings so configs and tests stay simple.
FORMATS = {"number", "currency", "percent", "duration", "compact"}


@dataclass
class Metric:
    """A single headline number, optionally compared to the prior period."""

    label: str
    value: float
    unit: str = ""
    previous: float | None = None
    fmt: str = "number"
    higher_is_better: bool = True

    def __post_init__(self) -> None:
        if self.fmt not in FORMATS:
            raise ValueError(f"Unknown metric format {self.fmt!r}. One of {FORMATS}.")

    @property
    def delta(self) -> float | None:
        """Percentage change vs the previous period, or None if incomparable."""
        if self.previous is None or self.previous == 0:
            return None
        return (self.value - self.previous) / abs(self.previous) * 100.0

    @property
    def is_positive(self) -> bool | None:
        """True when the movement is good news for the client, honouring
        `higher_is_better` (cost-per-lead going *down* is positive)."""
        d = self.delta
        if d is None or d == 0:
            return None
        improved = d > 0
        return improved if self.higher_is_better else not improved


@dataclass
class Series:
    """A labelled sequence of values, rendered as a bar or line chart."""

    label: str
    categories: list[str]
    points: list[float]
    kind: str = "line"  # "line" | "bar"

    def __post_init__(self) -> None:
        if len(self.categories) != len(self.points):
            raise ValueError(
                f"Series {self.label!r}: {len(self.categories)} categories but "
                f"{len(self.points)} points — they must match."
            )
        if self.kind not in {"line", "bar"}:
            raise ValueError(f"Series kind must be 'line' or 'bar', got {self.kind!r}.")


@dataclass
class Table:
    """A simple tabular block, e.g. top landing pages or top campaigns."""

    columns: list[str]
    rows: list[list[object]]
    title: str = ""


@dataclass
class Section:
    """One data source's contribution to the report."""

    title: str
    source: str
    kpis: list[Metric] = field(default_factory=list)
    charts: list[Series] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)
    note: str = ""


@dataclass
class Report:
    """The whole document handed to the renderer."""

    client: str
    period: Period
    sections: list[Section] = field(default_factory=list)
    agency: str = ""
    brand_color: str = "#4f46e5"
    logo: str = ""
    footer: str = ""
    generated_at: str = ""

    @property
    def total_kpis(self) -> int:
        return sum(len(s.kpis) for s in self.sections)

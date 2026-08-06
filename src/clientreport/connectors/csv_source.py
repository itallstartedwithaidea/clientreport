"""Generic CSV connector — the universal escape hatch.

Export anything to CSV and clientreport will chart it. First column is treated
as the category (usually a date); remaining numeric columns become KPI totals
and a line chart each. Perfect for data that lives in a spreadsheet or a tool
without an API.

    [[source]]
    type = "csv"
    title = "Newsletter"
    path = "data/newsletter.csv"
    chart = "line"     # or "bar"
"""

from __future__ import annotations

import csv
from pathlib import Path

from ..model import Metric, Period, Section, Series
from .base import Connector, ConnectorError


class CSVConnector(Connector):
    key = "csv"
    name = "CSV file"
    required = ("path",)

    def fetch(self, period: Period) -> Section:
        self._require("path")
        path = Path(str(self.options.get("path")))
        if not path.exists():
            raise ConnectorError(f"CSV file not found: {path}")

        with path.open(newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            rows = [r for r in reader if r]
        if len(rows) < 2:
            raise ConnectorError(f"{path} needs a header row and at least one data row.")

        header, *data = rows
        categories = [r[0] for r in data]
        kind = str(self.options.get("chart", "line"))

        kpis: list[Metric] = []
        charts: list[Series] = []
        for col in range(1, len(header)):
            values = [_num(r[col]) for r in data if col < len(r)]
            if not values:
                continue
            label = header[col]
            kpis.append(Metric(label, sum(values), fmt="compact"))
            charts.append(Series(label, categories, values, kind=kind))

        if not kpis:
            raise ConnectorError(f"{path} has no numeric columns to report on.")

        return Section(
            title=str(self.options.get("title", path.stem.replace("_", " ").title())),
            source="csv",
            kpis=kpis,
            charts=charts,
        )


def _num(text: str) -> float:
    cleaned = text.strip().replace(",", "").replace("$", "").replace("%", "")
    try:
        return float(cleaned)
    except ValueError:
        return 0.0

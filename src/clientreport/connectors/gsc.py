"""Google Search Console connector — organic search performance.

Uses the Search Analytics API. Auth is an OAuth2 bearer token with the
`webmasters.readonly` scope (mint it the same way as GA4 — see
docs/connectors.md).

    [[source]]
    type = "gsc"
    site_url = "https://acme.com/"          # or "sc-domain:acme.com"
    access_token = "env:GSC_ACCESS_TOKEN"
"""

from __future__ import annotations

import urllib.parse

from ..model import Metric, Period, Section, Series, Table
from .base import Connector, ConnectorError, http_post_json

_ENDPOINT = "https://www.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query"


class GSCConnector(Connector):
    key = "gsc"
    name = "Google Search Console"
    required = ("site_url", "access_token")

    def fetch(self, period: Period) -> Section:
        self._require("site_url", "access_token")
        site = urllib.parse.quote(str(self.options.get("site_url")), safe="")
        token = str(self.options.get("access_token"))
        headers = {"Authorization": f"Bearer {token}"}

        totals = self._query(site, headers, period, dimensions=["date"])
        clicks = sum(_f(r.get("clicks")) for r in totals)
        impressions = sum(_f(r.get("impressions")) for r in totals)
        # CTR and position are ratios/averages — weight by impressions.
        ctr = (clicks / impressions * 100) if impressions else 0.0
        position = _weighted_position(totals)

        dates = [_fmt_date(r.get("keys", [""])[0]) for r in totals]
        click_series = [_f(r.get("clicks")) for r in totals]

        queries = self._query(site, headers, period, dimensions=["query"], limit=10)
        rows = [
            [
                r.get("keys", ["—"])[0],
                f"{int(_f(r.get('clicks'))):,}",
                f"{int(_f(r.get('impressions'))):,}",
                f"{_f(r.get('position')):.1f}",
            ]
            for r in queries
        ]

        return Section(
            title="Organic Search — Google Search Console",
            source="gsc",
            kpis=[
                Metric("Clicks", clicks, fmt="compact"),
                Metric("Impressions", impressions, fmt="compact"),
                Metric("Avg. CTR", ctr, fmt="percent"),
                Metric("Avg. position", position, fmt="number", higher_is_better=False),
            ],
            charts=[Series("Organic clicks over time", dates, click_series)]
            if dates
            else [],
            tables=[
                Table(
                    columns=["Query", "Clicks", "Impressions", "Position"],
                    rows=rows,
                    title="Top search queries",
                )
            ]
            if rows
            else [],
        )

    def _query(self, site, headers, period: Period, dimensions, limit=None):
        body = {
            "startDate": period.start.isoformat(),
            "endDate": period.end.isoformat(),
            "dimensions": dimensions,
        }
        if limit:
            body["rowLimit"] = limit
        data = http_post_json(_ENDPOINT.format(site=site), body, headers=headers)
        rows = data.get("rows", [])
        if not rows and dimensions == ["date"]:
            raise ConnectorError(
                f"Search Console returned no data for {period.label}. "
                f"Check the site_url matches a verified property exactly."
            )
        return rows


def _weighted_position(rows) -> float:
    total_imp = sum(_f(r.get("impressions")) for r in rows)
    if not total_imp:
        return 0.0
    return sum(_f(r.get("position")) * _f(r.get("impressions")) for r in rows) / total_imp


def _f(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _fmt_date(iso: str) -> str:
    try:
        from datetime import date

        d = date.fromisoformat(iso)
        return f"{d:%b %d}"
    except ValueError:
        return iso

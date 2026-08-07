"""Google Analytics 4 connector (Data API v1beta, `runReport`).

Auth: GA4's Data API takes an OAuth2 bearer token. Rather than bundle a heavy
Google auth stack, clientreport expects a short-lived access token you mint
however you like (a service account, `gcloud auth print-access-token`, or your
own refresh flow) and pass in via config:

    [[source]]
    type = "ga4"
    property_id = "123456789"
    access_token = "env:GA4_ACCESS_TOKEN"

See docs/connectors.md for a copy-paste token snippet.
"""

from __future__ import annotations

from ..model import Metric, Period, Section, Series
from .base import Connector, ConnectorError, http_post_json

_ENDPOINT = "https://analyticsdata.googleapis.com/v1beta/properties/{pid}:runReport"


class GA4Connector(Connector):
    key = "ga4"
    name = "Google Analytics 4"
    required = ("property_id", "access_token")

    def fetch(self, period: Period) -> Section:
        self._require("property_id", "access_token")
        pid = str(self.options.get("property_id"))
        token = str(self.options.get("access_token"))

        body = {
            "dateRanges": [
                {
                    "startDate": period.start.isoformat(),
                    "endDate": period.end.isoformat(),
                }
            ],
            "dimensions": [{"name": "date"}],
            "metrics": [
                {"name": "totalUsers"},
                {"name": "sessions"},
                {"name": "engagementRate"},
                {"name": "conversions"},
            ],
            "orderBys": [{"dimension": {"dimensionName": "date"}}],
        }
        data = http_post_json(
            _ENDPOINT.format(pid=pid),
            body,
            headers={"Authorization": f"Bearer {token}"},
        )
        rows = data.get("rows", [])
        if not rows:
            raise ConnectorError(
                f"GA4 property {pid} returned no data for {period.label}."
            )

        dates, users, sessions, eng, conv = [], [], [], [], []
        for row in rows:
            dims = [d.get("value", "") for d in row.get("dimensionValues", [])]
            vals = [m.get("value", "0") for m in row.get("metricValues", [])]
            dates.append(_fmt_date(dims[0]))
            users.append(_f(vals[0]))
            sessions.append(_f(vals[1]))
            eng.append(_f(vals[2]))
            conv.append(_f(vals[3]))

        return Section(
            title="Website — Google Analytics 4",
            source="ga4",
            kpis=[
                Metric("Users", sum(users), fmt="compact"),
                Metric("Sessions", sum(sessions), fmt="compact"),
                Metric(
                    "Engagement rate",
                    (sum(eng) / len(eng) * 100) if eng else 0,
                    fmt="percent",
                ),
                Metric("Conversions", sum(conv), fmt="number"),
            ],
            charts=[
                Series("Sessions over time", dates, sessions),
                Series("Conversions over time", dates, conv, kind="bar"),
            ],
        )


def _f(value: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _fmt_date(yyyymmdd: str) -> str:
    if len(yyyymmdd) == 8:
        from datetime import date

        d = date(int(yyyymmdd[:4]), int(yyyymmdd[4:6]), int(yyyymmdd[6:]))
        return f"{d:%b %d}"
    return yyyymmdd

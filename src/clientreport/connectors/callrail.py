"""CallRail connector — phone-call attribution for agencies.

Auth: an API key (v3). Header format is `Authorization: Token token=API_KEY`.

    [[source]]
    type = "callrail"
    account_id = "ACCxxxxxxxx"
    api_key = "env:CALLRAIL_KEY"
"""

from __future__ import annotations

from ..model import Metric, Period, Section, Table
from .base import Connector, http_get_json

_CALLS = "https://api.callrail.com/v3/a/{acct}/calls.json"


class CallRailConnector(Connector):
    key = "callrail"
    name = "CallRail"
    required = ("account_id", "api_key")

    def fetch(self, period: Period) -> Section:
        self._require("account_id", "api_key")
        acct = str(self.options.get("account_id"))
        key = str(self.options.get("api_key"))
        headers = {"Authorization": f"Token token={key}"}

        params = {
            "start_date": period.start.isoformat(),
            "end_date": period.end.isoformat(),
            "fields": "source_name,duration,first_call,lead_status",
            "per_page": "250",
        }
        data = http_get_json(
            _CALLS.format(acct=acct), params=params, headers=headers
        )
        calls = data.get("calls", [])

        total = len(calls)
        first_time = sum(1 for c in calls if c.get("first_call"))
        qualified = sum(
            1 for c in calls if str(c.get("lead_status", "")).lower() == "good_lead"
        )
        durations = [int(c.get("duration") or 0) for c in calls]
        avg_dur = sum(durations) / len(durations) if durations else 0

        by_source: dict[str, int] = {}
        for c in calls:
            src = c.get("source_name") or "Unknown"
            by_source[src] = by_source.get(src, 0) + 1
        rows = [
            [src, str(n)]
            for src, n in sorted(by_source.items(), key=lambda kv: -kv[1])[:8]
        ]

        return Section(
            title="Phone Leads — CallRail",
            source="callrail",
            kpis=[
                Metric("Total calls", total, fmt="number"),
                Metric("First-time callers", first_time, fmt="number"),
                Metric("Qualified leads", qualified, fmt="number"),
                Metric("Avg. call duration", avg_dur, fmt="duration"),
            ],
            tables=[
                Table(columns=["Source", "Calls"], rows=rows, title="Calls by source")
            ]
            if rows
            else [],
        )

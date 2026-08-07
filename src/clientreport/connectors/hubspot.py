"""HubSpot CRM connector.

Auth: a HubSpot private-app access token (Bearer). Create one under
Settings → Integrations → Private Apps with the `crm.objects.contacts.read`
and `crm.objects.deals.read` scopes.

    [[source]]
    type = "hubspot"
    token = "env:HUBSPOT_TOKEN"

Uses the CRM Search API to count new contacts and won deals created inside the
reporting window.
"""

from __future__ import annotations

from ..model import Metric, Period, Section, Table
from .base import Connector, ConnectorError, http_post_json

_SEARCH = "https://api.hubapi.com/crm/v3/objects/{obj}/search"


class HubSpotConnector(Connector):
    key = "hubspot"
    name = "HubSpot CRM"
    required = ("token",)

    def fetch(self, period: Period) -> Section:
        self._require("token")
        token = str(self.options.get("token"))
        headers = {"Authorization": f"Bearer {token}"}

        start_ms = _ms(period.start)
        end_ms = _ms(period.end, end_of_day=True)

        new_contacts = self._count("contacts", "createdate", start_ms, end_ms, headers)
        new_deals = self._count("deals", "createdate", start_ms, end_ms, headers)
        won_deals, won_value, stages = self._deals_detail(start_ms, end_ms, headers)

        return Section(
            title="Pipeline — HubSpot CRM",
            source="hubspot",
            kpis=[
                Metric("New contacts", new_contacts, fmt="number"),
                Metric("New deals", new_deals, fmt="number"),
                Metric("Deals won", won_deals, fmt="number"),
                Metric("Revenue won", won_value, fmt="currency"),
            ],
            tables=[
                Table(
                    columns=["Deal stage", "Deals", "Value"],
                    rows=stages,
                    title="Deals created by stage",
                )
            ]
            if stages
            else [],
        )

    def _count(self, obj, prop, start_ms, end_ms, headers) -> int:
        body = {
            "filterGroups": [
                {
                    "filters": [
                        {"propertyName": prop, "operator": "GTE", "value": start_ms},
                        {"propertyName": prop, "operator": "LTE", "value": end_ms},
                    ]
                }
            ],
            "limit": 1,
        }
        data = http_post_json(_SEARCH.format(obj=obj), body, headers=headers)
        return int(data.get("total", 0))

    def _deals_detail(self, start_ms, end_ms, headers):
        body = {
            "filterGroups": [
                {
                    "filters": [
                        {"propertyName": "createdate", "operator": "GTE", "value": start_ms},
                        {"propertyName": "createdate", "operator": "LTE", "value": end_ms},
                    ]
                }
            ],
            "properties": ["dealstage", "amount", "dealname"],
            "limit": 100,
        }
        data = http_post_json(_SEARCH.format(obj="deals"), body, headers=headers)
        results = data.get("results", [])
        by_stage: dict[str, list[float]] = {}
        won_deals = 0
        won_value = 0.0
        for r in results:
            props = r.get("properties", {})
            stage = props.get("dealstage") or "unknown"
            amount = _f(props.get("amount"))
            by_stage.setdefault(stage, []).append(amount)
            if "won" in stage.lower() or "closedwon" in stage.lower():
                won_deals += 1
                won_value += amount
        rows = [
            [stage, str(len(v)), f"${sum(v):,.0f}"]
            for stage, v in sorted(by_stage.items(), key=lambda kv: -sum(kv[1]))
        ]
        return won_deals, won_value, rows


def _f(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _ms(d, end_of_day: bool = False) -> str:
    from datetime import datetime, time, timezone

    t = time(23, 59, 59) if end_of_day else time(0, 0, 0)
    dt = datetime.combine(d, t, tzinfo=timezone.utc)
    return str(int(dt.timestamp() * 1000))

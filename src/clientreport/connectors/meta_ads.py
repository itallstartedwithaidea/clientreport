"""Meta (Facebook/Instagram) Ads connector — Graph API Insights.

Auth: a long-lived access token with `ads_read`, plus the ad account id
(including the `act_` prefix).

    [[source]]
    type = "meta_ads"
    account_id = "act_1234567890"
    access_token = "env:META_TOKEN"
    api_version = "v21.0"   # optional
"""

from __future__ import annotations

from ..model import Metric, Period, Section, Table
from .base import Connector, ConnectorError, http_get_json

_BASE = "https://graph.facebook.com/{ver}/{acct}/insights"


class MetaAdsConnector(Connector):
    key = "meta_ads"
    name = "Meta Ads"
    required = ("account_id", "access_token")

    def fetch(self, period: Period) -> Section:
        self._require("account_id", "access_token")
        acct = str(self.options.get("account_id"))
        token = str(self.options.get("access_token"))
        ver = str(self.options.get("api_version", "v21.0"))

        params = {
            "access_token": token,
            "level": "campaign",
            "time_range": (
                f'{{"since":"{period.start.isoformat()}",'
                f'"until":"{period.end.isoformat()}"}}'
            ),
            "fields": "campaign_name,spend,impressions,clicks,actions",
            "limit": "100",
        }
        data = http_get_json(_BASE.format(ver=ver, acct=acct), params=params)
        rows = data.get("data", [])
        if not rows and "error" in data:
            raise ConnectorError(f"Meta API error: {data['error'].get('message')}")

        spend = clicks = impressions = conversions = 0.0
        table_rows = []
        for r in rows:
            s = _f(r.get("spend"))
            c = _f(r.get("clicks"))
            i = _f(r.get("impressions"))
            conv = _actions(r.get("actions"))
            spend += s
            clicks += c
            impressions += i
            conversions += conv
            table_rows.append(
                [
                    r.get("campaign_name", "—"),
                    f"${s:,.0f}",
                    f"{int(c):,}",
                    f"{int(conv):,}",
                ]
            )

        ctr = (clicks / impressions * 100) if impressions else 0
        cpc = (spend / clicks) if clicks else 0

        return Section(
            title="Paid Social — Meta Ads",
            source="meta_ads",
            kpis=[
                Metric("Ad spend", spend, fmt="currency", higher_is_better=False),
                Metric("Impressions", impressions, fmt="compact"),
                Metric("CTR", ctr, fmt="percent"),
                Metric("Cost / click", cpc, fmt="currency", higher_is_better=False),
            ],
            tables=[
                Table(
                    columns=["Campaign", "Spend", "Clicks", "Conv."],
                    rows=table_rows[:10],
                    title="Campaign performance",
                )
            ]
            if table_rows
            else [],
        )


def _actions(actions) -> float:
    """Sum lead/purchase style conversion actions from the Graph response."""
    if not isinstance(actions, list):
        return 0.0
    wanted = {"lead", "purchase", "offsite_conversion.fb_pixel_lead", "onsite_conversion.lead_grouped"}
    return sum(_f(a.get("value")) for a in actions if a.get("action_type") in wanted)


def _f(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0

"""Demo connector — realistic sample data, no credentials required.

This is what powers `clientreport demo`. It lets anyone see a complete, polished
report in one command before wiring up a single API key. The numbers are fixed
(not random) so the demo and its tests are perfectly reproducible.

Set `flavor` to pick which kind of section to emit: "ga4", "ads", "callrail"
or "hubspot".
"""

from __future__ import annotations

from ..model import Metric, Period, Section, Series, Table
from .base import Connector, ConnectorError


def _daily_labels(period: Period, points: list[float]) -> list[str]:
    """Evenly spaced date labels matching the number of data points."""
    n = len(points)
    span = max(period.days - 1, 1)
    labels = []
    from datetime import timedelta

    for i in range(n):
        offset = round(span * i / max(n - 1, 1))
        labels.append(f"{period.start + timedelta(days=offset):%b %d}")
    return labels


class DemoConnector(Connector):
    key = "demo"
    name = "Demo (sample data)"
    required = ()

    def fetch(self, period: Period) -> Section:
        flavor = str(self.options.get("flavor", "ga4"))
        builder = {
            "ga4": self._ga4,
            "ads": self._ads,
            "callrail": self._callrail,
            "hubspot": self._hubspot,
        }.get(flavor)
        if builder is None:
            raise ConnectorError(
                f"Unknown demo flavor {flavor!r}. "
                f"Use one of: ga4, ads, callrail, hubspot."
            )
        return builder(period)

    def _ga4(self, period: Period) -> Section:
        traffic = [820, 910, 1040, 990, 1180, 1320, 1210, 1450, 1390, 1600, 1720, 1680]
        conv = [12, 15, 14, 18, 22, 19, 24, 27, 25, 31, 34, 33]
        return Section(
            title="Website — Google Analytics 4",
            source="ga4",
            kpis=[
                Metric("Users", 14820, previous=12310, fmt="compact"),
                Metric("Sessions", 19240, previous=16880, fmt="compact"),
                Metric("Engagement rate", 61.4, previous=57.9, fmt="percent"),
                Metric(
                    "Avg. engagement time",
                    142,
                    previous=128,
                    fmt="duration",
                ),
            ],
            charts=[
                Series("Sessions over time", _daily_labels(period, traffic), traffic),
                Series(
                    "Conversions over time",
                    _daily_labels(period, conv),
                    conv,
                    kind="bar",
                ),
            ],
            tables=[
                Table(
                    columns=["Top landing page", "Sessions", "Conv. rate"],
                    rows=[
                        ["/", "6,420", "3.1%"],
                        ["/services", "3,180", "5.4%"],
                        ["/pricing", "2,240", "7.8%"],
                        ["/blog/seo-guide", "1,910", "1.2%"],
                        ["/contact", "1,020", "12.6%"],
                    ],
                    title="Top landing pages",
                )
            ],
            note="Traffic up 20% period-over-period, led by organic search to the "
            "SEO guide. Pricing page converts best — worth more internal links.",
        )

    def _ads(self, period: Period) -> Section:
        spend = [180, 195, 210, 205, 240, 260, 255, 280, 275, 300, 310, 305]
        return Section(
            title="Paid Media — Google Ads",
            source="google_ads",
            kpis=[
                Metric("Ad spend", 3120, previous=2890, fmt="currency",
                       higher_is_better=False),
                Metric("Clicks", 4210, previous=3760, fmt="compact"),
                Metric("Conversions", 186, previous=152, fmt="number"),
                Metric("Cost / conversion", 16.77, previous=19.01, fmt="currency",
                       higher_is_better=False),
            ],
            charts=[
                Series("Daily spend ($)", _daily_labels(period, spend), spend, kind="bar"),
            ],
            tables=[
                Table(
                    columns=["Campaign", "Spend", "Conv.", "CPA"],
                    rows=[
                        ["Brand — Search", "$640", "58", "$11.03"],
                        ["Services — Search", "$1,180", "72", "$16.39"],
                        ["Remarketing", "$520", "34", "$15.29"],
                        ["Performance Max", "$780", "22", "$35.45"],
                    ],
                    title="Campaign performance",
                )
            ],
            note="Cost per conversion improved 12% after pausing two "
            "underperforming Performance Max asset groups.",
        )

    def _callrail(self, period: Period) -> Section:
        calls = [6, 8, 5, 9, 11, 7, 12, 10, 14, 13, 16, 15]
        return Section(
            title="Phone Leads — CallRail",
            source="callrail",
            kpis=[
                Metric("Total calls", 342, previous=298, fmt="number"),
                Metric("First-time callers", 214, previous=181, fmt="number"),
                Metric("Qualified leads", 128, previous=104, fmt="number"),
                Metric("Avg. call duration", 214, previous=196, fmt="duration"),
            ],
            charts=[
                Series("Calls per day", _daily_labels(period, calls), calls, kind="bar"),
            ],
            tables=[
                Table(
                    columns=["Source", "Calls", "Qualified"],
                    rows=[
                        ["Google Organic", "142", "58"],
                        ["Google Ads", "96", "44"],
                        ["Direct", "58", "16"],
                        ["Referral", "46", "10"],
                    ],
                    title="Calls by source",
                )
            ],
            note="Call volume up 15%. Organic search remains the top driver of "
            "qualified phone leads.",
        )

    def _hubspot(self, period: Period) -> Section:
        deals = [2, 3, 1, 4, 3, 5, 4, 6, 5, 7, 6, 8]
        return Section(
            title="Pipeline — HubSpot CRM",
            source="hubspot",
            kpis=[
                Metric("New contacts", 486, previous=402, fmt="number"),
                Metric("MQLs", 174, previous=141, fmt="number"),
                Metric("Deals won", 54, previous=41, fmt="number"),
                Metric("Revenue won", 128400, previous=98200, fmt="currency"),
            ],
            charts=[
                Series("Deals won per day", _daily_labels(period, deals), deals, kind="bar"),
            ],
            tables=[
                Table(
                    columns=["Deal stage", "Deals", "Value"],
                    rows=[
                        ["Appointment scheduled", "62", "$186,000"],
                        ["Qualified to buy", "38", "$142,500"],
                        ["Proposal sent", "21", "$98,700"],
                        ["Closed won", "54", "$128,400"],
                    ],
                    title="Pipeline by stage",
                )
            ],
            note="Win rate climbing as MQL quality improves — 31% more revenue "
            "closed than the prior period.",
        )

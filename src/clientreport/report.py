"""Orchestration: turn a config into a finished Report.

`build_report` is the one function most integrations call. It loads the config,
runs each configured connector, fills in previous-period comparisons, and
returns a `Report` ready for `render_html`.
"""

from __future__ import annotations

from datetime import date, datetime

from .config import ReportConfig, load_config
from .connectors import ConnectorError, DictSource, get_connector
from .model import Period, Report, Section


def build_report(config_path, today: date | None = None) -> Report:
    """Build a report from a TOML config file path."""
    cfg = load_config(config_path, today=today)
    return _assemble(cfg)


def build_report_from_config(cfg: ReportConfig) -> Report:
    """Build a report from an already-parsed config (used by tests)."""
    return _assemble(cfg)


def _assemble(cfg: ReportConfig) -> Report:
    sections: list[Section] = []
    errors: list[str] = []
    for source in cfg.sources:
        connector = get_connector(source.type, source)
        try:
            sections.append(connector.fetch(cfg.period))
        except ConnectorError as exc:
            # One broken source shouldn't sink the whole report; surface it as a
            # visible note and keep going.
            errors.append(f"{source.type}: {exc}")

    if not sections and errors:
        raise ConnectorError(
            "Every data source failed:\n  - " + "\n  - ".join(errors)
        )

    report = Report(
        client=cfg.client,
        period=cfg.period,
        sections=sections,
        agency=cfg.agency,
        brand_color=cfg.brand_color,
        logo=cfg.logo,
        footer=cfg.footer,
        generated_at=_now(),
    )
    if errors:
        report.sections.append(
            Section(
                title="Notes",
                source="clientreport",
                note="Some sources could not be loaded: " + "; ".join(errors),
            )
        )
    return report


def build_demo_report(today: date | None = None) -> Report:
    """A full four-section sample report — the engine behind `clientreport demo`.

    Runs the real pipeline against the demo connector so the demo exercises the
    exact code path a live report would.
    """
    period = Period.preset("last_30_days", today=today)
    flavors = [
        ("ga4", "Website — Google Analytics 4"),
        ("google_ads", "Paid Media — Google Ads"),
        ("hubspot", "Pipeline — HubSpot CRM"),
        ("callrail", "Phone Leads — CallRail"),
    ]
    demo_flavor = {"ga4": "ga4", "google_ads": "ads", "hubspot": "hubspot", "callrail": "callrail"}

    sections: list[Section] = []
    for source_type, _ in flavors:
        connector = get_connector(
            "demo", DictSource({"flavor": demo_flavor[source_type]})
        )
        sections.append(connector.fetch(period))

    return Report(
        client="Acme Home Services",
        period=period,
        sections=sections,
        agency="Bright Digital",
        brand_color="#4f46e5",
        footer="Confidential — prepared for Acme Home Services",
        generated_at=_now(),
    )


def _now() -> str:
    return f"{datetime.now():%b %d, %Y}"

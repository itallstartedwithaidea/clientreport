"""Connector registry.

Register a class here and it becomes usable as `type = "<key>"` in any config,
listed by `clientreport connectors`, and part of the reporting pipeline — no
other wiring required.
"""

from __future__ import annotations

from .base import Connector, ConnectorError, DictSource, SourceLike
from .callrail import CallRailConnector
from .csv_source import CSVConnector
from .demo import DemoConnector
from .ga4 import GA4Connector
from .google_ads import GoogleAdsConnector
from .gsc import GSCConnector
from .hubspot import HubSpotConnector
from .meta_ads import MetaAdsConnector

_REGISTRY: dict[str, type[Connector]] = {
    c.key: c
    for c in (
        DemoConnector,
        GA4Connector,
        GoogleAdsConnector,
        GSCConnector,
        MetaAdsConnector,
        HubSpotConnector,
        CallRailConnector,
        CSVConnector,
    )
}


def get_connector(source_type: str, options: SourceLike) -> Connector:
    """Instantiate the connector registered under `source_type`."""
    cls = _REGISTRY.get(source_type)
    if cls is None:
        available = ", ".join(sorted(_REGISTRY))
        raise ConnectorError(
            f"Unknown source type {source_type!r}. Available: {available}."
        )
    return cls(options)


def available_connectors() -> list[type[Connector]]:
    """All registered connector classes, for `clientreport connectors`."""
    return list(_REGISTRY.values())


__all__ = [
    "Connector",
    "ConnectorError",
    "DictSource",
    "SourceLike",
    "get_connector",
    "available_connectors",
]

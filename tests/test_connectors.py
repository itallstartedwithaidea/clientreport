from datetime import date

import pytest

from clientreport.connectors import (
    ConnectorError,
    DictSource,
    available_connectors,
    get_connector,
)
from clientreport.model import Period


@pytest.fixture
def period():
    return Period.preset("last_30_days", today=date(2026, 2, 1))


def test_registry_has_expected_connectors():
    keys = {c.key for c in available_connectors()}
    assert {
        "demo",
        "ga4",
        "google_ads",
        "gsc",
        "meta_ads",
        "hubspot",
        "callrail",
        "csv",
    } <= keys


def test_unknown_connector_raises():
    with pytest.raises(ConnectorError):
        get_connector("myspace", DictSource({}))


@pytest.mark.parametrize("flavor", ["ga4", "ads", "hubspot", "callrail"])
def test_demo_connector_all_flavors(period, flavor):
    section = get_connector("demo", DictSource({"flavor": flavor})).fetch(period)
    assert section.kpis, "every demo flavor should produce KPIs"
    assert all(m.label for m in section.kpis)


def test_demo_unknown_flavor_raises(period):
    with pytest.raises(ConnectorError):
        get_connector("demo", DictSource({"flavor": "tiktok"})).fetch(period)


def test_live_connectors_require_config(period):
    # No credentials → a friendly ConnectorError, never a raw traceback.
    for key in ("ga4", "google_ads", "gsc", "meta_ads", "hubspot", "callrail"):
        with pytest.raises(ConnectorError):
            get_connector(key, DictSource({})).fetch(period)


def test_csv_connector_reads_file(tmp_path, period):
    csv = tmp_path / "subs.csv"
    csv.write_text("date,subscribers,opens\nJan 01,120,45\nJan 02,138,52\n")
    section = get_connector("csv", DictSource({"path": str(csv)})).fetch(period)
    labels = {m.label for m in section.kpis}
    assert labels == {"subscribers", "opens"}
    subs = next(m for m in section.kpis if m.label == "subscribers")
    assert subs.value == 258  # 120 + 138


def test_csv_missing_file_raises(period):
    with pytest.raises(ConnectorError):
        get_connector("csv", DictSource({"path": "nope.csv"})).fetch(period)

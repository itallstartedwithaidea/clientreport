from datetime import date

import pytest

from clientreport.config import ConfigError, load_config, parse_config, resolve_secret


def test_parse_minimal_config():
    cfg = parse_config(
        {
            "client": {"name": "Acme", "period": "last_7_days"},
            "agency": {"name": "Bright", "brand_color": "#111111"},
            "source": [{"type": "demo", "flavor": "ga4"}],
        },
        today=date(2026, 2, 1),
    )
    assert cfg.client == "Acme"
    assert cfg.agency == "Bright"
    assert cfg.brand_color == "#111111"
    assert cfg.period.days == 7
    assert cfg.sources[0].type == "demo"
    assert cfg.sources[0].get("flavor") == "ga4"


def test_missing_client_raises():
    with pytest.raises(ConfigError):
        parse_config({"source": [{"type": "demo"}]})


def test_no_sources_raises():
    with pytest.raises(ConfigError):
        parse_config({"client": {"name": "Acme"}})


def test_source_without_type_raises():
    with pytest.raises(ConfigError):
        parse_config({"client": {"name": "A"}, "source": [{"flavor": "ga4"}]})


def test_custom_dates():
    cfg = parse_config(
        {
            "client": {"name": "A", "start": "2026-01-01", "end": "2026-01-31"},
            "source": [{"type": "demo"}],
        }
    )
    assert cfg.period.start == date(2026, 1, 1)
    assert cfg.period.end == date(2026, 1, 31)


def test_env_secret_resolution(monkeypatch):
    monkeypatch.setenv("MY_TOKEN", "secret123")
    assert resolve_secret("env:MY_TOKEN") == "secret123"
    assert resolve_secret("plain") == "plain"


def test_missing_env_secret_raises(monkeypatch):
    monkeypatch.delenv("NOPE", raising=False)
    with pytest.raises(ConfigError):
        resolve_secret("env:NOPE")


def test_load_missing_file():
    with pytest.raises(ConfigError):
        load_config("does/not/exist.toml")

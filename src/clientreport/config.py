"""Load and validate a client report config (TOML).

A config is intentionally small and readable — the sort of thing an account
manager can edit without being a developer. Example:

    [client]
    name = "Acme Co"
    period = "last_30_days"

    [agency]
    name = "Bright Digital"
    brand_color = "#4f46e5"

    [[source]]
    type = "ga4"
    property_id = "123456789"
    credentials = "env:GA4_CREDENTIALS"

Secrets are never written inline. Any value of the form "env:NAME" is resolved
from the environment at run time, so configs are safe to commit.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .model import Period


class ConfigError(ValueError):
    """Raised when a config file is missing required fields or malformed."""


@dataclass
class SourceConfig:
    type: str
    options: dict[str, object] = field(default_factory=dict)

    def get(self, key: str, default: object = None) -> object:
        return resolve_secret(self.options.get(key, default))


@dataclass
class ReportConfig:
    client: str
    period: Period
    sources: list[SourceConfig]
    agency: str = ""
    brand_color: str = "#4f46e5"
    logo: str = ""
    footer: str = ""
    path: Path | None = None


def resolve_secret(value: object) -> object:
    """Resolve 'env:NAME' references against the environment.

    A missing variable raises, so you never silently ship a report built from
    blank credentials.
    """
    if isinstance(value, str) and value.startswith("env:"):
        name = value[4:]
        if name not in os.environ:
            raise ConfigError(
                f"Config references environment variable {name!r} but it is not "
                f"set. Export it before running, e.g. `export {name}=...`."
            )
        return os.environ[name]
    return value


def _build_period(client: dict, today: date | None = None) -> Period:
    start = client.get("start")
    end = client.get("end")
    if start or end:
        if not (start and end):
            raise ConfigError("Both 'start' and 'end' must be set for a custom period.")
        return Period.between(_as_date(start), _as_date(end), client.get("period_label"))
    preset = client.get("period", "last_30_days")
    if not isinstance(preset, str):
        raise ConfigError("'period' must be a preset name like 'last_30_days'.")
    return Period.preset(preset, today=today)


def _as_date(value: object) -> date:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise ConfigError(f"Expected a date (YYYY-MM-DD), got {value!r}.")


def load_config(path: str | Path, today: date | None = None) -> ReportConfig:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path} is not valid TOML: {exc}") from exc

    return parse_config(data, today=today, path=path)


def parse_config(
    data: dict, today: date | None = None, path: Path | None = None
) -> ReportConfig:
    client = data.get("client")
    if not isinstance(client, dict) or "name" not in client:
        raise ConfigError("Config must define a [client] table with a 'name'.")

    agency = data.get("agency", {})
    if not isinstance(agency, dict):
        raise ConfigError("[agency] must be a table.")

    raw_sources = data.get("source", [])
    if isinstance(raw_sources, dict):  # tolerate a single [source] table
        raw_sources = [raw_sources]
    if not raw_sources:
        raise ConfigError(
            "Config has no data sources. Add at least one [[source]] block "
            "(run `clientreport connectors` to see the options)."
        )

    sources = []
    for i, raw in enumerate(raw_sources):
        if not isinstance(raw, dict) or "type" not in raw:
            raise ConfigError(f"[[source]] #{i + 1} is missing a 'type' field.")
        options = {k: v for k, v in raw.items() if k != "type"}
        sources.append(SourceConfig(type=str(raw["type"]), options=options))

    return ReportConfig(
        client=str(client["name"]),
        period=_build_period(client, today=today),
        sources=sources,
        agency=str(agency.get("name", "")),
        brand_color=str(agency.get("brand_color", "#4f46e5")),
        logo=str(agency.get("logo", client.get("logo", ""))),
        footer=str(agency.get("footer", "")),
        path=path,
    )

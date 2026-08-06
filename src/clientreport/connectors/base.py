"""Connector contract and a small stdlib HTTP helper.

A connector turns a data source's API into one `Section` of the report. Adding
support for a new tool means writing one class — the model and renderer never
change. Connectors use only the standard library so the package stays
dependency-free.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from abc import ABC, abstractmethod

from ..model import Period, Section


class ConnectorError(RuntimeError):
    """Raised when a connector cannot produce its section (missing config,
    auth failure, API error). The CLI turns this into a friendly message."""


class Connector(ABC):
    #: short id used as `type = "..."` in config and in the registry
    key: str = ""
    #: human-friendly name shown by `clientreport connectors`
    name: str = ""
    #: config keys the connector needs (for validation + docs)
    required: tuple[str, ...] = ()

    def __init__(self, options: "SourceLike"):
        self.options = options

    @abstractmethod
    def fetch(self, period: Period) -> Section:
        """Pull data for `period` and return one report section."""

    def _require(self, *keys: str) -> None:
        missing = [k for k in keys if not self.options.get(k)]
        if missing:
            raise ConnectorError(
                f"{self.name}: missing required config: {', '.join(missing)}. "
                f"Add {'them' if len(missing) > 1 else 'it'} to the [[source]] block."
            )


class SourceLike:
    """Minimal duck-typed view of a source's options.

    `config.SourceConfig` already satisfies this; tests can pass a plain dict
    wrapped in `DictSource`.
    """

    def get(self, key: str, default: object = None) -> object:  # pragma: no cover
        raise NotImplementedError


class DictSource(SourceLike):
    """Wrap a plain dict as a source (handy for tests and the demo)."""

    def __init__(self, data: dict):
        self._data = data

    def get(self, key: str, default: object = None) -> object:
        return self._data.get(key, default)


def http_get_json(
    url: str,
    params: dict | None = None,
    headers: dict | None = None,
    timeout: float = 30.0,
) -> dict:
    """GET a URL and parse JSON, using only the standard library."""
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    return _request(url, data=None, headers=headers, method="GET", timeout=timeout)


def http_post_json(
    url: str,
    body: dict,
    headers: dict | None = None,
    timeout: float = 30.0,
) -> dict:
    """POST a JSON body and parse the JSON response."""
    payload = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", **(headers or {})}
    return _request(url, data=payload, headers=headers, method="POST", timeout=timeout)


def _request(
    url: str, data: bytes | None, headers: dict | None, method: str, timeout: float
) -> dict:
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", "clientreport/0.1 (+https://github.com/nawazxz/clientreport)")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise ConnectorError(f"HTTP {exc.code} from {url}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise ConnectorError(f"Could not reach {url}: {exc.reason}") from exc
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConnectorError(f"Non-JSON response from {url}: {exc}") from exc

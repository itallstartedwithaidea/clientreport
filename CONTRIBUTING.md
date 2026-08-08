# Contributing to clientreport

Thanks for helping out! The most valuable contribution is usually a **new
connector** — every marketing tool someone wires up makes the project more
useful to the next agency.

## Development setup

```bash
git clone https://github.com/nawazxz/clientreport
cd clientreport
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The package targets **Python 3.11+** and has **zero runtime dependencies** —
please keep it that way. Reports render with the standard library alone; API
connectors use `urllib` (see `connectors/base.py`). If you think you need a
third-party package, open an issue first so we can talk it through.

## Adding a connector

A connector is one small class that returns a single report `Section`. The full
walkthrough (with a copy-paste example) lives in
[docs/connectors.md](docs/connectors.md#writing-a-connector). In short:

1. Add `src/clientreport/connectors/<name>.py` subclassing `Connector`.
2. Register it in `src/clientreport/connectors/__init__.py`.
3. Add a test that it fails gracefully without credentials (see
   `tests/test_connectors.py`).
4. Add a row to the connectors table in the README and a section in the docs.

## Pull request checklist

- [ ] `pytest` passes locally.
- [ ] New behaviour has a test.
- [ ] Public functions have a short docstring explaining *why*, not just *what*.
- [ ] No new runtime dependencies.
- [ ] Docs/README updated if behaviour or config changed.

## Commit style

Conventional-commit prefixes keep the history readable:
`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`, `refactor:`.

## Reporting bugs & ideas

Use the issue templates — a small repro (a redacted config + the error) makes
bugs much faster to fix.

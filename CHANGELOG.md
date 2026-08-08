# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/), and this project adheres to
[Semantic Versioning](https://semver.org/).

## [0.1.0] — 2026-08-08

Initial release.

### Added
- Config-driven client reports from a single TOML file.
- Connectors: `ga4`, `google_ads`, `meta_ads`, `hubspot`, `callrail`, `csv`,
  and `demo` (sample data).
- Self-contained, branded, print-ready HTML output with hand-rolled inline SVG
  charts — zero runtime dependencies.
- CLI: `demo`, `init`, `run`, `connectors`.
- Optional PDF export via Playwright (`clientreport[pdf]`).
- `env:NAME` secret references so configs are safe to commit.
- Period presets and custom date ranges with automatic previous-period deltas.

<div align="center">

# clientreport

**Open-source, self-hosted client reporting for marketing agencies.**

One config file → a branded, print-ready report pulling from the tools you already use:
Google Analytics 4 · Google Ads · Meta Ads · HubSpot · CallRail · any CSV.

A free, own-your-data alternative to AgencyAnalytics, DashThis and Whatagraph.

[![CI](https://github.com/nawazxz/clientreport/actions/workflows/ci.yml/badge.svg)](https://github.com/nawazxz/clientreport/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/badge/pip-clientreport-4f46e5)](https://pypi.org/project/clientreport/)
[![Python](https://img.shields.io/badge/python-3.11%2B-4f46e5)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies](https://img.shields.io/badge/runtime%20deps-0-brightgreen)](pyproject.toml)

</div>

---

## Why

Agencies burn hours every month copy-pasting numbers from six dashboards into a
slide deck, or pay **$200–$600/month** for a SaaS reporting tool that holds your
clients' data hostage. `clientreport` does the boring part for you and keeps
everything on your own machine:

- 📊 **One command, one file.** Define a client in a tiny TOML file, get a
  polished HTML report you can email or print to PDF.
- 🔌 **The connectors agencies actually use.** GA4, Google Ads, Meta Ads,
  HubSpot, CallRail, and a universal CSV escape hatch.
- 🎨 **White-label by default.** Your brand colour, your logo, your footer. No
  "Powered by" you have to pay to remove.
- 🔒 **Self-hosted. Zero data leaves your box.** No account, no vendor, no
  per-client pricing.
- 🪶 **Zero runtime dependencies.** Pure standard library. Charts are
  hand-rolled inline SVG, so a report is a single portable HTML file.

## See it in 10 seconds

```bash
pip install clientreport
clientreport demo
```

That builds a complete four-section sample report (GA4 + Google Ads + HubSpot +
CallRail) and opens it in your browser — **no API keys, no config**.

<div align="center">
<img src="docs/demo-report.png" alt="Sample clientreport output" width="720">
<br><em>Run <code>clientreport demo</code> to generate this yourself, or open
<a href="examples/demo-report.html">examples/demo-report.html</a>.</em>
</div>

## Real reports in three steps

```bash
# 1. Scaffold a client config
clientreport init acme

# 2. Add your credentials to the environment (never in the file)
export GA4_ACCESS_TOKEN=ya29....
export HUBSPOT_TOKEN=pat-na1-....

# 3. Build it
clientreport run acme.toml --open
```

A config is small enough for an account manager to edit:

```toml
[client]
name = "Acme Home Services"
period = "last_30_days"        # or explicit start/end dates
logo = "https://acme.com/logo.png"

[agency]
name = "Bright Digital"
brand_color = "#4f46e5"
footer = "Confidential — prepared for Acme Home Services"

[[source]]
type = "ga4"
property_id = "123456789"
access_token = "env:GA4_ACCESS_TOKEN"   # resolved from the environment

[[source]]
type = "hubspot"
token = "env:HUBSPOT_TOKEN"

[[source]]
type = "callrail"
account_id = "ACCxxxxxxxx"
api_key = "env:CALLRAIL_KEY"
```

Secrets are written as `env:NAME` references, so **configs are safe to commit**.

## Connectors

| `type`        | Source              | Required config                                  |
|---------------|---------------------|--------------------------------------------------|
| `ga4`         | Google Analytics 4  | `property_id`, `access_token`                     |
| `gsc`         | Google Search Console | `site_url`, `access_token`                      |
| `google_ads`  | Google Ads          | `customer_id`, `developer_token`, `access_token`  |
| `meta_ads`    | Meta (FB/IG) Ads    | `account_id`, `access_token`                      |
| `hubspot`     | HubSpot CRM         | `token`                                           |
| `callrail`    | CallRail            | `account_id`, `api_key`                           |
| `csv`         | Any CSV file        | `path`                                            |
| `demo`        | Sample data         | —                                                 |

Run `clientreport connectors` to see this list any time. Full auth walkthroughs
are in [docs/connectors.md](docs/connectors.md).

## Use it as a library

```python
from clientreport import build_report, render_html

report = build_report("clients/acme.toml")
html = render_html(report)
open("acme.html", "w").write(html)
```

## Export to PDF

HTML prints beautifully as-is (`Cmd/Ctrl-P → Save as PDF`). For automated PDFs:

```bash
pip install "clientreport[pdf]" && playwright install chromium
clientreport run acme.toml --pdf
```

## Roadmap

- [ ] Scheduled runs + email delivery (`clientreport schedule`)
- [ ] More connectors: LinkedIn Ads, Mailchimp, Shopify
- [ ] Multi-client batch mode (`clientreport run clients/*.toml`)
- [ ] Custom section ordering and commentary blocks
- [ ] Themeable report templates

Connector contributions are very welcome — see
[docs/connectors.md](docs/connectors.md#writing-a-connector). Adding a source is
one small class.

## Contributing

New connectors are the most valuable contribution — see
[CONTRIBUTING.md](CONTRIBUTING.md) and
[docs/connectors.md](docs/connectors.md#writing-a-connector).

```bash
git clone https://github.com/nawazxz/clientreport
cd clientreport
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## License

MIT — do whatever you want, including commercial agency use.

# Connectors

Every data source is a small connector class that returns one report `Section`.
This doc covers how to authenticate each built-in connector and how to write
your own.

Secrets should always be passed as `env:NAME` references in the config so the
config file itself stays safe to commit.

---

## Google Analytics 4 (`ga4`)

The GA4 Data API uses an OAuth2 bearer token. `clientreport` stays
dependency-free by letting you mint that token however you like and pass it in.

**Quickest token (for testing):**

```bash
gcloud auth application-default login \
  --scopes=https://www.googleapis.com/auth/analytics.readonly
export GA4_ACCESS_TOKEN=$(gcloud auth application-default print-access-token)
```

For production, mint a short-lived token from a **service account** that has
been granted Viewer access to the GA4 property.

```toml
[[source]]
type = "ga4"
property_id = "123456789"          # Admin → Property Settings
access_token = "env:GA4_ACCESS_TOKEN"
```

## Google Search Console (`gsc`)

Organic search performance (clicks, impressions, CTR, average position, top
queries). Uses the same OAuth2 bearer token style as GA4, with the
`webmasters.readonly` scope. `site_url` must match a verified property exactly —
either a URL-prefix property (`https://acme.com/`) or a domain property
(`sc-domain:acme.com`).

```toml
[[source]]
type = "gsc"
site_url = "https://acme.com/"
access_token = "env:GSC_ACCESS_TOKEN"
```

## Google Ads (`google_ads`)

Needs three things: an OAuth2 access token, a developer token, and the customer
id (digits only). If the account sits under a manager (MCC) account, also set
`login_customer_id`.

```toml
[[source]]
type = "google_ads"
customer_id = "1234567890"
developer_token = "env:GADS_DEV_TOKEN"
access_token = "env:GADS_ACCESS_TOKEN"
login_customer_id = "0987654321"   # optional
```

## Meta Ads (`meta_ads`)

A long-lived user or system-user token with the `ads_read` permission, plus the
ad account id including its `act_` prefix.

```toml
[[source]]
type = "meta_ads"
account_id = "act_1234567890"
access_token = "env:META_TOKEN"
api_version = "v21.0"              # optional
```

## HubSpot (`hubspot`)

Create a **Private App** (Settings → Integrations → Private Apps) with the
`crm.objects.contacts.read` and `crm.objects.deals.read` scopes, then copy its
access token.

```toml
[[source]]
type = "hubspot"
token = "env:HUBSPOT_TOKEN"
```

## CallRail (`callrail`)

An API v3 key and your account id.

```toml
[[source]]
type = "callrail"
account_id = "ACCxxxxxxxx"
api_key = "env:CALLRAIL_KEY"
```

## CSV (`csv`)

The universal escape hatch. First column is the category (usually a date); every
other numeric column becomes a KPI total and a chart.

```toml
[[source]]
type = "csv"
title = "Newsletter"
path = "data/newsletter.csv"
chart = "line"          # or "bar"
```

---

## Writing a connector

A connector is one class. Subclass `Connector`, declare its `key`/`name`/
`required` config, and implement `fetch(period) -> Section`.

```python
from clientreport.model import Metric, Period, Section
from clientreport.connectors.base import Connector, http_get_json

class MailchimpConnector(Connector):
    key = "mailchimp"
    name = "Mailchimp"
    required = ("api_key", "list_id")

    def fetch(self, period: Period) -> Section:
        self._require("api_key", "list_id")
        data = http_get_json(
            "https://usX.api.mailchimp.com/3.0/reports",
            headers={"Authorization": f"Bearer {self.options.get('api_key')}"},
        )
        return Section(
            title="Email — Mailchimp",
            source="mailchimp",
            kpis=[Metric("Opens", data["opens"], fmt="number")],
        )
```

Register it in `src/clientreport/connectors/__init__.py` and it's immediately
usable as `type = "mailchimp"`, listed by `clientreport connectors`, and covered
by the pipeline. Open a PR — new connectors are the most valuable contribution.

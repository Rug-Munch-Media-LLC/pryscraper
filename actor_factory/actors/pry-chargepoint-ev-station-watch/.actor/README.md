# Pry ChargePoint EV Station Watch

Monitor EV charging station status - availability, pricing and outages - across ChargePoint, PlugShare-style public pages. Station status snapshots pulled per venue for fleet ops and charging analytics.

> Need **chargepoint ev station watch data** without infrastructure headaches? This actor scrapes, monitors and exports it on Apify's managed runtime - pay per result, no subscription.

This actor runs on the engine: a **12-tier adaptive anti-bot ladder** (Cloudflare, DataDome, Akamai) with per-domain memory, block-signal detection and circuit breakers. Cheaper tiers are tried first; escalation happens only when a target actually fights back.

## What it does

ChargePoint EV Station Watch delivers fresh chargepoint ev station watch as clean, structured data you can actually use - no infrastructure to run, no proxies to manage, no parsers to maintain. Point it at your targets, and every result lands in the dataset with a per-URL status so downstream jobs can trust what they consume. You pay only for successfully processed items.

## What can this Actor do?

- Process **3 configured input groups** - URLs in, structured results out
- **Adaptive bypass**: TLS fingerprinting, FlareSolverr, Camoufox, Playwright, Googlebot emulation, Tor, premium proxies, archives
- **Transparent billing**: pay-per-event, charged per processed item
- **Platform perks**: scheduling, API access, proxy rotation, monitoring and webhooks come free with Apify

## Use Cases

- **Continuous monitoring** - schedule the actor to pull fresh chargepoint ev station watch data on the cadence you need (hourly, daily, weekly) and alert via webhooks when anything changes
- **Market & competitive research** - bulk-collect chargepoint ev station watch records into one dataset to benchmark competitors, prices and trends over time
- **AI & analytics pipelines** - export clean, structured station status pulled results to JSON/CSV/Excel, or feed them straight into LLM/RAG workflows, BI dashboards or a warehouse via the Apify API
## Tutorial

1. Add the page(s) or feed(s) to watch in `urls`.
2. Run once - that first run captures the **baseline** fingerprint.
3. Schedule runs (hourly/daily both work). Changed pages land in the dataset with a similarity detail; unchanged ones stay quiet.
4. Want an audit trail instead? Flip on `include_unchanged` and every capture is kept.

## Pricing

### How much will it cost to scrape with this Actor?

Billing is **pay-per-event**: you are charged `$0.0050` per `station-status-pulled` (one charging station status pulled with availability.) - that is **$5.00 per 1,000 items**, with no subscription and no minimum.

Example: 100 items at 1024 MB costs roughly **$0.50** in event charges (platform compute adds about $0.0667). The synthetic `apify-actor-start` event covers startup compute. Your spending limit is always respected - the run stops gracefully at the cap.

### Events

| Event | Title | Price | Description |
|---|---|---|---|
| `station-status-pulled` | Station status pulled | $0.0050 | One charging station status pulled with availability. |

## Pricing transparency

What you pay for, in plain terms:

- `station-status-pulled` - $0.0050 each: One charging station status pulled with availability.

- **Per item** - every item the run writes to the dataset is charged `station-status-pulled` once, whether its `status` is `ok` or `error` - work the run attempted is billed, failures included.
- **Startup** - the synthetic `apify-actor-start` event covers run startup compute; it is the only charge that fires before any item is processed.
- **Caps** - the `max_items` input and your Apify spending limit both stop the run before further charges accrue.
- **No surprise fees** - no subscription, no minimum and no per-run platform markup beyond Apify's own compute pricing.

## Input reference

| Field | Type | Required | Description |
|---|---|---|---|
| `change_threshold` | integer | no | SimHash bit distance above this counts as changed (0 = any difference, 3 default, 10+ only major rewrites). |
| `urls` | array | yes | One or more https:// URLs to process. |
| `include_pricing` | boolean | no | Capture per-kWh pricing when published on the page. |

## Output reference

Each dataset item looks like this:

```json
{
  "url": "https://www.chargepoint.com",
  "status": "ok",
  "method": "direct",
  "scraped_at": "2026-01-01T00:00:00+00:00",
  "monitor": {
    "fingerprint": "1100011010110100",
    "changed": true,
    "detail": "simhash distance 9 (threshold 3)"
  }
}
```

### Dataset fields

- `url` - the source URL that produced this item
- `status` - `ok`, `skipped` or `error`, so downstream jobs can filter reliably
- `method` - which tier of the fallback chain succeeded (transparency into how the data was fetched)
- `scraped_at` - ISO-8601 UTC timestamp for time-series use
- `data` / `content` - the extracted payload (structured records or clean markdown, depending on the actor)

Items with `status: "error"` include an `error` reason - invalid targets are billed transparently and never silently dropped.

## How can I use this data?

- **Market research** - track station status pulled trends across competitors
- **Alerting** - pair with Apify schedules + webhooks for real-time notifications
- **AI pipelines** - dataset exports feed directly into LLM/RAG workflows
- **Reporting** - export to JSON/CSV/Excel or consume via the Apify API in your own tools

## More actors

This actor is part of the [actor family](https://apify.com/rugmunchmedia) - 50+ scrapers, crawlers and monitors covering SERP, maps leads, LLM corpora, compliance monitoring and dark-web sources. Same engine, same reliability, one subscription-free billing model.

## How to use this Actor

Run it from the Apify API with a single curl call. Replace $APIFY_TOKEN with your Apify API token:

```bash
curl -X POST https://api.apify.com/v2/acts/rugmunchmedia~chargepoint-ev-station-watch/runs \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://www.chargepoint.com"]}'
```

The response carries the run id and `defaultDatasetId`; fetch the results with `GET https://api.apify.com/v2/datasets/$DATASET_ID/items`. Run it from the Apify Console or the Store page instead if you prefer no code.

Integrations: Zapier, Make, n8n, Airbyte and webhooks are first-class on the Apify platform.

## Limitations

- The first run only establishes the baseline - differences appear from the second run onward
- Heavily JavaScript-rendered pages may need the browser tier, which is slower than plain HTTP fetches
- Cosmetic changes (ads, rotating banners) are filtered, but very noisy pages can still produce low-value diffs

## Troubleshooting

- **Empty dataset?** Check the run log - each URL is reported with `ok`, `skipped` or `error` and a reason; fix the flagged targets and re-run
- **Blocked or 403 responses?** The adaptive ladder escalates automatically; if a target still fails, lower `max_items` and retry later, or schedule runs further apart
- **Unexpected fields?** Compare your output against the example below - `data_path` (where present) controls which array is extracted
- **Run stopped early?** You hit the spending limit or `max_items` cap - raise the cap and resume; completed items are always flushed to the dataset

## Tips

- **Baseline first**: run once manually before scheduling - the first run only records the fingerprint, so scheduled diffs are meaningful from run two onward
- **Filter in the dataset**: enable `include_unchanged` only for audit trails; for alerting, keep it off and let webhooks fire on the changed items alone

## FAQ

**What exactly does Pry ChargePoint EV Station Watch deliver?** Monitor EV charging station status - availability, pricing and outages - across ChargePoint, PlugShare-style public pages. Station status snapshots pulled per venue for fleet ops and charging analytics. Results land in the dataset as structured items with transparent status reporting.

**Is this allowed?** We stick to publicly available data and documented sources, and we respect robots.txt, ToS and privacy law. The core even ships compliance tooling - consent handling, deletion, retention - for self-hosters.

**What happens when a site blocks the request?** That's what the adaptive ladder is for. Blocked responses escalate automatically - headers first, stealth browsers later - until something gets through or every tier reports failure honestly.

**How should I schedule this?** Hourly or daily schedules are the sweet spot. First run captures a baseline; after that you only hear about actual changes. Apify scheduling handles the rest.

**How does change detection work?** Each capture computes a stable content fingerprint; the next run compares against it and reports changed/unchanged with a similarity detail. The first run is always a baseline.

**Will I get an item every run even when nothing changed?** By default unchanged pages are suppressed so your dataset only holds signal. Set include_unchanged to keep every capture for audit trails.

**What does the **Change threshold** option do?** SimHash bit distance above this counts as changed (0 = any difference, 3 default, 10+ only major rewrites). Default: `3`.

**What does the **Include pricing** option do?** Capture per-kWh pricing when published on the page. Default: `True`.

## Support

Issues and feature requests: [repository](https://codeberg.org/RugMunchMedia/pryscraper). Questions or custom-actor requests: [support@pryscraper.com](mailto:support@pryscraper.com).

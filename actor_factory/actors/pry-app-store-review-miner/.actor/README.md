# Pry App Store Review Miner

Mine Apple App Store reviews and app metadata via Apple's public iTunes API - user sentiment, ratings and feature requests for competitor analysis, product research and support triage.

> Need **app store review miner data** without infrastructure headaches? This actor scrapes, monitors and exports it on Apify's managed runtime - pay per result, no subscription.

This actor runs on the engine: a **12-tier adaptive anti-bot ladder** (Cloudflare, DataDome, Akamai) with per-domain memory, block-signal detection and circuit breakers. Cheaper tiers are tried first; escalation happens only when a target actually fights back.

## What it does

App Store Review Miner delivers fresh app store review miner as clean, structured data you can actually use - no infrastructure to run, no proxies to manage, no parsers to maintain. Point it at your targets, and every result lands in the dataset with a per-URL status so downstream jobs can trust what they consume. You pay only for successfully processed items.

## What can this Actor do?

- Process **2 configured input groups** - URLs in, structured results out
- **Adaptive bypass**: TLS fingerprinting, FlareSolverr, Camoufox, Playwright, Googlebot emulation, Tor, premium proxies, archives
- **Transparent billing**: pay-per-event, charged per processed item
- **Platform perks**: scheduling, API access, proxy rotation, monitoring and webhooks come free with Apify

## Use Cases

- **Continuous monitoring** - schedule the actor to pull fresh app store review miner data on the cadence you need (hourly, daily, weekly) and alert via webhooks when anything changes
- **Market & competitive research** - bulk-collect app store review miner records into one dataset to benchmark competitors, prices and trends over time
- **AI & analytics pipelines** - export clean, structured review mined results to JSON/CSV/Excel, or feed them straight into LLM/RAG workflows, BI dashboards or a warehouse via the Apify API
## Tutorial

1. Paste the API endpoint(s) you want tracked into `urls` - the README's *Data source* section shows the exact URL pattern.
2. Set `data_path` if the array you want lives deeper in the payload (e.g. `data.items`).
3. Hit **Start** - JSON responses come back as clean dataset records; non-JSON replies are flagged, not buried.
4. Schedule it or wire a webhook - exports work as JSON/CSV/Excel or straight via API.

## Pricing

### How much will it cost to scrape with this Actor?

Billing is **pay-per-event**: you are charged `$0.0005` per `review-mined` (one review or metadata record extracted.) - that is **$0.50 per 1,000 items**, with no subscription and no minimum.

Example: 100 items at 512 MB costs roughly **$0.05** in event charges (platform compute adds about $0.0333). The synthetic `apify-actor-start` event covers startup compute. Your spending limit is always respected - the run stops gracefully at the cap.

### Events

| Event | Title | Price | Description |
|---|---|---|---|
| `review-mined` | Review mined | $0.0005 | One review or metadata record extracted. |

## Pricing transparency

What you pay for, in plain terms:

- `review-mined` - $0.0005 each: One review or metadata record extracted.

- **Per item** - every item the run writes to the dataset is charged `review-mined` once, whether its `status` is `ok` or `error` - work the run attempted is billed, failures included.
- **Startup** - the synthetic `apify-actor-start` event covers run startup compute; it is the only charge that fires before any item is processed.
- **Caps** - the `max_items` input and your Apify spending limit both stop the run before further charges accrue.
- **No surprise fees** - no subscription, no minimum and no per-run platform markup beyond Apify's own compute pricing.

## Input reference

| Field | Type | Required | Description |
|---|---|---|---|
| `urls` | array | yes | One or more https:// URLs to process. |
| `country_store` | string | no | ISO store code for reviews feed (e.g. us, gb, de). |

## Output reference

Each dataset item looks like this:

```json
{
  "url": "https://apps.apple.com",
  "status": "ok",
  "method": "direct",
  "scraped_at": "2026-01-01T00:00:00+00:00",
  "data": {
    "records": [
      {
        "id": "1234567",
        "title": "Exactly what I needed",
        "content": "Saved me hours every week.",
        "rating": 5
      }
    ],
    "count": 1,
    "total_in_response": 25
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

## Data source

This Actor reads **Apple iTunes Search/Lookup API + customer-reviews RSS** - a documented public API. No scraping fragility, no anti-bot lottery: the data you get is the data the source publishes.

**URL pattern** (paste your own targets):

```
https://itunes.apple.com/lookup?id=<APP_ID>&country=us
```

API reference: https://performance-partners.apple.com/search-api

## How can I use this data?

- **Market research** - track review mined trends across competitors
- **Alerting** - pair with Apify schedules + webhooks for real-time notifications
- **AI pipelines** - dataset exports feed directly into LLM/RAG workflows
- **Reporting** - export to JSON/CSV/Excel or consume via the Apify API in your own tools

## More actors

This actor is part of the [actor family](https://apify.com/rugmunchmedia) - 50+ scrapers, crawlers and monitors covering SERP, maps leads, LLM corpora, compliance monitoring and dark-web sources. Same engine, same reliability, one subscription-free billing model.

## How to use this Actor

Run it from the Apify API with a single curl call. Replace $APIFY_TOKEN with your Apify API token:

```bash
curl -X POST https://api.apify.com/v2/acts/rugmunchmedia~app-store-review-miner/runs \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://apps.apple.com"]}'
```

The response carries the run id and `defaultDatasetId`; fetch the results with `GET https://api.apify.com/v2/datasets/$DATASET_ID/items`. Run it from the Apify Console or the Store page instead if you prefer no code.

Integrations: Zapier, Make, n8n, Airbyte and webhooks are first-class on the Apify platform.

## Limitations

- Sources must return JSON (or JSON inside HTML) - binary or pure-HTML endpoints are reported as `skipped`, not guessed
- Free/public API tiers apply their own rate limits; very large batches may need scheduling across runs
- Authentication-protected endpoints need publicly reachable URLs - private dashboards are out of scope

## Troubleshooting

- **Empty dataset?** Check the run log - each URL is reported with `ok`, `skipped` or `error` and a reason; fix the flagged targets and re-run
- **Blocked or 403 responses?** The adaptive ladder escalates automatically; if a target still fails, lower `max_items` and retry later, or schedule runs further apart
- **Unexpected fields?** Compare your output against the example below - `data_path` (where present) controls which array is extracted
- **Run stopped early?** You hit the spending limit or `max_items` cap - raise the cap and resume; completed items are always flushed to the dataset

## Tips

- **Use `data_path`** to point at the exact array you want (e.g. `data.items`) - you get one clean record per element instead of one blob per response
- **Batch smart**: group endpoints that share rate limits into separate scheduled runs rather than one huge batch

## FAQ

**What exactly does Pry App Store Review Miner deliver?** Mine Apple App Store reviews and app metadata via Apple's public iTunes API - user sentiment, ratings and feature requests for competitor analysis, product research and support triage. Results land in the dataset as structured items with transparent status reporting.

**Is this allowed?** We stick to publicly available data and documented sources, and we respect robots.txt, ToS and privacy law. The core even ships compliance tooling - consent handling, deletion, retention - for self-hosters.

**Can I run this on a schedule?** Absolutely - scheduling, API access and webhooks are first-class Apify features. Set it once and the dataset keeps itself fresh.

**How reliable is this data source?** This Actor reads a documented public API or feed - the same data you would get querying it yourself, without scraping fragility. No anti-bot lottery, no silent breakage.

**The response is not JSON - what happened?** Items arrive with status 'skipped' and the parse error in the error field, so you can see exactly which URLs need attention instead of guessing from empty results.

**What does the **App Store country** option do?** ISO store code for reviews feed (e.g. us, gb, de). Default: `us`.

## Support

Issues and feature requests: [repository](https://codeberg.org/RugMunchMedia/pryscraper). Questions or custom-actor requests: [support@pryscraper.com](mailto:support@pryscraper.com).

# Pry SEO Site Auditor

Full-site SEO audit behind anti-bot walls: crawls every page and reports titles, meta descriptions, heading structure, canonical tags, response codes and content freshness signals in one structured dataset.

> Need **seo site auditor data** without infrastructure headaches? This actor scrapes, monitors and exports it on Apify's managed runtime - pay per result, no subscription.

This actor runs on the engine: a **12-tier adaptive anti-bot ladder** (Cloudflare, DataDome, Akamai) with per-domain memory, block-signal detection and circuit breakers. Cheaper tiers are tried first; escalation happens only when a target actually fights back.

## What it does

SEO Site Auditor delivers fresh seo site auditor as clean, structured data you can actually use - no infrastructure to run, no proxies to manage, no parsers to maintain. Point it at your targets, and every result lands in the dataset with a per-URL status so downstream jobs can trust what they consume. You pay only for successfully processed items.

## What can this Actor do?

- Process **4 configured input groups** - URLs in, structured results out
- **Adaptive bypass**: TLS fingerprinting, FlareSolverr, Camoufox, Playwright, Googlebot emulation, Tor, premium proxies, archives
- **Transparent billing**: pay-per-event, charged per processed item
- **Platform perks**: scheduling, API access, proxy rotation, monitoring and webhooks come free with Apify

## Use Cases

- **Continuous monitoring** - schedule the actor to pull fresh seo site auditor data on the cadence you need (hourly, daily, weekly) and alert via webhooks when anything changes
- **Market & competitive research** - bulk-collect seo site auditor records into one dataset to benchmark competitors, prices and trends over time
- **AI & analytics pipelines** - export clean, structured page audited results to JSON/CSV/Excel, or feed them straight into LLM/RAG workflows, BI dashboards or a warehouse via the Apify API
## Tutorial

1. Add your target URLs to the `urls` field (one per entry).
2. Adjust optional settings or keep the defaults - they're tuned for the common case.
3. Click **Start** - results stream into the dataset as each URL finishes.
4. Export as JSON/CSV/Excel, or consume via API/webhook.

## Pricing

### How much will it cost to scrape with this Actor?

Billing is **pay-per-event**: you are charged `$0.0015` per `page-audited` (one page crawled with full seo signal extraction.) - that is **$1.50 per 1,000 items**, with no subscription and no minimum.

Example: 100 items at 1024 MB costs roughly **$0.15** in event charges (platform compute adds about $0.0667). The synthetic `apify-actor-start` event covers startup compute. Your spending limit is always respected - the run stops gracefully at the cap.

### Events

| Event | Title | Price | Description |
|---|---|---|---|
| `page-audited` | Page audited | $0.0015 | One page crawled with full SEO signal extraction. |

## Pricing transparency

What you pay for, in plain terms:

- `page-audited` - $0.0015 each: One page crawled with full SEO signal extraction.

- **Per item** - every item the run writes to the dataset is charged `page-audited` once, whether its `status` is `ok` or `error` - work the run attempted is billed, failures included.
- **Startup** - the synthetic `apify-actor-start` event covers run startup compute; it is the only charge that fires before any item is processed.
- **Caps** - the `max_items` input and your Apify spending limit both stop the run before further charges accrue.
- **No surprise fees** - no subscription, no minimum and no per-run platform markup beyond Apify's own compute pricing.

## Input reference

| Field | Type | Required | Description |
|---|---|---|---|
| `urls` | array | yes | One or more https:// URLs to process. |
| `max_pages` | integer | no | Hard cap on processed pages (runaway protection). |
| `check_headings` | boolean | no | Extract h1-h6 hierarchy per page. |
| `check_canonicals` | boolean | no | Flag missing or conflicting canonical URLs. |

## Output reference

Each dataset item looks like this:

```json
{
  "url": "https://www.python.org",
  "status": "ok",
  "method": "direct",
  "scraped_at": "2026-01-01T00:00:00+00:00",
  "seo": {
    "title": "Example - Home",
    "meta_description": "Example site description.",
    "canonical": "https://example.com/",
    "issues": [
      "missing_og_image"
    ],
    "images_total": 6,
    "images_missing_alt": 2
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

- **Market research** - track page audited trends across competitors
- **Alerting** - pair with Apify schedules + webhooks for real-time notifications
- **AI pipelines** - dataset exports feed directly into LLM/RAG workflows
- **Reporting** - export to JSON/CSV/Excel or consume via the Apify API in your own tools

## More actors

This actor is part of the [actor family](https://apify.com/rugmunchmedia) - 50+ scrapers, crawlers and monitors covering SERP, maps leads, LLM corpora, compliance monitoring and dark-web sources. Same engine, same reliability, one subscription-free billing model.

## How to use this Actor

Run it from the Apify API with a single curl call. Replace $APIFY_TOKEN with your Apify API token:

```bash
curl -X POST https://api.apify.com/v2/acts/rugmunchmedia~seo-site-auditor/runs \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://www.python.org"]}'
```

The response carries the run id and `defaultDatasetId`; fetch the results with `GET https://api.apify.com/v2/datasets/$DATASET_ID/items`. Run it from the Apify Console or the Store page instead if you prefer no code.

Integrations: Zapier, Make, n8n, Airbyte and webhooks are first-class on the Apify platform.

## Limitations

- Publicly accessible pages only - login-walled or paywalled content is not supported
- Extremely aggressive anti-bot targets may still block some requests; failures are reported honestly per URL
- Data quality mirrors the source: if a page hides its data behind images or canvas, extraction may be partial

## Troubleshooting

- **Empty dataset?** Check the run log - each URL is reported with `ok`, `skipped` or `error` and a reason; fix the flagged targets and re-run
- **Blocked or 403 responses?** The adaptive ladder escalates automatically; if a target still fails, lower `max_items` and retry later, or schedule runs further apart
- **Unexpected fields?** Compare your output against the example below - `data_path` (where present) controls which array is extracted
- **Run stopped early?** You hit the spending limit or `max_items` cap - raise the cap and resume; completed items are always flushed to the dataset

## Tips

- **Start small, then scale**: validate output on 2-3 URLs first, then raise `max_items` and schedule bulk runs - failed targets are reported per-URL, so retries are cheap
- **Automate the boring part**: pair an Apify schedule with a webhook and the dataset lands in your pipeline without any manual runs

## FAQ

**What exactly does Pry SEO Site Auditor deliver?** Full-site SEO audit behind anti-bot walls: crawls every page and reports titles, meta descriptions, heading structure, canonical tags, response codes and content freshness signals in one structured dataset. Results land in the dataset as structured items with transparent status reporting.

**Is this allowed?** We stick to publicly available data and documented sources, and we respect robots.txt, ToS and privacy law. The core even ships compliance tooling - consent handling, deletion, retention - for self-hosters.

**What happens when a site blocks the request?** That's what the adaptive ladder is for. Blocked responses escalate automatically - headers first, stealth browsers later - until something gets through or every tier reports failure honestly.

**Can I run this on a schedule?** Absolutely - scheduling, API access and webhooks are first-class Apify features. Set it once and the dataset keeps itself fresh.

**What does the **Max pages** option do?** Hard cap on processed pages (runaway protection). Default: `100`.

**What does the **Audit heading structure** option do?** Extract h1-h6 hierarchy per page. Default: `True`.

**What does the **Audit canonical tags** option do?** Flag missing or conflicting canonical URLs. Default: `True`.

## Support

Issues and feature requests: [repository](https://codeberg.org/RugMunchMedia/pryscraper). Questions or custom-actor requests: [support@pryscraper.com](mailto:support@pryscraper.com).

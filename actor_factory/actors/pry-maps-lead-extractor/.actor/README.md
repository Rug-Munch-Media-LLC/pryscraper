# Pry Maps Lead Extractor

Extract local business leads from Google Maps listings: names, addresses, phones, websites and publicly listed emails in one pass. Combines the two most-demanded Apify workflows - maps data and contact enrichment - with anti-bot escalation built in.

> Need **maps lead extractor data** without infrastructure headaches? This actor scrapes, monitors and exports it on Apify's managed runtime - pay per result, no subscription.

This actor runs on the engine: a **12-tier adaptive anti-bot ladder** (Cloudflare, DataDome, Akamai) with per-domain memory, block-signal detection and circuit breakers. Cheaper tiers are tried first; escalation happens only when a target actually fights back.

## What it does

Maps Lead Extractor delivers fresh maps lead extractor as clean, structured data you can actually use - no infrastructure to run, no proxies to manage, no parsers to maintain. Point it at your targets, and every result lands in the dataset with a per-URL status so downstream jobs can trust what they consume. You pay only for successfully processed items.

## What can this Actor do?

- Process **3 configured input groups** - URLs in, structured results out
- **Adaptive bypass**: TLS fingerprinting, FlareSolverr, Camoufox, Playwright, Googlebot emulation, Tor, premium proxies, archives
- **Transparent billing**: pay-per-event, charged per processed item
- **Platform perks**: scheduling, API access, proxy rotation, monitoring and webhooks come free with Apify

## Use Cases

- **Continuous monitoring** - schedule the actor to pull fresh maps lead extractor data on the cadence you need (hourly, daily, weekly) and alert via webhooks when anything changes
- **Market & competitive research** - bulk-collect maps lead extractor records into one dataset to benchmark competitors, prices and trends over time
- **AI & analytics pipelines** - export clean, structured business extracted results to JSON/CSV/Excel, or feed them straight into LLM/RAG workflows, BI dashboards or a warehouse via the Apify API
## Tutorial

1. Add your target URLs to the `urls` field (one per entry).
2. Adjust optional settings or keep the defaults - they're tuned for the common case.
3. Click **Start** - results stream into the dataset as each URL finishes.
4. Export as JSON/CSV/Excel, or consume via API/webhook.

## Pricing

### How much will it cost to scrape with this Actor?

Billing is **pay-per-event**: you are charged `$0.0015` per `business-extracted` (one business listing with contact details extracted.) - that is **$1.50 per 1,000 items**, with no subscription and no minimum.

Example: 100 items at 1024 MB costs roughly **$0.15** in event charges (platform compute adds about $0.0667). The synthetic `apify-actor-start` event covers startup compute. Your spending limit is always respected - the run stops gracefully at the cap.

### Events

| Event | Title | Price | Description |
|---|---|---|---|
| `business-extracted` | Business extracted | $0.0015 | One business listing with contact details extracted. |

## Pricing transparency

What you pay for, in plain terms:

- `business-extracted` - $0.0015 each: One business listing with contact details extracted.

- **Per item** - every item the run writes to the dataset is charged `business-extracted` once, whether its `status` is `ok` or `error` - work the run attempted is billed, failures included.
- **Startup** - the synthetic `apify-actor-start` event covers run startup compute; it is the only charge that fires before any item is processed.
- **Caps** - the `max_items` input and your Apify spending limit both stop the run before further charges accrue.
- **No surprise fees** - no subscription, no minimum and no per-run platform markup beyond Apify's own compute pricing.

## Input reference

| Field | Type | Required | Description |
|---|---|---|---|
| `urls` | array | yes | Google Maps search or place URLs to extract businesses from. |
| `include_social_links` | boolean | no | Collect LinkedIn/X/Facebook links from business sites. |
| `timeout` | integer | no | Per-listing timeout. |

## Output reference

Each dataset item looks like this:

```json
{
  "url": "https://www.yelp.com",
  "status": "ok",
  "method": "direct",
  "scraped_at": "2026-01-01T00:00:00+00:00",
  "leads": {
    "emails": [
      "hello@example.com",
      "support@example.com"
    ],
    "phones": [
      "+1 555 010 1000"
    ],
    "social_links": [
      "https://linkedin.com/company/example"
    ],
    "contact_form_present": true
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

- **Market research** - track business extracted trends across competitors
- **Alerting** - pair with Apify schedules + webhooks for real-time notifications
- **AI pipelines** - dataset exports feed directly into LLM/RAG workflows
- **Reporting** - export to JSON/CSV/Excel or consume via the Apify API in your own tools

## More actors

This actor is part of the [actor family](https://apify.com/rugmunchmedia) - 50+ scrapers, crawlers and monitors covering SERP, maps leads, LLM corpora, compliance monitoring and dark-web sources. Same engine, same reliability, one subscription-free billing model.

## How to use this Actor

Run it from the Apify API with a single curl call. Replace $APIFY_TOKEN with your Apify API token:

```bash
curl -X POST https://api.apify.com/v2/acts/rugmunchmedia~maps-lead-extractor/runs \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://www.yelp.com"]}'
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

**What exactly does Pry Maps Lead Extractor deliver?** Extract local business leads from Google Maps listings: names, addresses, phones, websites and publicly listed emails in one pass. Combines the two most-demanded Apify workflows - maps data and contact enrichment - with anti-bot escalation built in. Results land in the dataset as structured items with transparent status reporting.

**Is this allowed?** We stick to publicly available data and documented sources, and we respect robots.txt, ToS and privacy law. The core even ships compliance tooling - consent handling, deletion, retention - for self-hosters.

**What happens when a site blocks the request?** That's what the adaptive ladder is for. Blocked responses escalate automatically - headers first, stealth browsers later - until something gets through or every tier reports failure honestly.

**Can I run this on a schedule?** Absolutely - scheduling, API access and webhooks are first-class Apify features. Set it once and the dataset keeps itself fresh.

**Are the emails verified?** Addresses are extracted and de-duplicated from page content and mailto links; deliverability verification is best done downstream with a dedicated verifier API.

**What does the **Include social profiles** option do?** Collect LinkedIn/X/Facebook links from business sites. Default: `True`.

**What does the **Timeout (seconds)** option do?** Per-listing timeout. Default: `30`.

## Support

Issues and feature requests: [repository](https://codeberg.org/RugMunchMedia/pryscraper). Questions or custom-actor requests: [support@pryscraper.com](mailto:support@pryscraper.com).

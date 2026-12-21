# Apify Store presence - org profile, icons, listing copy

What the Apify page looks like, what the top Actors do differently, and the
exact copy/commands to apply. Code is the source of truth for the listing:
`actor_factory/store_listing.py` derives every title/SEO field and
`scripts/export_apify_listing.py` prints the payloads. The 10 flagship
`_OVERRIDES` are clipped to the documented lengths (title/seoTitle 40-50,
seoDescription 140-156) and `lint_actor` flags any override outside them.

## 1. What the org page shows today (apify.com/rugmunchmedia)

| Element | Current | Verdict |
|---|---|---|
| Display name | Rug Munch Media | Good - keep |
| Handle | rugmunchmedia | Good |
| Picture | `rmm-org-branding-500.png` (not the Pry mark) | **Wrong brand** - replace with the Pry badge |
| Bio | "Actors built for AI pipelines: output arrives LLM-ready, not raw HTML soup." + three check lines | Good hook, but leads with "Actors" not the buyer's job |
| Website | pryscraper.com | Good |
| Public Actors | **0** ("No public Actors") | The page is empty - the reason nothing converts |
| Joined | August 2026 | - |

An org page with zero public actors cannot earn trust, whatever the bio says.
The bio is read after the actor grid, so the grid has to exist.

## 2. Org profile copy (ready to paste)

**Display name:** `Rug Munch Media`

**Tagline (one line, under the name):**
> Web data for AI pipelines - clean, structured output from any site, even behind bot walls.

**Bio:**
> We build Actors that return data an LLM can use directly: clean markdown,
> typed JSON, one row per record - never raw HTML soup.
>
> - Crawlers and corpus builders for RAG and fine-tuning
> - Monitors for prices, filings, releases, rates and news
> - Document parsers: PDF, DOCX and images to structured text
> - Lead, SEO and marketplace extractors with structured-data-first parsing
>
> Every Actor is pay-per-event, has a documented input schema, prefil examples
> you can run in one click, and is maintained weekly.
> Docs: https://docs.pryscraper.com - Catalog: https://api.pryscraper.com/v1/x402/catalog

**Links to set:** website `https://pryscraper.com`, docs `https://docs.pryscraper.com`.
Drop the codeberg link from the profile: the profile is a storefront, and an
outbound link to source code sends buyers away from the paid listing.

**Org picture:** `assets/actors/icons/badge-512/pry.png` (black tile, lime mark,
corner fold). The current `rmm-org-branding-500.png` does not match the Pry brand
the site uses.

## 3. Icon system

`scripts/gen_actor_icons.py` renders both sizes for every preset plus the brand
badge; `scripts/pry_badge_glyphs.py` holds the glyph library (37 concepts).

Design rules the badges follow, and why:
- **Black tile, lime glyph** - the Pry mark's own palette; it reads as one family
  in a grid of Store cards, which is how a store page is actually scanned.
- **Corner fold + bracket ticks** - a constant frame on every badge, so any card
  is recognisably ours before the glyph is read.
- **Glyph ~23% of the tile, stroke >= 3 px at 256** - survives the 64 px card.
- **Domain label (two words) + accent dots** - distinguishes actors inside the
  same glyph family; the old set said "SCRAPER" on all 109 (before batch 23).
- Glyphs are picked domain-first (`cve` -> shield, `price` -> tag): an action word
  ("monitor", "watch") never overrides a domain noun.

## 4. What the top Actors do vs what we will do

Measured from the public Store (top-100 list, and the Google Maps Scraper page as
a representative best-in-class listing).

| What top dogs do | Evidence | What we will do |
|---|---|---|
| Name the target, not the method: "Google Maps Scraper", "Instagram Scraper" | every top-10 title is `<platform> <thing> Scraper` | Titles name the target: "PDF Invoice Extractor", "CVE Advisory Watch" - never "Pry X Monitor" |
| One short benefit sentence, then a keyword-dense paragraph | Maps Scraper's store description lists what you get, then extras | `store_listing.py`: short title + 140-156 char SEO description |
| Counts as proof: users, success rate, rating, bookmarks | "747,305 total users, 98.1% runs succeeded, 4.72/5" | Cannot fake it - earn it: get the first listings live, then show the numbers |
| Price stated up front, per unit | "from $1.50 / 1,000 scraped places" | PPE price per event in every README table; no "contact us" |
| Rich output table with field-by-field emoji list | Maps Scraper's 20-row output table | Every README already has a field glossary - keep it |
| Category chips that match buyer intent | "Lead enrichment, Local business prospecting" | One deliberate category per actor (`PRESET_CATEGORY_MAP`), not a keyword guess |
| A working sample run, prefil'd | every top Actor runs in one click | Prefil URLs in every preset (already enforced by the linter) |
| Consistent brand family across the org's actors | Apify's own actors share a style | Our badge system is the family - one frame, per-actor glyph |
| SEO title differs from the Store title | Apify exposes both fields | Both fields set; `seoTitle` adds a modifier the card title omits |

What we do better than most: the README, category and pricing are generated
from the same preset as the code, so a listing cannot drift from the actor.

## 5. Launch checklist (ordered)

1. **Account (Console, one-time)**
   - [ ] Accept the Apify Store Publishing Terms as org owner.
   - [ ] Set payout/billing info under Monetization.
   - [ ] Replace the org picture with the Pry badge; paste the bio above.
2. **First wave - 10 flagship actors** (the `_OVERRIDES` set in `store_listing.py`):
   universal-scraper, site-crawler, llm-corpus-builder, document-parser,
   lead-harvester, seo-site-auditor, price-watcher, news-feed-monitor,
   screenshot-capture, change-monitor.
   - [ ] `python scripts/apify-push-all.py --org rugmunchmedia --only <names>`
   - [ ] Per actor, in Console: upload the badge icon, enable the PPE events.
   - [ ] `python scripts/apify-publish-metadata.py --only <names>`
   - [ ] Run the prefil'd sample once; confirm a non-empty dataset.
3. **Verify** one listing end-to-end (card image, title, price, sample output)
   before the second wave.
4. **Second wave** - the remaining 99, one category at a time.
5. **Measure** Console -> Insights weekly; reprice anything negative.

## 6. Fields that need Console (no API)

| Field | API | Where |
|---|---|---|
| Actor icon / picture | none in `UpdateActorRequest` | Console -> actor -> Settings |
| Org picture and bio | none (org profile is Console-only) | console.apify.com -> Account |
| Publish terms, payout info | none | Console -> Monetization |
| PPE event enablement | via `pricingInfos` on the PUT, but the payout terms gate it | Console first |

## 7. Committed Apify publish artifacts (`registry_submissions/apify/`)

The publish sweep's inputs and outcome are committed, generated from the
presets and guarded by `tests/test_apify_artifacts_committed.py`:

| file | generated by | content |
|---|---|---|
| `pricing_infos_payload.json` | `apify-publish-metadata.py --export-payload` | `pricingInfos` per preset (109) |
| `listing_manifest.json` | `export_apify_listing.py --manifest` | full PUT payload per preset (109) |
| `publish_results.json` | `apify-publish-metadata.py --results` | per-actor sweep outcome |
| `org_profile.json` | hand-maintained copy of §2 | badge-512 picture, bio, links, console-only actions |

Status of the live sweep (2026-12-20): `0/109 updated, 109 failed` - every PUT
answers `400 cannot-monetize-without-payout-billing-info`. Setting payout
billing info (and accepting the Store Publishing Terms) in Console is the
blocking step before `--results` can record successes.

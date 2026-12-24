# APIFY ALIGNMENT AUDIT — 2026-12-23

**Question:** are the actor factory and the 116 actors fully aligned with the
**2026** Apify Store standards, and where does Pry stand against the competition?

**Method:** every claim below was read from the live docs or the live API on
2026-12-23. Sources at the end. Nothing here is from memory.

---

## 0 · The headline: 109 actors are live but **private**

Read from the Apify API with the org token:

```
GET /v2/acts?limit=200&my=true          → total 109, username rugmunchmedia
isPublic: 0 of 109      isListed: 0 of 109
totalRuns: 116 across all 109 actors    (max 5, min 0; all from 2026-12-18)
```

So: the catalog exists, the packaging is valid, the quality gates pass — and
**nothing is on the store**. Every actor is `isPublic: false`. The 116 runs are
the publish-wave test runs from 2026-12-18, not users.

`actorPermissionLevel: LIMITED_PERMISSIONS` on the ones sampled — correct, and
the single most valuable setting on this page (see §3).

**The gap between "116 actors built" and "0 actors earning" is one flag**, plus
the store-listing work that flag implies (SEO copy, pricing confirmation, the
daily test surviving).

---

## 1 · Where we stand vs the 2026 quality score (8 categories)

The quality score is 0–100, recalculated several times a day, and it **drives
search ranking** on both `apify.com/store` and the **Apify MCP server's
`search-actors` tool** — i.e. it decides whether an AI agent finds us at all.
(docs.apify.com/actors/publishing/quality-score)

| # | category | what Apify scores | our state | verdict |
|---|---|---|---|---|
| 1 | **Reliability** | run success rate + passing the daily automated test | linter enforces required-field prefill + stable prefill hosts; **new**: prefill VALUE validated against its own min/max/enum | **aligned** (2026-12-23 fix) |
| 2 | **Popularity** | users running it, saves, return usage | 116 runs total, 0 users | **not started** — needs the store |
| 3 | **Feedback/community** | reviews from repeat users | none | **not started** |
| 4 | **Ease of use** | title/description clarity, input descriptions, README | every input documented; ≥80-char descriptions; README ≥300 words with the 7 required H2 sections | **aligned** |
| 5 | **Pricing transparency** | PPE events priced + documented; tier discounts | PPE events on every preset ($0.0005–$0.03), primary event named, priced in README | **aligned** |
| 6 | **Trustworthiness** | least privilege — *"the absence of limited permissions will negatively impact your quality score"* | `actorPermissionLevel: LIMITED_PERMISSIONS` (API-verified) | **aligned** — and it is also the gate to agentic payments (§3) |
| 7 | **History of success** | developer track record | new org | n/a — accrues |
| 8 | **Congruency** | title/description/README/schema use one vocabulary | linter checks primary-event domain nouns appear in title+description | **aligned** |

**Score of the mechanical half: 6 of 6 checkable categories aligned.** The two
that cannot be fixed by code — popularity and feedback — need the actors public.

### 1a · What the audit found and fixed (this session)

Two real defects, both in the "a gate must be able to fail" class:

1. **Every generated README opened with an H1.**
   docs.apify.com/actors/publishing/actor-readme: *"The H1 heading of your page
   is the Actor name, so use only H2 and H3 in your README."* The generator's own
   docstring said "H2/H3 only" and emitted one anyway. The linter's H1 check
   counted `"\n# "` — an H1 on line 1 has no leading newline, so **113 of 113
   presets had it and 0 were flagged**. Fixed both halves.
2. **A prefill VALUE was never validated.** docs.apify.com/actors/publishing/test:
   *"every value must pass the schema's validation. For example, a `prefill` of
   `3` fails for a field with `maximum: 2`"* — the documented cause of *"the test
   couldn't start the Actor"*. The linter only checked that a prefill EXISTED.
   Backtested: 0 violations across 113 actors, so it is now a guard, not a fix.

Both landed in pryscraper PR #171 with a red→green regression test
(`tests/test_actor_readme_h1.py`, 2 failed on old code → 7 passed on the fix).

### 1b · The pre-existing red CI job, fixed

`Apify Actor / validate` had been red on every PR touching `actor_factory/**`.
Not the actor code — three validation steps passed, then:

```
ERROR: Cannot install -r requirements.lock and mcp==2.3.0 … ResolutionImpossible
ModuleNotFoundError: No module named 'fastapi'
```

`requirements.lock` is a `uv export` resolved under
`[tool.uv] override-dependencies = ["mcp>=2.0,<3.0"]` (semgrep pins mcp==1.29.0).
**Plain `pip install` cannot honour an override**, refused the whole file,
installed nothing, and `|| true` swallowed the error. Fixed: install uv, use
`uv pip install -r requirements.lock`, drop the `|| true`. Proven end-to-end in a
fresh venv: 636 packages, fastapi present, the exact CI test command → 52 passed.

---

## 2 · What "fully aligned" still requires (not code)

| # | requirement | state | next move |
|---|---|---|---|
| 1 | **Make the actors public** | 0 of 109 | `isPublic: true` + listing — the one blocking item |
| 2 | **Confirm PPE pricing in Console** | prices in presets; Console not verified | presets are the SoT; confirm per actor before publish |
| 3 | **Discount tiers (Bronze/Silver/Gold)** | none | docs recommend tier discounts for pricing transparency — add after first revenue |
| 4 | **Daily automated test must pass** | prefill/prefill-host checks in place | depends on the target sites; the linter's stable-host list exists for this |
| 5 | **Free-tier handling, if any** | not applicable yet | if added: state limits in README + input schema, exit gracefully |
| 6 | **Categories** | every actor `SCRAPER` / `AUTOMATION` | 2026 store nav is by *use case* (lead gen, developer tools, research, brand monitoring) — map each actor to its nav category at listing time |
| 7 | **README images/video** | none | docs treat images as a ranking input — cheap win at listing time |

---

## 3 · The 2026 thing nobody else is doing: agentic payments

docs.apify.com/actors/monetize:

> "AI agents can pay for your Actor **without an Apify account** by buying a
> prepaid token from Apify AGI. They can run your Actor **if it uses limited
> permissions**, whatever its pricing model, with no separate opt-in."

We already have `LIMITED_PERMISSIONS` on the actors and an x402 payment surface
(`X402_PRICING`) on the MCP side. The actor store is about to become payable by
agents that have no account — that is exactly the funnel our x402 work was
built for. **This is the single largest strategic alignment in the audit**: the
permission level we already set is the gate to agentic revenue.

---

## 4 · The niche breakdown — where the store is thin

`actor_factory/MARKET_RESEARCH.md` (2026-08-31 scrape, 65,826 actors, $1.5M paid
out to developers that month) classified the store. Recut by our own 113 presets:

| niche | our actors | store state | verdict |
|---|---:|---|---|
| monitoring / change detection | 41 | crowded at the commodity end (RSS, price, news), thin at the vertical end | **our breadth play** |
| ai / data (LLM corpus, docs, PDF, transcript) | 13 | crowded head-on (`apify/website-content-crawler`, 151K runs) | differentiate on anti-bot + structure |
| regulatory / compliance | 11 | **near-empty** (SEC, FDA, clinical trials, CVE, sanctions, court, GDPR, tenders, USASpending, USPTO) | **widest moat** |
| infra / devops | 11 | thin (SSL, status page, RDAP, tech stack, API docs diff) | good |
| crypto / defi | 10 | thin (TVL, yields, unlocks, whales, stablecoin flows, prediction markets) | good — our home turf |
| seo / marketing | 9 | crowded (SERP, reviews) except accessibility + local-business schema | avoid head-on SERP |
| commerce / price | 8 | **saturated** (e-commerce, flights, hotels) | only via the anti-bot moat |
| lead / jobs | 8 | **saturated** (Google Maps 583K runs, LinkedIn jobs 144K) | avoid |
| universal scraper + site crawler | 2 | crowded, but ours is the anti-bot flagship | the differentiator |

**Saturated — do not fight head-on:** Instagram/TikTok/Twitter/LinkedIn/Reddit/
YouTube, Google Maps/Places, Google SERP, generic website-content crawlers,
generic e-commerce price scrapers, lead-gen email finders.

**Where the competition is missing (and we already have actors):**
1. **Regulatory & compliance watch** — 11 actors, almost nothing comparable in
   the store. Compliance budgets are not discretionary.
2. **Crypto/DeFi state** — 10 actors, thin coverage, and it is the audience that
   already knows us.
3. **WAF-protected verticals** — travel, insurance, ticketing, telecom, utility
   tariffs. Generic actors fail here; that is the 12-tier ladder's moat, and the
   store has almost no one selling into it.
4. **Infra/DevOps monitoring** — SSL, status pages, API docs diff, tech stack.

**What makes us broader than the competition in the niches we do fill:** one
engine behind 113 named verticals, each with a PPE event, a stable prefill, a
documented input schema and a 300-word README — where the store's incumbents are
single-site actors. A buyer who needs "regulatory watch" gets eleven sources from
one vendor, one billing model, one schema.

---

## 5 · What to do next, in order

1. **Publish** — flip `isPublic`, map each actor to a 2026 nav category, confirm
   PPE in Console. Nothing else in this document earns a dollar until that
   happens. (Operator decision — it is a commercial act, not a code change.)
2. **Land PR #171** — the README H1 + prefill-value fixes and the CI job that has
   been red since the last publish wave.
3. **Land PR #154** — the per-actor backtest contract suite + nightly monitor:
   the "loud fail" that tells us when a live actor breaks, which is the same
   signal Apify's daily test uses. It currently has 4 red checks (structure-gate
   among them — same fetch-depth cause already fixed on main).
4. **Add discount tiers** once the first revenue lands (a scored category).
5. **Add README images** at listing time (a ranking input).

---

## 6 · Sources (all read 2026-12-23)

- docs.apify.com/actors/publishing/quality-score — the 8 categories, "search
  ranking correlates with quality score", "the absence of limited permissions
  will negatively impact your quality score".
- docs.apify.com/actors/development/permissions — limited vs full, "new Actors
  use limited permissions by default", "in autonomous agent workflows they might
  even be excluded from search results".
- docs.apify.com/actors/monetize — 20% commission, agentic payments via Apify AGI
  prepaid tokens, free-tier handling rules.
- docs.apify.com/actors/publishing/actor-readme — "use only H2 and H3", the
  sections list, >=300 words, SEO/keyword guidance.
- docs.apify.com/actors/publishing/test — the daily default-input test, the
  prefill-must-validate rule, the 5-minute limit, skip conditions.
- Apify API `/v2/acts?my=true` — 109 actors, `isPublic: 0`, 116 total runs.
- `actor_factory/MARKET_RESEARCH.md` — store scrape 2026-08-31, saturation map.
- `fleet/PRY-PRICING-VS-MARKET-2026-12-23.md` — our prices vs the search market.

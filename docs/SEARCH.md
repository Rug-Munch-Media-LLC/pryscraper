# Pry Search & Mega Search

Pry is not only a scraper. It is a self-hosted web-intelligence platform:

- **Mega search**: one query fans out to independent search engines, dedupes by
  canonical URL, and ranks by cross-engine consensus plus query-term relevance.
- **Searchable cache**: every mega-search is upserted into a single SQLite FTS5
  store (`pry_cache_search`, `pry_cache_stats`). Repeat research does not need
  another live query and stays available when an engine is rate-limited.
- **Accurate page reading**: `pry_scrape` / `pry_crawl` return clean Markdown or
  typed extraction; browser/Cloudflare/CAPTCHA tiers are used only when needed.
- **Browser automation & actors**: Playwright/Chromium, FlareSolverr, CAPTCHA
  solving and named parameterised actors for recurring jobs.
- **MCP server**: 103 tools across search, scrape, extract, structure, datasets,
  actors and domain-intel modules, for any MCP-capable agent runtime.

## Working search engines

Engine adapters live under `src/pry/engine/`. Mega-search calls every configured
engine concurrently and waits for the full set (bounded by a per-engine deadline)
so a fast pair cannot cancel the slower independent indexes.

| Engine | Transport | Notes |
|---|---|---|
| SearXNG | local JSON API | first-party metasearch; always available |
| DuckDuckGo | HTML endpoint | independent index |
| Bing | direct HTTP, FlareSolverr fallback | redirect URLs unwrapped to real destinations |
| Startpage | Chromium (Playwright) | Google-backed result set without a Google key |
| Mojeek | Chromium + Altcha solver | independent index |
| Seznam | FlareSolverr | Czech/global results |
| Yahoo | FlareSolverr | Bing-backed, independent ranking |
| Wikipedia | public MediaWiki API | encyclopedic knowledge lane |
| Marginalia | direct HTTP | independent small-web index |

Engines whose upstream now blocks automated access (Qwant/DataDome, Brave,
Ecosia, Startpage-in-FlareSolverr) report as failed/timeout rather than claiming
results they did not return. The response always includes `engines_ok`,
`engines_failed`, `engines_timeout`, `partial` and per-engine milliseconds.

## MCP tools

- `pry_mega_search(query, num_results=10)` — consensus search; also populates the
  cache automatically.
- `pry_cache_search(query, limit=10)` — FTS5 search over previously returned
  results (OR semantics, bm25-ranked).
- `pry_cache_stats()` — document count, freshness and DB path.
- `pry_scrape` / `pry_crawl` / `pry_extract` — page reading and typed extraction.
- `pry_serp` — Google SERP analysis where the upstream page permits it.

## Layer/transport rules

- Search engines that answer plain HTTP are called directly (Bing, Marginalia,
  Wikipedia) for latency.
- FlareSolverr (`PRY_FLARESOLVERR_URL`) handles JS challenges (Seznam, Yahoo and
  fallback legs).
- Chromium (`PRY_CHROMIUM_EXECUTABLE` or the Playwright build) handles engines
  whose results exist only after JS (Startpage, Mojeek).
- Proxy and CAPTCHA support are shared by the scrape and browser tiers rather
  than duplicated per engine.

## Verified usage

```bash
pry-mcp call pry_mega_search '{"query":"systemd CPUWeight CPUQuota","num_results":8}'
pry-mcp call pry_cache_search '{"query":"CPUWeight cgroup","limit":5}'
pry-mcp call pry_cache_stats '{}'
```

The cache lives at `PRY_SEARCH_CACHE_PATH` (default
`/var/lib/pry-mcp/search_cache.sqlite`); one file, WAL mode, safe for concurrent
readers.

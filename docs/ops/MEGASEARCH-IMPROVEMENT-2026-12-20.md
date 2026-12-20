# Megasearch accuracy & engine repair — design intent (2026-12-20)

**Goal.** Megasearch is Pry's best web-search lane: every engine that answers is
used, results are clean (no URL-polluted titles, no substring-scored noise), and
the merged list is semantically reranked with Qwen3. Feasibility was measured
inside the running `pry` container before code changed.

## Measured baseline (in-container, 2026-12-20)

| engine | state | evidence |
|---|---|---|
| searxng | OK after network fix | `pry` was on `pryscraper_default`; `rmi-searxng` lives on `rmi-local-services_default` -> DNS failed. `docker network connect rmi-local-services_default pry` -> 200 JSON |
| bing | OK (~1.2s) | clean titles |
| duckduckgo | OK (~14s) | titles keep `&amp;` -> unescape in merge |
| startpage | rows but EMPTY titles | anchor order puts `favicon-link` (empty text) first; real title is `a.result-title.result-link` |
| seznam | rows but EMPTY titles | parser only harvested hrefs; Flare HTML has clean anchor text |
| yahoo | rows, POLLUTED titles | title = `<domain><url> › path<Title>`; merge kept the *longest* title so the polluted one won |
| wikipedia | 0 rows (API 429) | `/w/rest.php/v1/search/page` answers 200 with pages[] |
| marginalia | 0 rows | returns a "Wait For A Moment" bot-barrage page; after ~5s the real 310KB page has 114 anchors; parser regex stale |
| mojeek | 0 rows | page title `Captcha` (Altcha) from this IP; FlareSolverr + Webshare proxy also challenged |
| qwant | 0 rows | 403 DataDome (`geo.captcha-delivery.com`), also via FlareSolverr and proxies -> blocked from datacenter IPs |

SearXNG instance (`rmi-searxng`): per-engine probe shows only **bing** returns;
`qwant/mojeek/brave/startpage/seznam/duckduckgo` engines contribute 0,
`google` is missing from `/config` (suspended). `keep_only` still lists the
dead engines; `request_timeout` 15s; no weights; no `suspended_times`; no
hostnames plugin.

## Design decisions

1. **Scoring is token-based, never substring.** `term_overlap` splits query and
   fields with `[a-z0-9]+`; a token matches by equality or >=4-char stem prefix.
   `"sqd"` no longer matches `"squared"` (the `Square D / Schneider` false hit).
2. **One title normaliser.** `clean_title()` strips tags, unescapes entities,
   collapses whitespace, and removes Yahoo-style `<domain>https://<url> › a › b`
   prefixes. The merge cleans every candidate and keeps the best (longest clean)
   title — never the raw longest.
3. **Engine adapters parse their current DOM:**
   - startpage: prefer `a.result-link.result-title`; fall back to all anchors,
     upgrading a URL's title when a later anchor has text.
   - seznam: parse anchor text, skip chrome hosts (`o-seznam.cz` included) and
     URL-like display anchors (text starting with `http` or containing `›`).
   - yahoo: unescape anchor title; merge `clean_title` removes the cite prefix.
   - wikipedia: REST search endpoint first, legacy action=query fallback.
   - marginalia: detect the polite-wait page, sleep ~4.5s and retry once; parse
     all external anchors skipping any host containing `marginalia`.
   - mojeek: Altcha retry path kept; still captcha-gated from datacenter IPs.
   - qwant: DataDome blocks direct/flare/proxy; engine stays registered as
     best-effort (fails fast ~0.5s) and is reported in `engines_failed`.
4. **Semantic rerank (Qwen3-Reranker-8B).** After consensus merge, if
   `SILICONFLOW_API_KEY` is configured, send `{model, query, documents, top_n}`
   to `https://api.siliconflow.com/v1/rerank` (Cohere shape; the endpoint CC's
   rerank lane already uses, `.com` only). Results are reordered by
   `relevance_score` and annotated with `rerank_score`; failure/timeout falls
   back to consensus order and is named in the response (`rerank.error`).
   `rerank=False` disables it per call.
5. **SearXNG tuning** (`fleet-infra/rmi-local-services/searxng/settings.yml`):
   `keep_only` pruned to the engines that actually answer (google, bing,
   duckduckgo, startpage, seznam); per-engine `weight` added; outgoing timeouts
   lowered to 6s/10s; `suspended_times` shortened so one CAPTCHA cannot
   silently remove an engine for an hour; hostnames plugin configured;
   `GRANIAN_BLOCKING_THREADS=16` in the service env.
6. **Network persistence.** `pryscraper/docker-compose.yml` joins the external
   `rmi-local-services_default` network so `PRY_SEARXNG_URL` resolves after any
   recreate (the manual `docker network connect` is not durable).
7. **Backtest.** Unit tests (`tests/test_mega_search.py` + new parser tests) run
   offline; a live gold-query script measures `engines_ok`, top-3 hit rate,
   polluted-title count and latency before/after deploy.

## Rollout

Edit source (origin/main) -> unit tests -> `docker compose build pry` ->
`docker compose up -d pry` (compose keeps the searxng network) -> in-container
live probe + gold-query backtest -> MCP tool description/doc updates -> PR to
`main` (Forgejo) -> merge.

## Backtest result (live, in-container, 2026-12-20)

`scripts/megasearch_backtest.py` — 10 gold queries, `num_results=10`:

- hit@3 = **0.70** (gate >= 0.7) · polluted titles = **0** (gate 0)
- Qwen3-Reranker-8B applied on all 10 queries; failover path unit-tested (8B 500 -> 0.6B)
- engines_ok 7-8 per query: bing, duckduckgo, searxng, startpage, mojeek,
  marginalia, seznam, yahoo (wikipedia returned 0 rows for the technical query;
  qwant stays DataDome-blocked from datacenter IPs)
- misses were official-docs recall gaps (Rust book, Docker docs, GitHub docs) —
  the pool lacked the vendor page; the rerank order itself was topical.

Earlier iterations: 0.60 hit / 7 polluted -> clean_title URL-only + breadcrumb
strip + official-host prior -> 0.70 / 0.

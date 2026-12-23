# Pry Documentation Index

Root keeps only: README, LICENSE, CHANGELOG, SECURITY, CONTRIBUTING,
CODE_OF_CONDUCT, AGENTS (agent contract), RADICLE (P2P mirror), SKILL.

## Strategy (`docs/strategy/`)
| Doc | What it covers |
|---|---|
| ACTOR-FACTORY.md | How the Actor factory works end to end (113 presets, measured 2026-12-20) |
| ACTOR-STANDARDS.md | Store-readiness rules every Actor must pass |
| ACTOR-STORE-STRATEGY.md | Apify launch + growth plan |
| APIFY-ALIGNMENT-AUDIT-2026-12-23.md | 2026 store-standard audit of all 113 actors + niche breakdown |
| LICENSING_PRICING_STRATEGY.md | Dual-license + PPE tier rationale |
| MARKET-ANALYSIS.md | Scraped competitor pricing + our 4-tier structure |

## Project (`docs/project/`)
| Doc | What it covers |
|---|---|
| AUDIT.md | Prior audit findings |
| SYSTEM-AUDIT-2026-08.md | Current full-system audit + 50 moves |
| DECISIONS.md | Decision log (see also docs/adr/) |
| FEATURES.md | Feature inventory |
| PLAN.md / ROADMAP.md / STATUS.md | Where we are / where we're going |
| MUTATION_BASELINE.md | mutmut baseline for CI delta tracking |

## Ops (`docs/ops/`)
| Doc | What it covers |
|---|---|
| ARCHITECTURE.md | System architecture (components, 15-tier engine, middleware order, data flow) |
| TOOLS-CATALOG.md | Full 103-tool / 33-category breakdown with per-category pricing |
| ADVERTISED-BUT-ABSENT-CAPABILITIES.md | MCP tools that were advertised but never implemented, and why |
| SITE-MAPPING.md | Site mapping, crawl-to-markdown, and RAG crawl workflows |
| CONTENT-FILTERING.md | Content filtering, main-content extraction, RAG chunking |
| SPORTS-BETTING-INTELLIGENCE.md | Sharp money, live analytics, player intelligence, game context |
| API-REFERENCE.md | REST + MCP endpoint surface, x402 payment-gated flow |
| PAYMENTS.md | x402 model, 7-chain treasuries, packs vs subscription, security |
| DEPLOYMENT.md | Deploy + operations (env var reference, scaling, self-host vs cloud) |
| DEVELOPMENT.md | Local dev workflow |
| TESTING.md | Test suite guide (unit/contract/fuzz/k6) |
| USAGE.md | API usage examples |
| FAQ.md | Common questions |
| MCP_X402_AUDIT.md | x402/MCP payment system review |
| IMAGEGEN-RUNBOOK.md | Brand asset generation |

## Design (`docs/design/`)
| Doc | What it covers |
|---|---|
| METHOD-MEMORY.md | Methodology memory |
| X402-APIFY-MCP-MONETIZATION.md | Selling Pry tools via x402 on Apify + MCP stores: the three lanes, the preset-to-x402 pricing mapping, wallet/credential gaps |

## ADRs — `docs/adr/` · Specs — `docs/specs/`
| GO-LIVE.md | Marketplace (Actify/Glama/MCP Registry) go-live + rollback checklist |

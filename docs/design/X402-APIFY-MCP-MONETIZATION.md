# x402 monetization for Pry on Apify and MCP stores

Status: design, verified 2026-12-18. Owner: x402 rail.
Companions: `docs/ops/PAYMENTS.md` (x402 runtime), `docs/strategy/ACTOR-STORE-STRATEGY.md`
(Apify launch), `docs/mcp/DISTRIBUTION.md` (MCP listings), `docs/X402_SETTLEMENT_FLOWS.md`.

Every number below is either **CONFIRMED** (a command was run, output quoted) or
**SPECULATIVE** (design proposal, not measured). Nothing is a measurement by
assertion.

---

## 1. The three ways to sell a Pry tool, and who settles each

| surface | who charges | who settles | where the money goes |
|---|---|---|---|
| **Apify actor (PPE)** | Apify platform, from `pricingInfos` in actor metadata | Apify billing (monthly payout invoice on the 11th) | Apify account balance -> payout to the org, 80% developer share |
| **Apify actor via AGI (agentic)** | `agi.apify.com` | x402 `exact` (prepaid token) or `batch-settlement` (proxied run) on Base | Apify receives USDC; the dev still gets the PPE share |
| **Pry MCP server / REST (x402)** | Pry's own `x402_middleware` | Pry's facilitator (self or external) | directly to Pry's treasury `payTo` wallet |

The distinction that matters: **Apify's x402 is a way to BUY Apify, not a way for
Apify to pay us in crypto.** Actors are monetized through Apify's own billing
(PPE, 80% revenue share); crypto never reaches the actor developer. Only the
Pry-hosted MCP/REST surface pays us on-chain directly.

### CONFIRMED - Apify x402 direction (2026-12-18)

- `https://agi.apify.com/AGENTS.md`: "`agi.apify.com` lets an AI agent pay for Apify (x402, MPP, card, Skyfire)". Two shapes:
  a **prepaid token** (pay once, minted temporary API token with a spend cap) or a
  **proxied single actor run** (`x402 batch-settlement` on Base only).
- `GET https://agi.apify.com/protocols` returns
  `{"protocols":[{"name":"x402",...},{"name":"mpp",...},{"name":"skyfire",...}],"proxiedRuns":{"protocol":"x402","scheme":"batch-settlement","network":"eip155:8453",...}}`.
- Live 402 challenge probe of `https://agi.apify.com/protocols/x402/prepaid-tokens?amount=1&currency=usd`
  (no payment sent):

  | field | value |
  |---|---|
  | `x402Version` | `2` |
  | `scheme` | `exact` |
  | `network` | `eip155:8453` (Base) |
  | `asset` | `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` (USDC on Base - the same contract Pry has in `src/pry/payments/x402/tokens.py`) |
  | `payTo` | `0x4aAbE17C239eF71c3A26bA7C2b3e0AeBbfC1DF26` (Apify's settlement address) |
  | `extra.apifyResumeKey` | present - idempotency key for a retried request |

- Terms (same doc): **$1 minimum**, temporary tokens expire after **14 days**,
  unused prepaid credit is non-refundable, each run and MCP tool call is metered
  against the balance. `exact` is the only scheme accepted for prepaid tokens.

### CONFIRMED - MCP stores are discovery, not payment rails (2026-12-18)

- The official MCP Registry (`https://registry.modelcontextprotocol.io`, docs at
  `modelcontextprotocol.io/registry/about`): "hosts metadata that points to those
  packages" - it is a **metadata repository** with a REST API for aggregators. It
  does not proxy calls and has no billing.
- Smithery (`https://smithery.ai`, fetched 2026-12-18): "Smithery's MCP Proxy and
  managed identity shut down on October 31" and the site now fronts Arcade
  toolkits. It is a **directory** whose proxy is gone - a listing there no longer
  routes traffic through Smithery.
- Glama, mcp.so and PulseMCP are directories: they list servers and (some) provide
  a hosted connector, but they do not charge end users for our tools.

Consequence: **payments must live in our server.** The x402 gate is
`src/pry/payments/x402_middleware/` (Pry-owned), and a registry listing only
makes an agent aware that `https://api.pryscraper.com/mcp/` exists.

---

## 2. Architecture: three lanes, one price table

```
                     X402_PRICING  (server-authoritative, one table)
                    /             |                  \
       Apify PPE pricingInfos   Pry REST paid ops    Pry MCP tools
       (actor_factory/metadata) (PAID_ENDPOINTS)     (pry_mcp/tool_routes)
                 |                    |                    |
        Apify billing (80%)     x402 middleware      x402 middleware
        payout invoice          verify -> settle     verify -> settle
                 |                    |                    |
        bank payout to org      treasury payTo      treasury payTo
```

- **One source of truth for price.** `src/pry/payments/x402/scheme/pricing/catalog.py`
  (`X402_PRICING`, 14 base ops plus tier `setdefault` merges in
  `x402_middleware/config.py` -> 65 ops at runtime).
- **Apify PPE** recovers the same price through `actor_factory/metadata.py`
  `build_pricing_infos` -> `PUT /v2/acts/:actorId` `pricingInfos[]`.
- **Pry x402** enforces it in middleware against the server price, never the
  client's `amount_usd` (`resolve_price_usd` + `validate_client_amount`).

---

## 3. The missing piece: Apify-side pricing mapping

Today there is **no mapping** between a preset's PPE event price and the x402
operation price. Measured 2026-12-18:

- 109 presets, 110 pricing events, 10 distinct Apify price points
  (`0.0005 ... 0.03`), 101 distinct event names (`listing-extracted`,
  `page-audited`, `product-extracted` etc. repeat across presets).
- **0 presets have an x402 operation with the same name.** `X402_PRICING` keys
  are capability names (`scrape`, `crawl`, `sports_odds`) while presets are
  product names (`pry-universal-scraper`, `pry-sports-odds-best-line`), and the
  only overlap of preset base names with `X402_PRICING` is the empty set.
- Nearest-price comparison: 48 presets exactly equal an x402 price point, 32 are
  $0.0005 above the nearest, 26 are $0.0005 below; the outliers are
  `pry-*@0.025/0.03` (nearest x402 point `monitor` @ $0.02).

### What exists instead (CONFIRMED)

- The Apify metadata payload already carries the preset's PPE event price:
  `build_pricing_infos(spec)` produces
  `{"pricingModel":"PAY_PER_EVENT","apifyMarginPercentage":0.2,"pricingPerEvent":{"actorChargeEvents":{"<event>":{"eventPriceUsd":<price>, "isPrimaryEvent":true}}}}`.
- The MCP `pry_actor_run` tool reports `equivalent_apify_charge_usd`
  (`pry_mcp/tools/actor.py`, computed as `spec.pricing_events[0].price_usd * len(items)`),
  so an MCP caller already sees the Apify-equivalent charge - but it is a
  display value, not a price the x402 gate enforces.
- The x402 catalog (`GET /v1/x402/catalog`, free) lists every preset with
  `engine` and `mcp_tool` (`x402_engines.ENGINE_TOOLS`), but **not** its price.

### Proposed mapping (SPECULATIVE - design, not built)

Add one authoritative table so a preset's PPE price and its x402-equivalent
price are resolved from the same row:

```python
# src/pry/payments/x402/scheme/pricing/apify_map.py   (proposed)
# preset -> x402 operation whose price governs the same work
PRESET_OPERATION = {
    "pry-universal-scraper": "scrape",        # 0.003 -> scrape 0.001
    "pry-site-crawler": "crawl",              # 0.003 -> crawl 0.01
    ...
}
```

Two candidate policies, and the design recommends the second:

1. **Mirror** - set each preset's PPE price to `X402_PRICING[op]`. Simple, but it
   would *cut* Apify prices for some presets (universal-scraper $0.003 -> $0.001)
   and *raise* others (site-crawler $0.003 -> $0.01), i.e. it changes store
   prices to satisfy an internal table.
2. **Govern with a declared ratio** - keep the Apify PPE price as the store
   price, and require `x402_price = preset_price * K` for a documented `K`
   (default 1.0 for PPE-equivalent, so one page scraped costs the same on either
   rail). Deviations are explicit per-preset overrides with a reason. The gate
   for whether a preset may be sold on both rails is then a test:
   `abs(x402_price - preset_price) <= tolerance` for every mapped pair.

The mapping must also be **complete**: a preset with no x402 operation is a
preset that can be sold on Apify but not on our x402 surface, which should be a
reported gap (like `PAID_ENDPOINTS` ops missing from `X402_PRICING`, which
`tests/test_x402_gate_audit.py` already asserts as empty).

### The 94 vs 109 count, resolved (CONFIRMED 2026-12-18)

`GET https://api.apify.com/v2/acts?my=1` returns **94** actors for
`rugmunchmedia`; `actor_factory/presets/*.json` defines **109**. They are the
same catalog at two ages: every one of the 94 Apify actor names matches a preset
after dropping the `pry-` prefix (0 unmatched), and 15 presets have never been
pushed:

`ai-model-pricing-watch`, `app-store-rank-watch`, `appexchange-marketplace-watch`,
`chargepoint-ev-station-watch`, `esg-scorecard-extractor`, `gpu-cloud-price-watch`,
`insurance-rate-compare`, `ngo-grant-deadline-watch`, `pharma-pipeline-watch`,
`restaurant-availability-watch`, `shipment-carrier-rate-watch`,
`supplier-risk-signal-watch`, `telecom-plan-monitor`, `ticket-resale-price-watch`,
`utility-tariff-watch`.

So neither number is wrong: 109 is the factory catalog, 94 is what the org has
deployed. All 94 are `isPublic: false` and none carries a `pricingInfos` record -
the pricing mapping has never been applied to a live actor.


---

## 4. Where challenge and settlement happen

### 4a. Apify actor (PPE) - no x402 in our code

1. Apify charges the user on `pricingInfos` events while the actor runs
   (`push_data(..., charged_event_name=...)`, `actor_factory/runner_billing.py`).
2. The user may have paid Apify by card or by x402 at `agi.apify.com`; that is
   Apify's concern, not ours.
3. We receive a monthly payout invoice. Nothing in Pry touches a wallet for this
   lane.

### 4b. Apify actor through AGI (agent buys a run or a token)

Buyer -> `agi.apify.com` 402 -> signs EIP-3009 USDC on Base -> AGI settles ->
AGI runs the actor and bills only the real cost. Our actor needs nothing
changed: it is paid by Apify as usual. We are not the payee and must not
advertise a wallet as if we were.

### 4c. Pry MCP server / REST - our x402

1. `x402_middleware` classifies the path (`classify_path`: free list, paid prefix,
   or misconfigured -> **fail closed**).
2. Paid: server builds the 402 challenge with `payTo` from
   `X402_NETWORK_WALLETS`/`X402_WALLET` (fail closed on placeholders).
3. Client signs; server verifies on-chain (self-facilitator EIP-3009 or external
   facilitator) and settles; idempotency key `tx:{network}:{tx_hash}` prevents a
   double settle (`docs/X402_SETTLEMENT_FLOWS.md`).
4. Settlement receipt is appended to `settlements.jsonl`.

Measured 2026-12-18 in this worktree: `classify_path("/v1/scrape") == "paid"`,
`classify_path("/mcp") == "free"` (MCP transport is free; individual tool routes
proxy to their REST path, 40 of 49 tool routes bound to a paid operation).

---

## 5. Wallet and treasury setup

### CONFIRMED (2026-12-18, presence only - no secret values)

- EVM payee is configured and non-placeholder: `wallet_configured(X402_WALLET)`
  is `True`; every `eip155:*` network resolves to it. `PRY_X402_WALLET_BASE`,
  `_ETHEREUM`, `_ARBITRUM`, `_OPTIMISM`, `_POLYGON`, `_BNB`, `_AVALANCHE` are set
  in the deployed Pry environment file; `PRY_X402_FACILITATOR_RPC`,
  `PRY_X402_FACILITATOR_KEY` and `PRY_X402_SELF_FACILITATE` are set there too.
- The operator's credential store holds every x402 entry: the payee wallet (EVM,
  Solana, TRON) and the facilitator key.
- The x402 payee equals the treasury address in
  `src/pry/payments/earnings_treasury.py` and equals the deployed
  `PRY_X402_WALLET_BASE` value - one wallet, three places, no drift.
- The Apify org token (secrets store path in the deploy env, never printed) authenticates as Apify user
  `rugmunchmedia` (FREE plan, `monthlyUsageCreditsUsd: 5`, 94 actors).
  The older single-purpose Apify token returns **HTTP 401** - stale, do not use.

### Gaps (presence checks, key names only)

| gap | evidence | where it belongs |
|---|---|---|
| Solana/TRON payee unconfigured **in this lane env** | `wallet_configured` is `False` for `solana:mainnet`/`tron:mainnet` (they read `PRY_X402_WALLET_SOLANA`/`_TRON`, which are set in the deployed `.env.pry` but not exported in the lane shell) | deployed env - already set there; the lane just cannot see it |
| `APIFY_TOKEN` unset in the lane env | env is unset; `scripts/apify-push-all.py:167` reads `os.environ["APIFY_TOKEN"]` and `scripts/apify-smoke-test.py:238` falls back to the secrets manager | CI/deploy env; locally export the org token from the secrets store (the scripts' own fallback path) |
| `APIFY_API_KEY` unset in the Pry deploy env | not present in the deployed Pry environment file; read at `src/pry/api/routers/core/admin_apify.py:19` and `admin_dashboard.py:171` (admin profit tracking only) | the deployed Pry environment file (operator) - or stop advertising the feature |
| the older single-purpose Apify token is stale | HTTP 401 | delete it or replace with the org token; keep one credential per purpose |
| MCP store payTo differs from Pry's treasury | `STORE_PAY_TO` in the MCP store's deployed environment is not the x402 payee wallet address | decide deliberately: a separate store treasury, or one treasury everywhere |

### Operator-only steps (need a human)

1. Apify: accept Store Publishing Terms and set payout billing info (Console;
   no API). Until then `PUT /v2/acts/:actorId` with `pricingInfos` answers
   403/400 (`actor_factory/metadata.py` docstring).
2. Decide the MCP-store treasury (separate or shared) and fund the facilitator
   key on Base for gas.
3. Set `APIFY_API_KEY` in the deployed Pry environment if the admin profit view is to work.

---

## 6. Risks and compliance

- **Double charge by design confusion.** An agent that runs the actor on Apify
  pays Apify; an agent that calls our MCP pays us. The same capability must not
  be priced once and billed twice - the mapping in §3 is the control.
- **Idempotency.** Our settle path keys on `tx:{network}:{tx_hash}`; AGI keys on
  `apifyResumeKey`. Never retry a payment without its key (`payment-already-used`).
- **x402 version skew.** Pry emits `x402Version: 1`
  (`scheme/pricing/manifest.py:68`); Apify's AGI challenge is `x402Version: 2`.
  Our client path must tolerate v2 challenges before we claim "x402-compatible
  everywhere"; the exact-scheme accept fields we already emit are a subset.
- **Token custody.** Prepaid tokens are bearer credentials with a spend cap and a
  14-day TTL; never log one, never commit one.
- **One wallet per chain family.** An EVM address in a Solana slot fails closed -
  do not "fix" a 402 by pasting the EVM address into `PRY_X402_WALLET_SOLANA`.
- **Licensing.** Pry is MIT + BSL-1.1; a paid x402 surface is usage pricing, not a
  licence change (`docs/strategy/LICENSING_PRICING_STRATEGY.md`).

---

## 7. Concrete setup steps

1. Export the Apify org token (secrets store) into `APIFY_TOKEN`, then
   `make apify-publish-metadata-dry` (or `python scripts/apify-publish-metadata.py --dry-run`)
   - verify all 109 payloads build (done: 109/109).
2. Operator: accept Store terms + set payout billing, then
   `python scripts/apify-publish-metadata.py --only universal-scraper` for one actor; confirm it is public and priced.
3. Implement `apify_map.py` (§3) plus a test that every preset maps to an operation and the price ratio is within tolerance.
4. Add `price_usd` (and `x402_operation`) to the `/v1/x402/catalog` preset rows so a buyer sees both prices.
5. Set `APIFY_API_KEY` in the Pry deploy env (or remove the admin panel's promise).
6. Delete or rotate the stale single-purpose Apify token.
7. Decide `STORE_PAY_TO`; document it beside the treasury wallet.

---

## 8. Confirmed vs speculative| claim | status |
|---|---|
| Apify sells x402 to BUY Apify; actors pay out via Apify billing, not crypto | CONFIRMED (AGENTS.md, live challenge probe) |
| AGI x402 is v2, `exact`, USDC on Base `eip155:8453`, $1 min, 14-day tokens | CONFIRMED (probe + docs) |
| MCP registry stores metadata only; Smithery's proxy shut down Oct 31 | CONFIRMED (registry docs, smithery.ai 2026-12-18) |
| Pry has 109 presets, 94 are on Apify, all private, no actor-level pricing | CONFIRMED (API + presets) |
| Pry x402 payee is configured for EVM and equals the treasury | CONFIRMED (presence + equality) |
| 0 presets map to an x402 operation by name | CONFIRMED |
| The ratio-governed mapping is the right policy | SPECULATIVE - proposal |
| A separate MCP-store treasury is intentional | UNKNOWN - divergence observed, intent unrecorded |

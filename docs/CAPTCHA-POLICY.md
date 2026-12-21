# CAPTCHA Policy — free ladder first, refuse only robots and paid APIs

**Status:** canonical · **Owner:** Pry engineering · **Supersedes:** the paid
capsolver/2captcha wording in earlier revisions (both are retired by policy, see
`pry.engine.captcha.tiers.RETIRED_PROVIDERS`).

## Operating rule

1. **Solving is ON by default.** `PRY_CAPTCHA_ENABLED` defaults to `1`. When
   `pry.engine.block_detection.detect_block` classifies a response as a
   captcha or challenge (`captcha`, `cloudflare`, `js_required`), the ladder runs.
2. **Only free lanes exist.** The ladder is ordered by expected cost x latency
   and every rung degrades to a typed refusal when its engine is absent. No paid
   token provider is reachable from `pry.engine.captcha`.
3. **Two refusals remain — both ours, not policy choices:**
   - **`blocked.robots`** — a robots.txt-disallowed path is never solved, and
     the ladder makes **zero** solver attempts on it.
   - **`skipped.paid_api`** — a solver is never applied to a paid or
     logged-in API endpoint (API path prefixes, `api_key`/`access_token`-style
     query parameters).
4. **Honest failure.** If every lane fails the result is
   `blocked.captcha_unsolved`, with the full attempts trail (tier, status, ms,
   reason). Never a silent `None`.

## Priority ladder (from `pry.engine.captcha.tiers.TIERS`)

| tier | lane | requires | handles |
|---|---|---|---|
| T0 | clean browser profile (`curl_cffi` impersonation) | curl_cffi | no challenge at all; a clearance cookie when one is already stored |
| T1 | FlareSolverr | `PRY_FLARESOLVERR_URL` | JS / Cloudflare interstitials, returns settled HTML + cookies/UA |
| T3 | local ONNX OCR | onnx model | classic image CAPTCHAs |
| T4 | vision / puzzle (OpenCV) | cv2 | slider / puzzle widgets |
| T2 | audio ASR (faster-whisper) | model + residential opt-in (`PRY_CAPTCHA_ALLOW_RESIDENTIAL`) | audio challenges |
| T5 | browser integrity (patchright) | browser | interactive challenges |

Order is `ordered_tiers()` (cost x p50 latency), not this table's row order.
A rung that is closed for a CAPTCHA class, whose engine is missing, or that needs
a residential exit the operator did not opt into is skipped without spending
budget. The whole run is capped by `PRY_CAPTCHA_MAX_SECONDS` (default 60 s).
A response that still contains challenge markers (`g-recaptcha`,
`cf-turnstile`, `just a moment`, `verify you are human`, …) is **not** a solve.

A rung that fails three times for one CAPTCHA class is opened on a per-class
breaker and skipped until it closes.

## No keys to provision

There is no captcha key file in this design: the free lanes need nothing, and
the paid providers are retired. `make captcha-keys` still prints the old
provisioning block and is kept only for operators migrating from an older
install; nothing reads `PRY_CAPTCHA_CAPSOLVER_API_KEY` or
`PRY_CAPTCHA_2CAPTCHA_API_KEY` any more.

## Inspect the current state

```bash
make captcha-doctor   # ladder order, availability per rung, retired providers, FlareSolverr
```

`captcha_diagnostics()` is the single truthful answer to "what can run right
now?" and `scripts/captcha_doctor.py` prints it as JSON.

## What "solved" means

A solved rung returns a token or settled HTML; the token is submitted back with
`submit_solution(url, token)` (form field `g-recaptcha-response` by default).
A token that is never submitted is not a result.

## Verification

- `tests/test_captcha_ladder.py` — robots refusal with zero attempts, the
  attempts trail, breaker behaviour.
- `tests/test_captcha_free_tiers.py` — the free tier table and skip rules.
- `tests/test_captcha_doctor_script.py` — the doctor script runs against the
  current diagnostics (it read a removed key and died with KeyError).

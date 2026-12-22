# Mutation Testing Baseline — pryscraper

> Tool: mutmut 3.7.0 · Config: `[tool.mutmut]` in `pyproject.toml` · CI gate: `.forgejo/workflows/ci.yml` (mutation-score gate, blocking)

## Scope

Engine core (parsing/extraction/dedup/quality) — the code paths every scrape result
flows through:

| Source file | Lines |
|---|---|
| `src/pry/engine/parser.py` | 127 |
| `src/pry/engine/extraction.py` | 43 |
| `src/pry/engine/extractor.py` | 150 |
| `src/pry/engine/dedup.py` | 129 |
| `src/pry/engine/quality.py` | 402 |

Test selection: `tests/test_parser.py`, `tests/test_extractor.py`,
`tests/test_quality.py`, `tests/test_dedup.py`, `tests/test_dedup_mutation.py`,
`tests/test_quality_mutation.py`.

The sandbox needs the full package to resolve imports → `also_copy = ["src"]`
(mutmut writes the mutated engine files on top of the pristine copy).

## Measured baseline (2026-12-22, Talos, mutmut 3.7.0, --max-children 6)

```
killed:    464
survived:  270
timeout:     2
no_tests:  499
total:    1235
```

**Mutation score = killed / (total − no_tests − skipped) = 464 / 736 = 63.0%**

CI gate baseline: **60%** (3 points of headroom below the measured baseline —
regressions fail the gate; noise does not).

> 2026-12-22 — the scope had drifted to `src/pry/api/auth_connector.py` (a captcha
> commit, d824d65b) and the job went red for a month: the vault half of that file
> had been extracted to `pry.api.credential_vault`, so the only selected test file
> exercised re-exports and mutmut exited early with "could not find any test case
> for any mutant" (0 evaluated → the gate fails). Restored the engine-core scope
> above, which is what this document has always described; re-measured at 63.0%.
> Keep `source_paths` and `pytest_add_cli_args_test_selection` in `pyproject.toml`
> in lockstep with the Scope table — a scope whose tests no longer cover the
> mutated lines silently stops measuring anything.

## Rules

- Changes to the scope files that drop the score below 60% block merge.
- Raising the baseline: improve tests for the 303 surviving + 392 no-test mutants,
  then re-measure and bump BOTH the number here and `BASELINE` in `ci.yml`.
- The 392 no-test mutants are the highest-value target: they are lines the
  selected engine tests never execute.

## Regenerating

```bash
.venv/bin/mutmut run --max-children 6     # ~2 min on Talos
.venv/bin/mutmut export-cicd-stats        # → mutants/mutmut-cicd-stats.json
```

#!/usr/bin/env bash
# Blocks commits that contain internal infrastructure details or methodology.
#
# ── WHY THE COMMITTED PATTERN LIST IS DELIBERATELY VAGUE ──────────────────────
# This file is installed into PUBLIC repos, so the pattern list is published with
# it. An enumerated list of our hostnames, secrets-manager paths and internal
# directory layout would therefore LEAK exactly what this gate exists to protect.
# That is not hypothetical: until 2026-09-20 the list named our hosts, our gopass
# path scheme and real deploy directories, in 14 repos, and it is in their
# permanent git history.
#
# So the PUBLISHED set is SHAPE-BASED ONLY. The internal literals load at runtime
# from the PRIVATE fleet gate tree, which this repo does not publish:
#
#     <standards>/fleet/gates/methodology-internal-literals.txt
#     (one regex per line, '#' comments ignored)
#
# A repo may add its own committed `.methodology-patterns`, but ONLY when git
# tracks it — an untracked copy is invisible to every other checkout and to the
# lane judging the code, so honouring it makes the verdict a property of one disk.
# No source at all is exit 2 UNKNOWN: a gate whose input is missing must not pass.
# Rules, the public-repo rule and the failing fixture:
# docs/METHODOLOGY-GATE-PROVISIONING.md
#
# Canonical source: standards/scripts/pre-commit-methodology-check.sh
set -euo pipefail

# Files allowed to contain these patterns: security scanner definitions (the
# detector, not the detected) and canonical infra documentation.
EXEMPT_FILES=(
    # Hook config carries a routine gopass read (signing/secret fetch)
    # as FUNCTIONAL config; edits to it must be able to land.
    "lefthook.yml"
    ".lefthook.yml"
    # The server contract. It DOCUMENTS the infrastructure it governs - real
    # /srv paths, the secrets-manager name, hostnames - rather than leaking it,
    # and this repo is PRIVATE. Same rationale the fleet-infra guard uses for
    # its own contract docs. Without this, ANY edit to AGENTS.md is blocked on
    # its pre-existing content, which is how fixes silently fail to land.
    "AGENTS.md"
    "scripts/pre-commit-methodology-check.sh"
    # The git runbook. It DOCUMENTS the secret-store contract (how to read a
    # value without printing it) exactly as AGENTS.md documents the server.
    # Without this, ANY edit to GIT.md is blocked on its own pre-existing
    # documentation line - the file becomes unmaintainable, and the 2026-10-24
    # protection fix could not record its mechanism.
    "GIT.md"
    # The hook/merge mechanism contract. It DOCUMENTS how a token is read without
    # printing it (`gopass show -o "$FORGEJO_TOKEN"` inside a curl example) and the
    # real /srv hook path it governs — the same functional-config rationale as
    # GIT.md above, in the same private repo. Without this, ANY edit to this doc is
    # blocked on its own pre-existing example line, which is how the two 2026-10-27
    # mechanism drifts stayed undocumented.
    "fleet/GATE-CONTRACT.md"
    "scripts/commit-msg-methodology-check.sh"
    "scripts/dev/pre-commit-methodology-check.sh"
    "fleet/STACK-INTENT.md"
    ".gitleaks.toml"
    "SITE_OWNERSHIP.md"
    "METHODOLOGY-PROTECTION.md"
    ".methodology-patterns"
    "fleet/lead-awareness.md"
    # Fleet memory: the app contract and its standalone client MUST carry
    # the Tailscale endpoint (functional config, private repo).
    "fleet/MEMORY.md"
    "fleet/scripts/sm"
    # Shell/quoting standard + cinnabox parity-sync script: canonical infra
    # documentation/tooling that MUST carry real host aliases + paths.
    "fleet/SHELL-STANDARD.md"
    "fleet/scripts/fleet-sync-cinnabox.sh"
    "scripts/check-antipatterns.py"
    # Deploy tooling. These WRITE the fleet runtime: fleet-deploy.py splices
    # the hermes config at its real path and fleet-config.py renders the live
    # deploy env, so they must carry real host paths as functional config. Same
    # rationale as fleet-sync-cinnabox.sh above. Without this, ANY refactor of
    # these two is blocked on their own pre-existing content.
    "fleet/scripts/fleet-deploy.py"
    "fleet/scripts/fleet-config.py"
    # Structural gates. check-open-core.sh names the adopted manifest and the
    # fleet-infra checkout it validates, and build-agent-registry.py names the
    # agent tree it reads — functional config, not disclosure. Same rationale as
    # fleet-deploy.py and fleet-config.py above: without this, ANY edit to these
    # files is blocked on their own pre-existing content.
    "scripts/check-open-core.sh"
    "fleet/scripts/build-agent-registry.py"
    "scripts/check-structure.py"
    "scripts/check-monkeypatch.py"
    "scripts/ci-gate-selftest.sh"
    # Agent-lane gates. Both DEFAULT to the real lane roots as functional config
    # (LANE_ROOT=/srv/work/retrees, REPOS_ROOT=/srv/work/repos) and resolve
    # $REPOS_ROOT/standards, so they must name those paths to function at all.
    # Same rationale as the structural gates above: without this, ANY edit to
    # these two is blocked on their own pre-existing content.
    "scripts/agent-lane.sh"
    "scripts/check-agent-lanes.sh"
    # lane-prune is the reclaimer for those same lanes: it MUST name the real
    # repos root and lane roots (they are the directories it sweeps) to function
    # at all, and this repo is PRIVATE. Same rationale as agent-lane.sh above.
    # Without this, no fix to the lane reclaimer can land — which is how the
    # destructive version stayed in place.
    "scripts/lane-prune.sh"
    "scripts/lane-prune.bats"
    "scripts/lane-prune.service"
    "scripts/lane-prune.timer"
    # Spend/route accounting. These read and write real files under
    # /srv/work/repos/contextcrypto/ (the dispatch log and the routing policy),
    # which is functional config, not documentation — the path IS the interface
    # they operate on, and the repo is PRIVATE. Same rationale as the entries
    # above: without this, ANY edit to these files is blocked on their
    # pre-existing content, which is how fixes silently fail to land.
    # Model-sync reads the live provider cache at /root/.hermes/, which is the
    # file it exists to sync. Functional config, private repo, same rationale
    # as the other entries here.
    "fleet/scripts/fleet-model-sync.py"
    "fleet/scripts/fleet-spend.py"
    "fleet/scripts/route-agent.py"
    "scripts/check-code-structure.py"
    "scripts/check-baseline-freshness.py"
    "scripts/push-mirrors" "scripts/forgejo-branch-protection.sh" "OPEN-CORE-POLICY.json" "scripts/rotate-secrets.sh" "docs/SECRET-ROTATION.md" "docs/research/frontier-ci-gating-2026.md"
    # Hypermodularity gate (2026-10-07): it must name REPO_ROOT=/srv/work/repos
    # and the origin-URL fragments it filters repos by — that IS the gate's
    # function, not a leak. Blocking it means a one-line fix to the gate cannot
    # land: an unset-HOME crash here was refusing EVERY push until it was
    # allowlisted - same rationale as the other functional-config entries above.
    "fleet/gates/hypermodularity-global.sh"
    # Cinnabox command layer (private repo): these MUST carry real /srv paths —
    # the scripts default to real deploy locations on purpose, and they document
    # the same infrastructure AGENTS.md does. Same rationale as AGENTS.md above.
    "fleet/cinnabox/README.md"
    "fleet/cinnabox/ci-gate"
    "fleet/cinnabox/bt"
    # ── Open-core boundary vocabulary (2026-10-26) ──────────────────────────
    # Class (a): detector/seam/doc that MUST carry the private-root shape to do
    # its job. Neither entry contains a weight table, threshold or calibration:
    #   * OPEN-CORE.md DEFINES the boundary, so it necessarily quotes the
    #     filesystem shape it is drawing the line around ("what 'the path' means").
    #   * scripts/open_core_seam.py is the reference loader: DEFAULT_KEY and
    #     DEFAULT_TOKEN are the real key/token locations, i.e. functional config
    #     — the path IS the interface, same rationale as every entry above.
    "OPEN-CORE.md"
    "scripts/open_core_seam.py"
    # ── Methodology-gate PROVISIONING (2026-12-13) ──────────────────────────
    # The resolver MUST name the fleet gate tree and the private literal file it
    # reads — that path IS its interface, same rationale as every entry above.
    # The literal file itself is the pattern set the gate loads, so it may carry
    # the very literals it defines (a detector contains what it detects).
    # docs/METHODOLOGY-GATE-PROVISIONING.md DOCUMENTS that layout, including the
    # public-repo rule, so it necessarily quotes the same paths.
    "fleet/gates/methodology_sources.py"
    "fleet/gates/methodology-internal-literals.txt"
    "fleet/scripts/fleet-sync-gates.sh"
)

# ── PATTERN SET: canonical, committed, resolved — never "whatever is on disk" ─
# DEFECT CLOSED 2026-12-13. The literals used to come from a repo-local,
# GITIGNORED .methodology-patterns, loaded with "if [ -f ... ]" and no failure
# path. Measured consequence: the file was present and untracked in rugbrain's
# canonical clone and ABSENT from the same repo's lane worktree, so one commit
# got two verdicts, a lane could not read the list it was judged against, and a
# missing input PASSED VACUOUSLY. A gate whose input is missing must not pass.
#
# Resolution (fleet/gates/methodology_sources.py, single source):
#   1. $METHODOLOGY_PATTERNS            explicit path (operator debugging)
#   2. <standards>/fleet/gates/         methodology-patterns.json  (shapes, published)
#                                       methodology-internal-literals.txt (literals, private)
#   3. <repo>/.methodology-patterns     honoured ONLY when git tracks it
#   4. nothing                          => exit 2 UNKNOWN, loudly
# Rules, the public-repo rule (sanitise, never allowlist) and the fixture:
# docs/METHODOLOGY-GATE-PROVISIONING.md
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_STD="${METHODOLOGY_STANDARDS_DIR:-${STANDARDS_DIR:-${FLEET_STANDARDS_ROOT:-/srv/work/fleet-gate-tree}}}"
RESOLVER=""
for _cand in "${METHODOLOGY_SOURCES:-}" "$HERE/methodology_sources.py" \
    "$HERE/../fleet/gates/methodology_sources.py" \
    "$_STD/fleet/gates/methodology_sources.py" "$_STD/scripts/methodology_sources.py"; do
    if [ -n "$_cand" ] && [ -f "$_cand" ]; then RESOLVER="$_cand" && break; fi
done
if [ -z "$RESOLVER" ]; then
    echo "🚫 METHODOLOGY GATE UNKNOWN (exit 2): no pattern resolver found." >&2
    echo "   Looked for methodology_sources.py beside this script and under $_STD." >&2
    echo "   A gate that cannot read its own pattern set must not report clean." >&2
    echo "   Restore it from standards/fleet/gates/methodology_sources.py." >&2
    exit 2
fi
_NOTES="$(mktemp "${TMPDIR:-/tmp}/methodology-sources.XXXXXX")"
trap 'rm -f "$_NOTES"' EXIT
if ! RESOLVED="$(python3 "$RESOLVER" --repo "$ROOT" 2>"$_NOTES")"; then
    cat "$_NOTES" >&2
    echo "🚫 METHODOLOGY GATE UNKNOWN (exit 2): no pattern source resolved." >&2
    echo "   Provision it — see docs/METHODOLOGY-GATE-PROVISIONING.md." >&2
    exit 2
fi
[ -s "$_NOTES" ] && cat "$_NOTES" >&2

# Parallel arrays: the KIND of each rule travels with it, so a rule can never be
# judged by a path that lost track of where it came from.
FORBIDDEN_KINDS=()
FORBIDDEN_PATTERNS=()
ALLOWED_PATTERNS=()
while IFS=$'\t' read -r _kind _pat; do
    [ -n "$_pat" ] || continue
    if [ "$_kind" = "allowed" ]; then
        ALLOWED_PATTERNS+=("$_pat")
    else
        FORBIDDEN_KINDS+=("$_kind")
        FORBIDDEN_PATTERNS+=("$_pat")
    fi
done <<<"$RESOLVED"
[ ${#FORBIDDEN_PATTERNS[@]} -gt 0 ] || {
    echo "🚫 METHODOLOGY GATE UNKNOWN (exit 2): resolver returned no forbidden patterns." >&2
    exit 2
}
echo "ℹ️  pattern source: $(printf '%s' "$RESOLVED" | head -1) (${#FORBIDDEN_PATTERNS[@]} rules)"

# ── repo-specific exemptions are DATA, never a forked checker ────────────────
# Measured 2026-12-11: 95 copies of this script across /srv/work in 12 distinct
# versions, because each repo forked it to add one path. A committed
# `.methodology-exempt` (one path per line, '#' comments) keeps the script
# byte-identical to canon and leaves the repo-specific list reviewable on its own.
LOCAL_EXEMPT="${METHODOLOGY_EXEMPT:-.methodology-exempt}"
if [ -f "$LOCAL_EXEMPT" ]; then
    while IFS= read -r raw || [ -n "$raw" ]; do
        entry="${raw%%#*}"
        entry="$(printf '%s' "$entry" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
        [ -n "$entry" ] && EXEMPT_FILES+=("$entry")
    done <"$LOCAL_EXEMPT"
fi

is_exempt() {
    local f="$1" exempt
    for exempt in "${EXEMPT_FILES[@]}"; do
        case "$f" in
        "$exempt") return 0 ;;
        esac
    done
    return 1
}

is_allowed() {
    local f="$1" pattern
    [ -f "$f" ] || return 1
    for pattern in "${ALLOWED_PATTERNS[@]}"; do
        if grep -lqE -- "$pattern" "$f" 2>/dev/null; then
            return 0
        fi
    done
    return 1
}

FOUND=0
STAGED_FILES="$(git diff --cached --name-only --diff-filter=ACM 2>/dev/null || true)"

if [ -z "$STAGED_FILES" ]; then
    echo "✅ Methodology check: clean (no staged files)"
    exit 0
fi

# ── PRIVATE-REPO AWARENESS (2026-10-15) ──────────────────────────────────────
# This hook is installed into PUBLIC repos. In a PRIVATE repo (per
# standards/OPEN-CORE-POLICY.json -> private_proprietary) the internal-SHAPE
# patterns describe the repo's OWN infrastructure, which is exactly what a
# private infra repo is for (SUBAGENT-SPEC.md 4.8). Run there, they produced a
# false "methodology leak" on /srv/<path> references and forced a bypass —
# and a gate people bypass is worse than no gate. Secrets-invocation and
# methodology-keyword patterns ALWAYS run, private repo or not.
# IDENTITY COMES FROM THE GIT COMMON DIR, NOT THE WORKTREE DIRECTORY NAME.
# Measured 2026-10-27: a lane worktree at /srv/work/lanes/policy-drift-… was
# judged as a repo named "policy-drift-…", so `standards` was NOT recognised as
# private and every legitimate /srv path in three staged files read as a leak —
# the same false positive the 2026-10-15 private-repo fix removed, returning
# through a different door. The common dir is identical for a canonical clone,
# a linked worktree and a detached worktree; only the worktree basename differs.
REPO_ROOT_FOR_POLICY="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
_common_dir="$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null || true)"
REPO_NAME_FOR_POLICY="$(basename "$(dirname "${_common_dir:-$REPO_ROOT_FOR_POLICY}")")"
PRIVATE_REPO=0
for _pol in "${STANDARDS_DIR:-/srv/work/repos/standards}/OPEN-CORE-POLICY.json" \
    "$REPO_ROOT_FOR_POLICY/../standards/OPEN-CORE-POLICY.json" \
    "$REPO_ROOT_FOR_POLICY/OPEN-CORE-POLICY.json"; do
    [ -r "$_pol" ] || continue
    PRIVATE_REPO="$(python3 -c '
import json, sys
d = json.load(open(sys.argv[1]))
priv = set(d.get("private_proprietary", []))
aliases = d.get("aliases", {}) or {}
name = sys.argv[2]
print(1 if (name in priv or aliases.get(name) in priv) else 0)
' "$_pol" "$REPO_NAME_FOR_POLICY" 2>/dev/null || echo 0)"
    break
done

# Which pattern KINDS describe a repo's own internals. The resolver reports them
# (skip_in_private=) so this script holds no second copy of the list — the
# private-repo exemption and the pattern set cannot drift apart, which is how the
# 2026-10-15 fix was silently undone once already.
INTERNAL_KINDS="$(printf '%s' "$RESOLVED" | head -1 | sed -n 's/.*skip_in_private=//p')"
is_internal_kind() {
    case ",${INTERNAL_KINDS}," in
    *",$1,"*) return 0 ;;
    esac
    return 1
}
if [ "$PRIVATE_REPO" = "1" ]; then
    echo "ℹ️  private repo ($REPO_NAME_FOR_POLICY): internal-path/CGNAT shapes allowed here; secrets + methodology shapes still enforced"
fi

for _idx in "${!FORBIDDEN_PATTERNS[@]}"; do
    pattern="${FORBIDDEN_PATTERNS[$_idx]}"
    _kind="${FORBIDDEN_KINDS[$_idx]}"
    # Private repos own the infrastructure these describe; the secret-store and
    # methodology KEYWORD rules always run (kind=keyword is never internal).
    if [ "$PRIVATE_REPO" = "1" ] && is_internal_kind "$_kind"; then
        continue
    fi
    while IFS= read -r file; do
        [ -n "$file" ] || continue
        is_exempt "$file" && continue
        is_allowed "$file" && continue
        [ -f "$file" ] || continue
        if grep -lqE -- "$pattern" "$file" 2>/dev/null; then
            echo "❌ FORBIDDEN PATTERN MATCH in $file"
            echo "   (pattern withheld — the resolving rule set is named above;"
            echo "    it is an internal-infrastructure guard, not reproduced here)"
            FOUND=1
        fi
    done <<<"$STAGED_FILES"
done

if [ "$FOUND" -eq 1 ]; then
    echo ""
    echo "🚫 COMMIT BLOCKED: Methodology leak detected."
    echo "   These patterns reveal internal infrastructure or methods."
    echo "   See: METHODOLOGY-PROTECTION.md"
    echo ""
    echo "   Fix the finding. Do not bypass the gate."
    echo "   A false positive is fixed in the PATTERN (allowlist it where it is"
    echo "   defined) — there is no bypass flag in this repo's contract."
    exit 1
fi

echo "✅ Methodology check: clean"
exit 0

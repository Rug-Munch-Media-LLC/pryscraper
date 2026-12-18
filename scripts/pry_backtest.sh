#!/usr/bin/env bash
# Pry backtest suite - deterministic, low-cost checks across every capability.
# Usage: bash scripts/pry_backtest.sh   (run from anywhere; it finds the repo root)
set -uo pipefail
repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo_root" || exit 2
export PYTHONPATH=src:.
log_dir=${PRY_BACKTEST_LOG_DIR:-/tmp/pry-backtest}
mkdir -p "$log_dir"
pass=0 fail=0
run() { # run <name> <cmd...>
    local name=$1
    shift
    if "$@" >"$log_dir/step-$name.log" 2>&1; then
        echo "PASS  $name"
        pass=$((pass + 1))
    else
        echo "FAIL  $name (see $log_dir/step-$name.log)"
        fail=$((fail + 1))
    fi
}
run lint ruff check .
run types mypy src/pry pry_mcp
run strategy-backtest python3 scripts/backtest_strategy.py --events 2000 --signal model --seed 7
run lookahead-canary bash -c 'python3 scripts/backtest_strategy.py --signal lookahead; test $? -eq 1'
run ladder-offline bash -c 'python3 scripts/backtest_ladder.py --offline; test $? -eq 2'
run captcha-doctor python3 scripts/captcha_doctor.py
echo "== $pass passed, $fail failed"
test "$fail" -eq 0

#!/bin/bash
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "$0")/../.." && pwd -P)
WAVE_ROOT=$(cd -- "$ROOT/.." && pwd -P)
. "$ROOT/tests/v04/lib/driver.sh"

ONLY_GROUP=
if [[ $# -gt 0 ]]; then
    if [[ $# -ne 2 || $1 != --only ]]; then
        echo "usage: $0 [--only float|abi|region]" >&2
        exit 2
    fi
    ONLY_GROUP=$2
    case "$ONLY_GROUP" in
        float|abi|region) ;;
        *) echo "unknown group for --only: $ONLY_GROUP" >&2; exit 2 ;;
    esac
fi

SEED=${REY_SEED:-/home/ubuntu/rey/wave12-X02-Q01/build/rey-X02}
BASE=${REY_X02_BASE:-/home/ubuntu/rey/wave12-X02-Q01/build/rey-X02}
RUNTIME=${REY_RUNTIME:-"$ROOT/build/release/v0.3.1/macos-arm64-winruntime/package/rey-v0.3.1-macos-arm64/bin/runtime"}
OUT=${REY_RUN_ALL_OUT:-"$WAVE_ROOT/tests/run-all-$(date -u +%Y%m%dT%H%M%SZ)"}
LOGS="$OUT/logs"
mkdir -p "$LOGS" "$OUT/compiler"

export REY_DRIVER_CACHE=${REY_DRIVER_CACHE:-"$WAVE_ROOT/build/driver-cache"}
export REY_RUNTIME=$RUNTIME
export REY_STD_PATH="$ROOT/std/src"

if [[ -n "${REY_DRIVER:-}" && -x "$REY_DRIVER" ]]; then
    COMPILER=$(cd -- "$(dirname -- "$REY_DRIVER")" && pwd -P)/$(basename -- "$REY_DRIVER")
    printf 'prebuilt compiler: %s\n' "$COMPILER" | tee "$OUT/compiler/source.txt"
else
    unset REY_DRIVER
    if ! COMPILER=$(REY_DRIVER_BUILD_TIME="$OUT/compiler/build.time" \
        REY_DRIVER_BUILD_STDOUT="$OUT/compiler/build.stdout" \
        REY_DRIVER_BUILD_STDERR="$OUT/compiler/build.stderr" \
        rey_resolve_driver "$ROOT" "$SEED" "$OUT/compiler"); then
        cat "$OUT/compiler/build.stdout" "$OUT/compiler/build.stderr" >&2 || true
        exit 1
    fi
    printf 'seed=%s\ncompiler=%s\n' "$SEED" "$COMPILER" >"$OUT/compiler/source.txt"
fi
test -x "$COMPILER"
export REY_DRIVER="$COMPILER"
export REY_ENGINE="$COMPILER"

run_float_gates() {
    sh "$ROOT/tests/v04/native-float-managed/run.sh" "$COMPILER" "$OUT/float-managed"
    sh "$ROOT/tests/v04/float-math/run.sh" "$COMPILER" "$OUT/float-math"
    sh "$ROOT/tests/v04/native-f64/run.sh" "$COMPILER" "$OUT/native-f64-core" --suite core
    sh "$ROOT/tests/v04/native-f64/run.sh" "$COMPILER" "$OUT/native-f64-format" --suite format
    sh "$ROOT/tests/v04/native-float-windows/run.sh" "$COMPILER" "$OUT/native-float-windows"
    sh "$ROOT/tests/v04/native-float-arm64/run.sh" "$COMPILER" "$OUT/native-float-arm64"
}

run_abi_gates() {
    sh "$ROOT/tests/v04/native-callables/run.sh" "$COMPILER" "$OUT/native-callables"

    capture_out="$OUT/native-captures"
    unset REY_TEST_DRIVER
    REY_DRIVER_CACHE="$OUT/driver-proof-cache" \
        sh "$ROOT/tests/v04/native-captures/run.sh" "$COMPILER" "$capture_out" >"$OUT/captures-first.stdout"
    REY_TEST_DRIVER="$capture_out/promotion-driver" REY_DRIVER_CACHE="$OUT/driver-proof-cache" \
        sh "$ROOT/tests/v04/native-captures/run.sh" "$COMPILER" "$capture_out" >"$OUT/captures-prebuilt.stdout"
    cmp -s "$OUT/captures-first.stdout" "$OUT/captures-prebuilt.stdout"
    grep -Fxq 'PASS snapshot captures' "$OUT/captures-prebuilt.stdout"
    python3 - "$capture_out/promotion-driver.time" "$OUT/captures-prebuilt.stdout" "$OUT/driver-reuse.txt" <<'PY'
import re
import sys
from pathlib import Path

timing = Path(sys.argv[1]).read_text(errors="replace")
match = re.search(r"Elapsed \(wall clock\) time .*?:\s*(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)", timing)
if match:
    hours, minutes, seconds = match.groups()
    elapsed = (int(hours or 0) * 3600) + (int(minutes) * 60) + float(seconds)
else:
    elapsed = 0.0
Path(sys.argv[3]).write_text(
    "gate=native-captures\n"
    "first_promotion_driver_build_seconds=%.2f\n" % elapsed
    + "second_run=prebuilt_REY_TEST_DRIVER\n"
    + "pass_output_identical=yes\n"
    + "pass_line=PASS snapshot captures\n"
)
PY

    sh "$ROOT/tests/v04/linux-x64-spec/run.sh" --compiler "$COMPILER" \
        --source "$ROOT" --out "$OUT/examples" --suite examples
    sh "$ROOT/tests/v04/linux-x64-spec/run.sh" --compiler "$COMPILER" \
        --source "$ROOT" --out "$OUT/equality" --suite equality
    sh "$ROOT/tests/v04/linux-x64-spec/run.sh" --compiler "$COMPILER" \
        --source "$ROOT" --out "$OUT/indexed" --suite indexed
}

run_region_gates() {
    sh "$ROOT/scripts/v04-linux-x64-region-gate.sh" "$COMPILER" "$ROOT" "$OUT/r01"
}

run_x02_gate() {
    sh "$ROOT/tests/v04/x64-code-quality/run.sh" "$BASE" "$COMPILER" "$ROOT" \
        "$OUT/x02" --repeats 9
}

run_q01_gate() {
    sh "$ROOT/scripts/v04-package-linux-x64.sh" --self-test --work "$OUT/package-verifier"
}

run_job() {
    local name=$1
    local function_name=$2
    local status=0
    "$function_name" >"$LOGS/$name.log" 2>&1 || status=$?
    printf '%s\n' "$status" >"$LOGS/$name.status"
    return 0
}

wait_job() {
    local name=$1
    local pid=$2
    wait "$pid" || true
    local status
    status=$(cat "$LOGS/$name.status")
    printf '\n=== %s (exit %s) ===\n' "$name" "$status"
    cat "$LOGS/$name.log"
    if [[ "$status" != 0 ]]; then FAILED=1; fi
}

available_mib=$(awk '/MemAvailable:/ { print int($2 / 1024) }' /proc/meminfo 2>/dev/null || printf '0')
cores=$(getconf _NPROCESSORS_ONLN 2>/dev/null || printf '1')
parallel=$(( (available_mib - 16384) / 32768 ))
(( parallel > 3 )) && parallel=3
(( parallel > cores )) && parallel=$cores
(( parallel < 1 )) && parallel=1
printf 'compiler=%s\nseed=%s\navailable_memory_mib=%s\ncores=%s\nmax_parallel=%s\n' \
    "$COMPILER" "$SEED" "$available_mib" "$cores" "$parallel" | tee "$OUT/run-info.txt"

FAILED=0
if [[ -n "$ONLY_GROUP" ]]; then
    run_job "$ONLY_GROUP" "run_${ONLY_GROUP}_gates" & p_only=$!
    wait_job "$ONLY_GROUP" "$p_only"
    if (( FAILED )); then
        printf 'FAIL v0.4 %s gate; see %s\n' "$ONLY_GROUP" "$LOGS" >&2
        exit 1
    fi
    printf 'PASS v0.4 %s gate\n' "$ONLY_GROUP"
    printf 'evidence=%s\n' "$OUT"
    exit 0
fi

if (( parallel >= 3 )); then
    run_job float run_float_gates & p_float=$!
    run_job abi run_abi_gates & p_abi=$!
    run_job region run_region_gates & p_region=$!
    wait_job float "$p_float"
    wait_job abi "$p_abi"
    wait_job region "$p_region"
elif (( parallel == 2 )); then
    run_job float run_float_gates & p_float=$!
    run_job abi run_abi_gates & p_abi=$!
    wait_job float "$p_float"
    wait_job abi "$p_abi"
    run_job region run_region_gates & p_region=$!
    wait_job region "$p_region"
else
    run_job float run_float_gates & p_float=$!
    wait_job float "$p_float"
    run_job abi run_abi_gates & p_abi=$!
    wait_job abi "$p_abi"
    run_job region run_region_gates & p_region=$!
    wait_job region "$p_region"
fi

run_job x02 run_x02_gate & p_x02=$!
run_job q01 run_q01_gate & p_q01=$!
wait_job x02 "$p_x02"
wait_job q01 "$p_q01"

if (( FAILED )); then
    printf 'FAIL v0.4 regression runner; see %s\n' "$LOGS" >&2
    exit 1
fi
printf 'PASS v0.4 regression gates\n'
printf 'evidence=%s\n' "$OUT"

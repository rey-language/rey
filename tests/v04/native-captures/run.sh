#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
    echo 'usage: run.sh REY OUT' >&2
    exit 2
fi
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
REY=$1
case "$REY" in /*) ;; *) REY="$(pwd -P)/$REY" ;; esac
OUT=$2
case "$OUT" in /*) ;; *) OUT="$(pwd -P)/$OUT" ;; esac
RUNTIME_ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../../../runtime-rey" && pwd -P)
test -x "$REY" || { echo "FAIL snapshot captures: compiler is not executable: $REY" >&2; exit 1; }
if [ -e "$OUT" ]; then
    attempt=2
    while [ -e "$OUT/attempt-$attempt" ]; do attempt=$((attempt + 1)); done
    OUT="$OUT/attempt-$attempt"
fi
mkdir -p "$OUT"

build() {
    label=$1
    source=$2
    /usr/bin/time -v timeout --kill-after=30s 1200 "$REY" build "$SCRIPT_DIR/$source" \
        -o "$OUT/$label" --target linux-x64 --managed --regions --runtime-root "$RUNTIME_ROOT" \
        >"$OUT/$label.stdout" 2>"$OUT/$label.time"
}

for case_name in captures promotion; do
    if ! build "$case_name" "$case_name.rey"; then
        echo "FAIL snapshot captures: $case_name fixture did not build" >&2
        tail -n 30 "$OUT/$case_name.time" >&2
        exit 1
    fi
    chmod +x "$OUT/$case_name"
    timeout --kill-after=5s 30 "$OUT/$case_name" >"$OUT/$case_name.run.stdout" 2>"$OUT/$case_name.run.stderr" || {
        echo "FAIL snapshot captures: $case_name fixture failed at runtime" >&2
        cat "$OUT/$case_name.run.stderr" >&2
        exit 1
    }
done
if ! cmp -s "$SCRIPT_DIR/captures.expected" "$OUT/captures.run.stdout"; then
    echo 'FAIL snapshot captures: snapshot results differ' >&2
    diff -u "$SCRIPT_DIR/captures.expected" "$OUT/captures.run.stdout" >&2 || true
    exit 1
fi
if [ -s "$OUT/promotion.run.stdout" ]; then
    echo 'FAIL snapshot captures: promotion fixture wrote unexpected stdout' >&2
    cat "$OUT/promotion.run.stdout" >&2
    exit 1
fi
if build captured-assignment captured-assignment.rey; then
    echo 'FAIL snapshot captures: captured reassignment unexpectedly compiled' >&2
    exit 1
fi
if ! grep -Eiq "mutable capture of 'value'" "$OUT/captured-assignment.time"; then
    echo 'FAIL snapshot captures: captured reassignment lacked its type diagnostic' >&2
    tail -n 20 "$OUT/captured-assignment.time" >&2
    exit 1
fi
printf '%s\n' 'PASS snapshot captures'

#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
    echo 'usage: run.sh REY OUT' >&2
    exit 2
fi

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
REY=${REY_DRIVER:-$1}
case "$REY" in /*) ;; *) REY="$(pwd -P)/$REY" ;; esac
OUT=$2
case "$OUT" in /*) ;; *) OUT="$(pwd -P)/$OUT" ;; esac
test -x "$REY" || { echo "compiler is not executable: $REY" >&2; exit 1; }
mkdir -p "$OUT"

for mode in managed regions; do
    flags='--managed'
    if [ "$mode" = regions ]; then flags='--managed --regions'; fi
    # Intentional word splitting passes the two compiler flags as separate arguments.
    # shellcheck disable=SC2086
    if ! timeout --kill-after=10s 1200 "$REY" build "$SCRIPT_DIR/main.rey" \
        -o "$OUT/$mode" --target linux-x64 $flags >"$OUT/$mode.build.stdout" 2>"$OUT/$mode.build.stderr"; then
        echo "FAIL float managed storage: $mode build failed" >&2
        cat "$OUT/$mode.build.stderr" >&2
        exit 1
    fi
    if ! timeout --kill-after=5s 30 "$OUT/$mode" >"$OUT/$mode.stdout" 2>"$OUT/$mode.stderr"; then
        echo "FAIL float managed storage: $mode executable failed" >&2
        cat "$OUT/$mode.stderr" >&2
        exit 1
    fi
    if ! cmp -s "$SCRIPT_DIR/expected.stdout" "$OUT/$mode.stdout"; then
        echo "FAIL float managed storage: $mode output differs" >&2
        diff -u "$SCRIPT_DIR/expected.stdout" "$OUT/$mode.stdout" >&2 || true
        exit 1
    fi
done

for fixture in \
    "$SCRIPT_DIR/../../conformance/data/float-collections/main.rey" \
    "$SCRIPT_DIR/../../conformance/control/float-vec-iteration/main.rey"; do
    label=$(basename "$(dirname "$fixture")")
    for mode in managed regions; do
        flags='--managed'
        if [ "$mode" = regions ]; then flags='--managed --regions'; fi
        # Intentional word splitting passes the two compiler flags as separate arguments.
        # shellcheck disable=SC2086
        if ! timeout --kill-after=10s 1200 "$REY" build "$fixture" \
            -o "$OUT/$label-$mode" --target linux-x64 $flags >"$OUT/$label-$mode.build.stdout" 2>"$OUT/$label-$mode.build.stderr"; then
            echo "FAIL float managed storage: $label $mode build failed" >&2
            cat "$OUT/$label-$mode.build.stderr" >&2
            exit 1
        fi
        if ! timeout --kill-after=5s 30 "$OUT/$label-$mode" >"$OUT/$label-$mode.stdout" 2>"$OUT/$label-$mode.stderr"; then
            echo "FAIL float managed storage: $label $mode executable failed" >&2
            cat "$OUT/$label-$mode.stderr" >&2
            exit 1
        fi
        if ! cmp -s "$SCRIPT_DIR/$label.expected" "$OUT/$label-$mode.stdout"; then
            echo "FAIL float managed storage: $label $mode output differs" >&2
            diff -u "$SCRIPT_DIR/$label.expected" "$OUT/$label-$mode.stdout" >&2 || true
            exit 1
        fi
    done
done

for mode in managed regions; do
    flags='--managed'
    if [ "$mode" = regions ]; then flags='--managed --regions'; fi
    # Intentional word splitting passes the two compiler flags as separate arguments.
    # shellcheck disable=SC2086
    if ! timeout --kill-after=10s 1200 "$REY" build "$SCRIPT_DIR/../../../examples/numeric-proof/float-ml.rey" \
        -o "$OUT/numeric-proof-$mode" --target linux-x64 $flags >"$OUT/numeric-proof-$mode.build.stdout" 2>"$OUT/numeric-proof-$mode.build.stderr"; then
        echo "FAIL float managed storage: numeric proof $mode build failed" >&2
        cat "$OUT/numeric-proof-$mode.build.stderr" >&2
        exit 1
    fi
    if ! timeout --kill-after=5s 30 "$OUT/numeric-proof-$mode" >"$OUT/numeric-proof-$mode.stdout" 2>"$OUT/numeric-proof-$mode.stderr"; then
        echo "FAIL float managed storage: numeric proof $mode executable failed" >&2
        cat "$OUT/numeric-proof-$mode.stderr" >&2
        exit 1
    fi
    if ! cmp -s "$SCRIPT_DIR/../../../examples/numeric-proof/float-ml.expected" "$OUT/numeric-proof-$mode.stdout"; then
        echo "FAIL float managed storage: numeric proof $mode output differs" >&2
        diff -u "$SCRIPT_DIR/../../../examples/numeric-proof/float-ml.expected" "$OUT/numeric-proof-$mode.stdout" >&2 || true
        exit 1
    fi
done

printf '%s\n' 'PASS float managed storage'

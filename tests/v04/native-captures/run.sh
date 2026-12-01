#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
    echo 'usage: run.sh REY OUT' >&2
    exit 2
fi
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
. "$SCRIPT_DIR/../lib/driver.sh"
REY=${REY_DRIVER:-$1}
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
    case "$source" in /*) source_path=$source ;; *) source_path="$SCRIPT_DIR/$source" ;; esac
    /usr/bin/time -v timeout --kill-after=30s 1200 "$REY" build "$source_path" \
        -o "$OUT/$label" --target linux-x64 --managed --regions --runtime-root "$RUNTIME_ROOT" \
        >"$OUT/$label.stdout" 2>"$OUT/$label.time"
}

if ! build captures captures.rey; then
    echo 'FAIL snapshot captures: captures fixture did not build' >&2
    tail -n 30 "$OUT/captures.time" >&2
    exit 1
fi
chmod +x "$OUT/captures"
timeout --kill-after=5s 30 "$OUT/captures" >"$OUT/captures.run.stdout" 2>"$OUT/captures.run.stderr" || {
    echo 'FAIL snapshot captures: captures fixture failed at runtime' >&2
    cat "$OUT/captures.run.stderr" >&2
    exit 1
}
mkdir -p "$OUT/promotion-src/layout" "$OUT/promotion-src/regions" "$OUT/promotion-src/managed"
cp "$SCRIPT_DIR/promotion.rey" "$OUT/promotion-src/main.rey"
for module in layout regions managed; do
    cp "$RUNTIME_ROOT/$module/main.rey" "$OUT/promotion-src/$module/main.rey"
done
mkdir -p "$OUT/promotion-driver-src"
cp -R "$SCRIPT_DIR/../../../rey-compiler/src/." "$OUT/promotion-driver-src/"
cp "$SCRIPT_DIR/promotion-driver.rey" "$OUT/promotion-driver-src/main.rey"
if ! REY_DRIVER_BUILD_TIMEOUT=1200 REY_DRIVER_BUILD_TIME="$OUT/promotion-driver.time" \
    rey_build_cached_driver "$REY" "$OUT/promotion-driver-src/main.rey" "$OUT/promotion-driver" \
    --target linux-x64 --managed --regions --runtime-root "$RUNTIME_ROOT" \
    >"$OUT/promotion-driver.stdout" 2>"$OUT/promotion-driver.stderr"; then
    echo 'FAIL snapshot captures: promotion test driver did not build' >&2
    cat "$OUT/promotion-driver.stderr" >&2
    exit 1
fi
chmod +x "$OUT/promotion-driver"
timeout --kill-after=5s 180 "$OUT/promotion-driver" "$OUT/promotion-src" >"$OUT/promotion.run.stdout" 2>"$OUT/promotion.run.stderr" || {
    echo 'FAIL snapshot captures: promotion fixture failed in the region runtime' >&2
    cat "$OUT/promotion.run.stderr" >&2
    exit 1
}
if ! cmp -s "$SCRIPT_DIR/captures.expected" "$OUT/captures.run.stdout"; then
    echo 'FAIL snapshot captures: snapshot results differ' >&2
    diff -u "$SCRIPT_DIR/captures.expected" "$OUT/captures.run.stdout" >&2 || true
    exit 1
fi
if ! grep -Fxq 'PASS promotion escape' "$OUT/promotion.run.stdout"; then
    echo 'FAIL snapshot captures: promotion fixture did not report its verified run' >&2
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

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
test -x "$REY" || { echo "FAIL callable ABI: compiler is not executable: $REY" >&2; exit 1; }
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

if ! build calls calls.rey; then
    echo 'FAIL callable ABI: callable fixture did not build' >&2
    tail -n 30 "$OUT/calls.time" >&2
    exit 1
fi
chmod +x "$OUT/calls"
timeout --kill-after=5s 30 "$OUT/calls" >"$OUT/calls.run.stdout" 2>"$OUT/calls.run.stderr" || {
    echo 'FAIL callable ABI: callable fixture failed at runtime' >&2
    cat "$OUT/calls.run.stderr" >&2
    exit 1
}
if ! cmp -s "$SCRIPT_DIR/calls.expected" "$OUT/calls.run.stdout"; then
    echo 'FAIL callable ABI: callable results differ' >&2
    diff -u "$SCRIPT_DIR/calls.expected" "$OUT/calls.run.stdout" >&2 || true
    exit 1
fi
for case_name in wrong-arity wrong-type; do
    if build "$case_name" "$case_name.rey"; then
        echo "FAIL callable ABI: invalid callable case unexpectedly built: $case_name" >&2
        exit 1
    fi
    if ! grep -Eiq 'argument|type|expects' "$OUT/$case_name.time"; then
        echo "FAIL callable ABI: invalid callable case lacked a type diagnostic: $case_name" >&2
        tail -n 20 "$OUT/$case_name.time" >&2
        exit 1
    fi
done
mkdir -p "$OUT/effects-src"
cp -R "$SCRIPT_DIR/../../../rey-compiler/src/." "$OUT/effects-src/"
cp "$SCRIPT_DIR/effects.rey" "$OUT/effects-src/main.rey"
if ! REY_DRIVER_BUILD_TIMEOUT=1200 REY_DRIVER_BUILD_TIME="$OUT/effects.time" \
    rey_build_cached_driver "$REY" "$OUT/effects-src/main.rey" "$OUT/effects" \
    --target linux-x64 --managed --regions --runtime-root "$RUNTIME_ROOT" \
    >"$OUT/effects.stdout" 2>"$OUT/effects.build.stderr"; then
    echo 'FAIL callable ABI: indirect-effect analysis fixture did not build' >&2
    cat "$OUT/effects.build.stderr" >&2
    exit 1
fi
chmod +x "$OUT/effects"
timeout --kill-after=5s 30 "$OUT/effects" >"$OUT/effects.run.stdout" 2>"$OUT/effects.run.stderr" || {
    echo 'FAIL callable ABI: indirect-effect analysis fixture failed' >&2
    cat "$OUT/effects.run.stderr" >&2
    exit 1
}
max_rss_kib=0
for timing in "$OUT"/*.time; do
    rss=$(awk '/Maximum resident set size \(kbytes\):/ { print $6 }' "$timing" | tail -n 1)
    if [ -n "$rss" ] && [ "$rss" -gt "$max_rss_kib" ]; then max_rss_kib=$rss; fi
done
printf '%s\n' "$max_rss_kib" >"$OUT/peak-rss-kib.txt"
printf '%s\n' 'PASS callable ABI'

#!/bin/sh
set -eu

if [ "$#" -lt 4 ]; then
    echo 'usage: run.sh BASE REY SRC OUT --repeats 9' >&2
    exit 2
fi
BASE=$1
REY=$2
SRC=$3
OUT=$4
shift 4
case "$BASE" in /*) ;; *) BASE="$(pwd -P)/$BASE" ;; esac
case "$REY" in /*) ;; *) REY="$(pwd -P)/$REY" ;; esac
case "$SRC" in /*) ;; *) SRC="$(pwd -P)/$SRC" ;; esac
case "$OUT" in /*) ;; *) OUT="$(pwd -P)/$OUT" ;; esac
test -x "$BASE" || { echo "FAIL x64 differential: baseline compiler is not executable: $BASE" >&2; exit 1; }
test -x "$REY" || { echo "FAIL x64 differential: candidate compiler is not executable: $REY" >&2; exit 1; }
test -d "$SRC/rey-compiler" || { echo "FAIL x64 differential: source tree is missing: $SRC" >&2; exit 1; }
if [ -e "$OUT" ] && [ ! -d "$OUT" ]; then
    echo "FAIL x64 differential: output path is not a directory: $OUT" >&2
    exit 1
fi
REPEATS=9
if [ "$#" -ne 2 ] || [ "$1" != "--repeats" ] || [ "$2" != "9" ]; then
    echo 'FAIL x64 differential: this gate requires --repeats 9' >&2
    exit 2
fi
mkdir -p "$OUT"
exec python3 -B "$SRC/tests/v04/x64-code-quality/run.py" \
    --base "$BASE" --rey "$REY" --source "$SRC" --out "$OUT" --repeats "$REPEATS"

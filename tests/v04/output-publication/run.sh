#!/bin/sh
set -eu

if [ "$#" -ne 5 ] || [ "$3" != "--staged" ] || [ "$4" != "--source" ]; then
    echo 'usage: run.sh SEED OUT --staged --source SOURCE' >&2
    exit 2
fi

SEED=$1
OUT=$2
SOURCE=$5
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd -P)
if nice -n 19 timeout --kill-after=30s 25200 python3 -B "$ROOT/tests/v04/output-publication/run.py" \
    "$SEED" "$OUT" --staged --source "$SOURCE"; then
    printf '%s\n' 'PASS output publication'
else
    exit "$?"
fi

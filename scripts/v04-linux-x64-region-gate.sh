#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
exec 3</dev/null
# Forward R01 resume controls such as --from-step, --resume-results and --reuse-bin.
REY_PARALLEL_BUILD=1 exec nice -n 19 timeout --kill-after=30s 28800 python3 -B \
    "$ROOT/tests/v04/checked-allocator/uncapped-repeat-gates.py" --suite r01 "$@"

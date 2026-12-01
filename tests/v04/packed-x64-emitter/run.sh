#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
. "$ROOT/tests/v04/lib/driver.sh"
ENGINE=${REY_DRIVER:-${REY_ENGINE:-"$ROOT/build/release/v0.3.1/macos-arm64-winruntime/package/rey-v0.3.1-macos-arm64/bin/rey"}}
RUNTIME=${REY_RUNTIME:-"$ROOT/build/release/v0.3.1/macos-arm64-winruntime/package/rey-v0.3.1-macos-arm64/bin/runtime"}
test -x "$ENGINE"
test -d "$RUNTIME"
OUT="$ROOT/build/v04/packed-x64-emitter"
mkdir -p "$OUT"
STAGE=$(mktemp -d "$OUT/stage.XXXXXX")
mkdir -p "$STAGE/src"
cp -R "$ROOT/rey-compiler/src/." "$STAGE/src/"
cp "$ROOT/tests/v04/packed-x64-emitter/main.rey" "$STAGE/src/main.rey"
if [ -d "$ROOT/std/src" ]; then
    export REY_STD_PATH="$ROOT/std/src"
fi
rey_build_cached_driver "$ENGINE" "$STAGE/src/main.rey" "$STAGE/packed-x64-emitter-fixture" --runtime-dir "$RUNTIME"
"$STAGE/packed-x64-emitter-fixture"

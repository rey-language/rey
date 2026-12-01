#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
    echo 'usage: run.sh REY OUT' >&2
    exit 2
fi

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
ROOT=$(CDPATH= cd -- "$SCRIPT_DIR/../../.." && pwd -P)
REY=${REY_DRIVER:-$1}
case "$REY" in /*) ;; *) REY="$(pwd -P)/$REY" ;; esac
OUT=$2
case "$OUT" in /*) ;; *) OUT="$(pwd -P)/$OUT" ;; esac
test -x "$REY" || { echo "compiler is not executable: $REY" >&2; exit 1; }
mkdir -p "$OUT"
export REY_STD_PATH="$ROOT/std/src"
OBJDUMP=${LLVM_OBJDUMP:-llvm-objdump}

IMAGE="$OUT/native-float-windows.exe"
ABI_IMAGE="$OUT/native-float-windows-abi.exe"
if ! timeout --kill-after=10s 1200 "$REY" build "$SCRIPT_DIR/main.rey" \
    -o "$IMAGE" --target windows-x64 --managed --regions >"$OUT/build.stdout" 2>"$OUT/build.stderr"; then
    echo 'FAIL native float win-x64: cross build failed' >&2
    cat "$OUT/build.stderr" >&2
    exit 1
fi
if ! timeout --kill-after=10s 1200 "$REY" build "$SCRIPT_DIR/abi.rey" \
    -o "$ABI_IMAGE" --target windows-x64 >"$OUT/abi.build.stdout" 2>"$OUT/abi.build.stderr"; then
    echo 'FAIL native float win-x64: scalar ABI build failed' >&2
    cat "$OUT/abi.build.stderr" >&2
    exit 1
fi
test -x "$IMAGE" || { echo 'FAIL native float win-x64: no PE image was published' >&2; exit 1; }
test -x "$ABI_IMAGE" || { echo 'FAIL native float win-x64: no scalar ABI image was published' >&2; exit 1; }
"$OBJDUMP" -d "$IMAGE" >"$OUT/assembly.txt"
"$OBJDUMP" -d "$ABI_IMAGE" >"$OUT/abi.assembly.txt"
python3 "$SCRIPT_DIR/verify.py" "$IMAGE" "$ABI_IMAGE"

ran=0
case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*|Windows_NT)
    timeout --kill-after=5s 30 "$IMAGE" >"$OUT/run.stdout" 2>"$OUT/run.stderr"
    ran=1
    ;;
    *) if command -v wine >/dev/null 2>&1; then
    timeout --kill-after=5s 60 wine "$IMAGE" >"$OUT/run.stdout" 2>"$OUT/run.stderr"
    ran=1
    fi
    ;;
esac

if [ "$ran" -eq 1 ]; then
    cmp -s "$SCRIPT_DIR/expected.stdout" "$OUT/run.stdout" || {
        echo 'FAIL native float win-x64: runtime output differs' >&2
        diff -u "$SCRIPT_DIR/expected.stdout" "$OUT/run.stdout" >&2 || true
        exit 1
    }
    printf '%s\n' 'PASS native float win-x64 executed'
else
    printf '%s\n' 'PASS native float win-x64 assembly-only'
fi

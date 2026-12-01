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

for target in darwin-arm64 linux-arm64; do
    IMAGE="$OUT/native-float-$target"
    ABI_IMAGE="$OUT/native-float-abi-$target"
    if ! timeout --kill-after=10s 1200 "$REY" build "$SCRIPT_DIR/main.rey" \
        -o "$IMAGE" --target "$target" --managed --regions >"$OUT/$target.build.stdout" 2>"$OUT/$target.build.stderr"; then
        echo "FAIL native float $target: cross build failed" >&2
        cat "$OUT/$target.build.stderr" >&2
        exit 1
    fi
    if ! timeout --kill-after=10s 1200 "$REY" build "$SCRIPT_DIR/abi.rey" \
        -o "$ABI_IMAGE" --target "$target" >"$OUT/$target.abi-build.stdout" 2>"$OUT/$target.abi-build.stderr"; then
        echo "FAIL native float $target: scalar ABI build failed" >&2
        cat "$OUT/$target.abi-build.stderr" >&2
        exit 1
    fi
    test -x "$IMAGE" || { echo "FAIL native float $target: no image was published" >&2; exit 1; }
    test -x "$ABI_IMAGE" || { echo "FAIL native float $target: no scalar ABI image was published" >&2; exit 1; }
    "$OBJDUMP" -d "$IMAGE" >"$OUT/$target.assembly.txt"
    "$OBJDUMP" -d "$ABI_IMAGE" >"$OUT/$target.abi-assembly.txt"
    python3 "$SCRIPT_DIR/verify.py" "$target" "$IMAGE" "$ABI_IMAGE"
done

if [ "$(uname -s)" = "Darwin" ] && [ "$(uname -m)" = "arm64" ]; then
    IMAGE="$OUT/native-float-darwin-arm64"
    if command -v codesign >/dev/null 2>&1; then codesign --sign - --force "$IMAGE"; fi
    timeout --kill-after=5s 30 "$IMAGE" >"$OUT/darwin-arm64.run.stdout" 2>"$OUT/darwin-arm64.run.stderr"
    cmp -s "$SCRIPT_DIR/expected.stdout" "$OUT/darwin-arm64.run.stdout" || {
        echo 'FAIL native float darwin-arm64: runtime output differs' >&2
        diff -u "$SCRIPT_DIR/expected.stdout" "$OUT/darwin-arm64.run.stdout" >&2 || true
        exit 1
    }
    printf '%s\n' 'PASS native float darwin-arm64 executed'
elif [ "$(uname -s)" = "Linux" ] && [ "$(uname -m)" = "aarch64" ]; then
    IMAGE="$OUT/native-float-linux-arm64"
    timeout --kill-after=5s 30 "$IMAGE" >"$OUT/linux-arm64.run.stdout" 2>"$OUT/linux-arm64.run.stderr"
    cmp -s "$SCRIPT_DIR/expected.stdout" "$OUT/linux-arm64.run.stdout" || {
        echo 'FAIL native float linux-arm64: runtime output differs' >&2
        diff -u "$SCRIPT_DIR/expected.stdout" "$OUT/linux-arm64.run.stdout" >&2 || true
        exit 1
    }
    printf '%s\n' 'PASS native float linux-arm64 executed'
elif command -v qemu-aarch64 >/dev/null 2>&1; then
    IMAGE="$OUT/native-float-linux-arm64"
    timeout --kill-after=5s 120 qemu-aarch64 "$IMAGE" >"$OUT/linux-arm64.run.stdout" 2>"$OUT/linux-arm64.run.stderr"
    cmp -s "$SCRIPT_DIR/expected.stdout" "$OUT/linux-arm64.run.stdout" || {
        echo 'FAIL native float linux-arm64: emulated output differs' >&2
        diff -u "$SCRIPT_DIR/expected.stdout" "$OUT/linux-arm64.run.stdout" >&2 || true
        exit 1
    }
    printf '%s\n' 'PASS native float linux-arm64 executed under qemu-aarch64'
else
    printf '%s\n' 'PASS native float darwin-arm64 assembly-only'
    printf '%s\n' 'PASS native float linux-arm64 assembly-only'
fi

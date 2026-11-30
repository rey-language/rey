#!/bin/sh
set -eu

usage() {
    echo 'usage: v04-install-linux-x64.sh --archive FILE --sha256 HASH --prefix DIR' >&2
    exit 2
}

ARCHIVE=
EXPECTED_SHA256=
PREFIX=
while [ "$#" -gt 0 ]; do
    case "$1" in
        --archive)
            [ "$#" -ge 2 ] || usage
            ARCHIVE=$2
            shift 2
            ;;
        --sha256)
            [ "$#" -ge 2 ] || usage
            EXPECTED_SHA256=$2
            shift 2
            ;;
        --prefix)
            [ "$#" -ge 2 ] || usage
            PREFIX=$2
            shift 2
            ;;
        *) usage ;;
    esac
done
[ -n "$ARCHIVE" ] && [ -n "$EXPECTED_SHA256" ] && [ -n "$PREFIX" ] || usage
[ -f "$ARCHIVE" ] || { echo "package archive is missing: $ARCHIVE" >&2; exit 1; }
[ "$(sha256sum "$ARCHIVE" | awk '{print $1}')" = "$EXPECTED_SHA256" ] || {
    echo 'package archive hash does not match the verified hash' >&2
    exit 1
}

CONTENTS=$(tar -tzf "$ARCHIVE")
[ "$CONTENTS" = 'bin/rey' ] || {
    echo 'package must contain exactly bin/rey' >&2
    exit 1
}

mkdir -p "$PREFIX"
STAGE=$(mktemp -d "$PREFIX/.rey-v04-install.XXXXXX")
cleanup() { rm -rf "$STAGE"; }
trap cleanup EXIT HUP INT TERM
tar --no-same-owner --same-permissions -xzf "$ARCHIVE" -C "$STAGE"
[ -f "$STAGE/bin/rey" ] && [ ! -L "$STAGE/bin/rey" ] && [ -x "$STAGE/bin/rey" ] || {
    echo 'archive did not preserve an executable regular bin/rey' >&2
    exit 1
}
mkdir -p "$PREFIX/bin"
mv -f "$STAGE/bin/rey" "$PREFIX/bin/rey"
[ -f "$PREFIX/bin/rey" ] && [ ! -L "$PREFIX/bin/rey" ] && [ -x "$PREFIX/bin/rey" ] || {
    echo 'installed bin/rey is missing executable mode' >&2
    exit 1
}

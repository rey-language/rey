#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
SELF_TEST=0
WORK=
COMPILER=
EVIDENCE=
REVISION=
VERIFY=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --self-test) SELF_TEST=1; shift ;;
        --work) [ "$#" -ge 2 ] || { echo 'missing --work directory' >&2; exit 2; }; WORK=$2; shift 2 ;;
        --compiler) [ "$#" -ge 2 ] || { echo 'missing --compiler file' >&2; exit 2; }; COMPILER=$2; shift 2 ;;
        --evidence) [ "$#" -ge 2 ] || { echo 'missing --evidence directory' >&2; exit 2; }; EVIDENCE=$2; shift 2 ;;
        --revision) [ "$#" -ge 2 ] || { echo 'missing --revision value' >&2; exit 2; }; REVISION=$2; shift 2 ;;
        --verify) VERIFY=1; shift ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
done

if [ "$SELF_TEST" -eq 1 ]; then
    [ -n "$WORK" ] && [ -z "$COMPILER$EVIDENCE$REVISION" ] && [ "$VERIFY" -eq 0 ] || {
        echo '--self-test accepts only --work' >&2
        exit 2
    }
    case "$WORK" in /*) ;; *) WORK="$(pwd -P)/$WORK" ;; esac
    mkdir -p "$WORK"
    [ -d "$WORK" ] && [ -z "$(ls -A "$WORK")" ] || {
        echo "self-test work directory must be empty: $WORK" >&2
        exit 1
    }
    exec python3 -B "$ROOT/tests/v04/linux-x64-release/self-test.py" --source "$ROOT" --work "$WORK"
fi

[ "$VERIFY" -eq 1 ] && [ -n "$COMPILER" ] && [ -n "$EVIDENCE" ] && [ -n "$REVISION" ] && [ -z "$WORK" ] || {
    echo 'usage: v04-package-linux-x64.sh --compiler REY --evidence WORK --revision REV --verify' >&2
    exit 2
}
case "$COMPILER" in /*) ;; *) COMPILER="$(pwd -P)/$COMPILER" ;; esac
case "$EVIDENCE" in /*) ;; *) EVIDENCE="$(pwd -P)/$EVIDENCE" ;; esac
test -x "$COMPILER" || { echo "compiler is not executable: $COMPILER" >&2; exit 1; }
test -d "$EVIDENCE/release-evidence" || { echo 'missing release-evidence directory' >&2; exit 1; }
PACKAGE="$EVIDENCE/package"
mkdir -p "$PACKAGE"
[ -z "$(ls -A "$PACKAGE")" ] || { echo "package output must be fresh and empty: $PACKAGE" >&2; exit 1; }
python3 -B "$ROOT/scripts/v04-release-readiness.py" --linux-x64 \
    --source "$ROOT" --compiler "$COMPILER" --evidence "$EVIDENCE/release-evidence" \
    --revision "$REVISION" --report "$PACKAGE/readiness.json"

ARCHIVE="$PACKAGE/rey-v0.4.0-linux-x64.tar.gz"
python3 -B - "$COMPILER" "$ARCHIVE" <<'PY'
import hashlib
import os
import sys
import tarfile
from pathlib import Path

compiler, archive = map(Path, sys.argv[1:])
if not os.access(compiler, os.X_OK):
    raise SystemExit("candidate compiler is not executable")
with tarfile.open(archive, "w:gz", format=tarfile.GNU_FORMAT) as output:
    item = tarfile.TarInfo("bin/rey")
    item.size = compiler.stat().st_size
    item.mode = 0o755
    item.mtime = 0
    item.uid = 0
    item.gid = 0
    item.uname = ""
    item.gname = ""
    with compiler.open("rb") as source:
        output.addfile(item, source)
with tarfile.open(archive, "r:gz") as package:
    members = package.getmembers()
    if len(members) != 1 or members[0].name != "bin/rey" or not members[0].isfile():
        raise SystemExit("package archive must contain exactly one regular file: bin/rey")
    if members[0].mode & 0o111 == 0:
        raise SystemExit("package archive did not preserve executable mode")
    data = package.extractfile(members[0]).read()
    if hashlib.sha256(data).digest() != hashlib.sha256(compiler.read_bytes()).digest():
        raise SystemExit("package binary differs from the evidence-verified compiler")
PY

ARCHIVE_SHA256=$(sha256sum "$ARCHIVE" | awk '{print $1}')
sh "$ROOT/scripts/v04-install-linux-x64.sh" --archive "$ARCHIVE" \
    --sha256 "$ARCHIVE_SHA256" --prefix "$PACKAGE/installed"
cmp -s "$COMPILER" "$PACKAGE/installed/bin/rey" || { echo 'installed tool differs from the verified compiler' >&2; exit 1; }
[ "$(sha256sum "$COMPILER" | awk '{print $1}')" = "$(sha256sum "$PACKAGE/installed/bin/rey" | awk '{print $1}')" ] || {
    echo 'installed tool hash differs from the verified compiler' >&2
    exit 1
}
printf 'PASS package verifier\n'

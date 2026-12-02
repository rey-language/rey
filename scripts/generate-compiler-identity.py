#!/usr/bin/env python3
"""Embed a deterministic digest of the compiler sources in a staged build."""

import argparse
import hashlib
from pathlib import Path

MARKER = b"__REY_COMPILER_SOURCE_IDENTITY__"


def add_field(digest, value: bytes) -> None:
    digest.update(len(value).to_bytes(8, "big"))
    digest.update(value)


def compiler_digest(source_root: Path, driver: Path, identity_module: Path) -> str:
    source_root = source_root.resolve(strict=True)
    driver = driver.resolve(strict=True)
    identity_module = identity_module.resolve(strict=True)
    files = []
    for path in source_root.rglob("*.rey"):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"compiler source is not a regular file: {path}")
        relative = path.relative_to(source_root).as_posix()
        files.append(("src/" + relative, path.read_bytes()))
    files.append(("native-main.rey", driver.read_bytes()))
    files.sort(key=lambda item: item[0].encode("utf-8"))

    digest = hashlib.sha256()
    add_field(digest, b"rey-compiler-source-identity-v1")
    for name, content in files:
        add_field(digest, name.encode("utf-8"))
        add_field(digest, content)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--driver", required=True, type=Path)
    parser.add_argument("--identity-module", required=True, type=Path)
    args = parser.parse_args()

    try:
        module = args.identity_module.read_bytes()
        if module.count(MARKER) != 1:
            raise ValueError("identity module must contain its source identity marker exactly once")
        identity = compiler_digest(args.source_root, args.driver, args.identity_module)
        args.identity_module.write_bytes(module.replace(MARKER, identity.encode("ascii")))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(identity)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

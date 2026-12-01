# Rey v0.4.0 — Linux x86-64

This package contains the standalone Linux x86-64 compiler binary, its license,
and `SHA256SUMS`. The compiler is a statically linked ELF executable. It does
not need clang or LLVM to compile Rey programs.

## Install

```sh
sha256sum -c rey-v0.4.0-linux-x64.tar.gz.sha256
tar -xzf rey-v0.4.0-linux-x64.tar.gz
cd rey-v0.4.0-linux-x64
sha256sum -c SHA256SUMS
mkdir -p "$HOME/.local/bin"
install -m 0755 rey "$HOME/.local/bin/rey"
```

Build and run a program:

```sh
rey build hello.rey -o hello
./hello
```

The packaged compiler's embedded `--version` label still says `rey 0.3.1`;
the v0.4.0 identity and provenance are bound by the package checksums and the
bootstrap records in `RELEASE-NOTES-v0.4.0.md`. The section 7 peak-memory gate
did not pass.

The release directory's `rey-v0.4.0-linux-x64.tar.gz.sha256` sidecar contains
the archive checksum. This is a Linux x86-64 package; v0.4.0 has no macOS or
Windows executable.

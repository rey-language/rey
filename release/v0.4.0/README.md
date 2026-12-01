# Rey v0.4.0 — Linux x86-64

This archive contains the existing Wave 14 S2 compiler image, its license, and `SHA256SUMS`. The compiler is a statically linked ELF executable. It emits native Linux x86-64 programs without LLVM, Clang, or an external linker.

## Verify and install

```sh
sha256sum -c rey-v0.4.0-linux-x64.tar.gz.sha256
tar -xzf rey-v0.4.0-linux-x64.tar.gz
cd rey-v0.4.0-linux-x64
sha256sum -c SHA256SUMS
mkdir -p "$HOME/.local/bin"
install -m 0755 rey "$HOME/.local/bin/rey"
```

Add `$HOME/.local/bin` to `PATH` if needed.

## Build and run

```sh
rey build hello.rey -o hello --target linux-x64 --regions --managed
./hello
```

The compiler requires a source path, `-o OUTPUT`, and `--target`. This v0.4.0 package targets Linux x86-64. Its compiler image is the existing Wave 14 S2 build; only packaging and documentation changed for this release.

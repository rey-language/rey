# Development and bootstrap environment

This document describes the v0.4 compiler tracks and the released Linux x86-64 package.

## Compiler tracks

- `compiler/v1/` is the Rust reference interpreter and legacy bootstrap seed.
- `rey-compiler/main.rey` is the seed-compatible compiler path. It retains the earlier LLVM/Clang bridge and C runtime.
- `rey-compiler/native-main.rey` is the self-hosted direct native driver used for v0.4.0. It emits Linux x86-64 machine code and ELF images without LLVM, Clang, an assembler, or an external linker for generated programs.

## v0.4.0 package

The v0.4.0 package is [`release/v0.4.0/`](../release/v0.4.0/) and targets Linux x86-64. It contains the existing Wave 14 S2 compiler image; release packaging reused that executable and did not rebuild it. Install and verification steps are in the [release notes](../releases/v0.4.0.md).

Build a managed program with the packaged compiler:

```sh
rey build examples/basic/hello.rey -o /tmp/rey-hello --target linux-x64 --regions --managed
/tmp/rey-hello
```

Compiler target names and source backends for other platforms are not release packages or platform qualification. See the [native coverage ledger](V0.4-LINUX-X64-SURFACE.md) for current Linux x86-64 coverage and named gaps.

## Bootstrap

[`scripts/v04-selfhost-linux-x64.sh`](../scripts/v04-selfhost-linux-x64.sh) records the development seed-to-native build path. It requires a v0.3.1 seed and its matching runtime directory, supplied through `SEED` and `SEED_RUNTIME_DIR`; `THROUGH=s1` stops after the first direct-native stage. This script is a compiler build workflow, not part of package installation.

[`scripts/bootstrap.sh`](../scripts/bootstrap.sh) and [`BOOTSTRAP.md`](BOOTSTRAP.md) cover the seed-compatible verification path. That path uses Rust and Clang during bootstrap and is separate from the v0.4 direct native backend.

## Current source of truth

- [Language specification](../SPEC.md) and [syntax guide](../syntax.md)
- [Release notes](../releases/v0.4.0.md)
- [Release readiness](V0.4-RELEASE-READINESS.md)
- [Compiler architecture](../ARCHITECTURE.md)

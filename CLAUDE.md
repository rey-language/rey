# Rey project notes

Rey v0.4.0 is released for Linux x86-64. The compiler is written in Rey and emits ELF executables directly. Managed values use compiler-inferred regions and escape promotion.

## Compiler tracks

- `rey-compiler/native-main.rey` is the self-hosted direct native compiler used by v0.4.0.
- `rey-compiler/main.rey` is the legacy seed-compatible path and retains the LLVM/Clang bridge and C runtime.
- `compiler/v1/` is the historical Rust reference interpreter and bootstrap seed.

Do not describe the legacy path as the current v0.4 backend. The v0.4.0 package reuses the existing Wave 14 S2 compiler at `release/v0.4.0/rey`; release packaging does not rebuild it.

## Current references

- [`README.md`](README.md): install and use the released package.
- [`SPEC.md`](SPEC.md) and [`syntax.md`](syntax.md): current language contract and syntax/API reference.
- [`docs/V0.4-RELEASE-READINESS.md`](docs/V0.4-RELEASE-READINESS.md): package and validation scope.
- [`docs/V0.4-LINUX-X64-SURFACE.md`](docs/V0.4-LINUX-X64-SURFACE.md): current native coverage and named gaps.
- [`releases/v0.4.0.md`](releases/v0.4.0.md): release notes, benchmark results, checksums, and known limitations.
- [`docs/README.md`](docs/README.md): distinguishes current release docs from historical engineering records.

## Development notes

The v0.4 direct path writes Linux x86-64 machine code and ELF images without LLVM, Clang, an assembler, or an external linker. Region placement and promotion are described in [`docs/V0.4-REGION-MEMORY-CONTRACT.md`](docs/V0.4-REGION-MEMORY-CONTRACT.md). Dated implementation logs in `CHANGELOG.md` and `docs/` are historical snapshots; consult release readiness and the current SPEC before treating an old status or measurement as current.

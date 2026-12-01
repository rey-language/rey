# Rey compiler

The v0.4.0 compiler is written in Rey and targets Linux x86-64. It emits native ELF executables directly. The repository retains separate drivers for the released native path and older seed-compatible tooling.

## Entry points

| File | Role | Backend |
| --- | --- | --- |
| `native-main.rey` | v0.4.0 self-hosted native compiler | Direct Rey machine-code and ELF image writers |
| `main.rey` | Legacy seed-compatible compiler and transition bootstrap path | LLVM IR and Clang bridge with the C runtime |
| `ir-main.rey` | IR-focused compiler and tooling driver | IR evaluation/emission and native image writers |

The released Linux x86-64 path supports managed values and inferred region placement. The [coverage ledger](../docs/V0.4-LINUX-X64-SURFACE.md) lists current positive anchors and named gaps. Other target writers in the source tree do not imply v0.4.0 release packages.

## Memory management

The production managed path uses compiler-inferred regions, conservative placement for uncertain lifetimes, and promotion for values that escape shorter-lived regions. It does not use tracing collection or reference counting. See the [region memory contract](../docs/V0.4-REGION-MEMORY-CONTRACT.md).

## Package and bootstrap

The v0.4.0 package in [`../release/v0.4.0/`](../release/v0.4.0/) reuses the existing Wave 14 S2 compiler binary. The release build did not rebuild the compiler. Install instructions are in the [release notes](../releases/v0.4.0.md).

[`scripts/v04-selfhost-linux-x64.sh`](../scripts/v04-selfhost-linux-x64.sh) records the development seed-to-native build path. The root [`scripts/bootstrap.sh`](../scripts/bootstrap.sh) and [`docs/BOOTSTRAP.md`](../docs/BOOTSTRAP.md) describe the older seed-compatible path; neither is the v0.4.0 package installation flow.

For language behavior, use [`SPEC.md`](../SPEC.md) and [`syntax.md`](../syntax.md). For compiler work, see the [architecture](../ARCHITECTURE.md), [contributor guide](../CONTRIBUTING.md), and [release readiness](../docs/V0.4-RELEASE-READINESS.md).

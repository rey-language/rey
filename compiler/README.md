# Rust bootstrap and reference interpreter

`compiler/v1/` contains the Rust `rey-v0` interpreter used as a semantic reference and as a bootstrap seed for the Rey-written compiler. It is not the v0.4 production native backend.

The seed compiler in `rey-compiler/main.rey` retains the legacy LLVM/Clang route. The v0.4 native compiler is driven by `rey-compiler/native-main.rey` and emits machine code and executable images directly in Rey. Its bootstrap and release gates are tracked in [the v0.4 readiness notes](../docs/V0.4-RELEASE-READINESS.md).

See [the native bootstrap notes](../docs/BOOTSTRAP.md) for the seed-compatible path and [`rey-compiler/README.md`](../rey-compiler/README.md) for the compiler entrypoints.

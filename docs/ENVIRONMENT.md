# Development and bootstrap environment

This document describes the current compiler tracks and their build boundaries. It replaces the machine-specific v0.3 environment notes previously kept here.

## Compiler tracks

- `compiler/v1/` is the Rust reference interpreter and bootstrap seed.
- `rey-compiler/main.rey` is the seed-compatible compiler path. It retains the older LLVM/Clang bridge and C runtime.
- `rey-compiler/native-main.rey` is the v0.4 direct native driver. It emits machine code and native image formats from Rey without invoking LLVM, Clang, an assembler, or an external linker for generated programs.

The v0.4 Linux x86-64 emitter currently handles a scalar subset. Managed-region lowering and broader source coverage remain incomplete for that target. Cross-target image generation is not a substitute for native platform validation.

## Bootstrap

The v0.4 native stage script is [`scripts/v04-selfhost-linux-x64.sh`](../scripts/v04-selfhost-linux-x64.sh). It requires an executable v0.3.1 seed and its matching runtime directory, supplied through `SEED` and `SEED_RUNTIME_DIR`. `THROUGH=s1` stops after the first direct-native stage; the default attempts the full chain. The complete self-host fixed point and clean release bootstrap are not yet established.

[`scripts/bootstrap.sh`](../scripts/bootstrap.sh) and [`docs/BOOTSTRAP.md`](BOOTSTRAP.md) cover the seed-compatible verification path. That path still uses Rust and Clang during bootstrap and must not be described as the v0.4 direct native backend.

## Current source of truth

- [Language specification](../SPEC.md) and [syntax guide](../syntax.md)
- [v0.4 execution plan](V0.4-EXECUTION-PLAN.md)
- [v0.4 release readiness](V0.4-RELEASE-READINESS.md)
- [Compiler architecture](../ARCHITECTURE.md)

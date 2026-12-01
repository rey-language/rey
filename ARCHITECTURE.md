# Rey compiler architecture

Rey has a transition compiler path and a direct native path. Both compiler drivers and their limits are kept explicit while v0.4 moves through bootstrap and release validation.

## v0.4 native path

```text
.rey source
    -> lexer, parser, module graph and type checker
    -> typed IR and control-flow lowering
    -> verification, lifetime analysis and region placement
    -> ARM64 or x86-64 machine-code emission in Rey
    -> Mach-O, ELF or PE image writer in Rey
```

The native driver is [`rey-compiler/native-main.rey`](rey-compiler/native-main.rey). It uses the compiler modules under `rey-compiler/src/` and the Rey runtime under `runtime-rey/`. The native backend writes machine code and executable images directly; generated programs do not pass through an LLVM IR/Clang bridge or an external linker.

The Linux x86-64 emitter is implemented in `rey-compiler/src/native/x64/` and currently covers a scalar subset. Other target writers and ARM64 paths are at different validation stages. Cross-output generation is not by itself a release platform pass; see [v0.4 release readiness](docs/V0.4-RELEASE-READINESS.md).

## Managed memory

The current production managed path uses compiler-inferred regions. Allocations with established short lifetimes are grouped into invocation or iteration regions; escaping values are promoted or placed in longer-lived storage. Uncertain lifetimes use conservative storage. The path does not rely on tracing collection, GC safepoints, or reference counting.

The compiler's placement, promotion, runtime, and safety rules are described in the [region memory contract](docs/V0.4-REGION-MEMORY-CONTRACT.md) and [region validation record](docs/V0.4-REGION-VALIDATION.md).

## Bootstrap and legacy path

`rey-compiler/main.rey` is the legacy seed-compatible compiler driver. It still includes the LLVM/Clang bridge and is used by the transition bootstrap tooling. It is not the v0.4 production native backend. The direct native driver is `native-main.rey`.

The v0.4 Linux x86-64 self-host script starts from a pinned v0.3.1 seed, then builds successive native compiler stages. A reproducible fixed point and the full release gates are still pending. See [`scripts/v04-selfhost-linux-x64.sh`](scripts/v04-selfhost-linux-x64.sh), [the v0.4 execution plan](docs/V0.4-EXECUTION-PLAN.md), and [bootstrap notes](docs/BOOTSTRAP.md).

## Language references

- [Syntax guide](syntax.md)
- [Language specification](SPEC.md)
- [Compiler source and current entrypoints](rey-compiler/README.md)
- [Contributing guide](CONTRIBUTING.md)

# Rey compiler

The compiler is implemented in Rey. The repository currently keeps a legacy bootstrap-compatible driver alongside the v0.4 direct native driver.

## Entry points

| File | Role | Backend |
| --- | --- | --- |
| `main.rey` | v0.3.1 seed-compatible compiler and transition bootstrap path | Legacy LLVM IR and Clang bridge with the C runtime |
| `native-main.rey` | v0.4 native compiler driver | Direct Rey machine-code and executable-image writers |
| `ir-main.rey` | IR-focused compiler and tooling driver | IR evaluation/emission and native image writers |

The v0.4 native path runs source through the lexer, parser, module loader, type checker, typed IR, verification, and target lowering. Its native backend does not route generated code through LLVM, Clang, an assembler, or an external linker.

The Linux x86-64 emitter currently supports a scalar subset. Region-managed aggregates and broader language coverage remain incomplete on that target. The compiler and release status are tracked in [v0.4 release readiness](../docs/V0.4-RELEASE-READINESS.md).

## Memory management

The production managed path uses compiler-inferred regions, conservative placement for uncertain lifetimes, and promotion for values that escape short-lived regions. The current path does not use tracing collection or reference counting. See the [region memory contract](../docs/V0.4-REGION-MEMORY-CONTRACT.md).

## Bootstrap status

The native compiler source is staged and compiled through a pinned v0.3.1 seed by [`scripts/v04-selfhost-linux-x64.sh`](../scripts/v04-selfhost-linux-x64.sh). The complete self-host fixed-point and release gates remain in progress. The root `scripts/bootstrap.sh` and `docs/BOOTSTRAP.md` describe the older seed-compatible path; they are not evidence that the v0.4 native release is complete.

For language behavior, use [`SPEC.md`](../SPEC.md) and [`syntax.md`](../syntax.md). For compiler work, start with the [execution plan](../docs/V0.4-EXECUTION-PLAN.md) and the contracts linked from it.

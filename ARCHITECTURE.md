# Rey Native Compiler Architecture

This document describes the v0.4 native CLI in `rey-compiler/native-main.rey`. The older `rey-compiler/main.rey` and `rey-compiler/src/codegen/` LLVM path is separate legacy tooling; it is not the pipeline documented here.

## Native build flow

```text
source files + embedded runtime/stdlib
             │
             ▼
frontend graph → lexer/parser → checked program
             │
             ▼
typed IR lowering → managed linking, region placement, completion, verification
             │
             ▼
native x64 encoder → Linux ELF image writer → executable file
```

The native compiler reads the entry source and its imports, checks the source graph, lowers it to typed IR, applies managed runtime and region passes when requested, verifies the result, and emits a target image. For Linux x64, Rey encodes the machine instructions and writes an ELF executable directly; the native build command does not call Clang or a system linker. Managed runtime source is embedded in the compiler binary. `--runtime-root` is an explicit development override.

## Native CLI

Build a managed Linux x64 executable with:

```sh
rey build examples/basic/hello.rey -o /tmp/hello --target linux-x64 --regions --managed
/tmp/hello
```

The command has the form `rey build SOURCE -o OUTPUT --target TARGET`. The generated file is run as an operating-system executable. `--managed` enables managed value lowering; `--regions` enables inferred regions and promotion. The compiler's `--help` output lists the target names and development options.

## Main components

| Component | Role |
|-----------|------|
| `rey-compiler/native-main.rey` | Parses the native CLI, selects the target and pipeline, and writes the output image. |
| `rey-compiler/src/frontend/` | Resolves source files and imports, lexes and parses Rey source, and attaches source locations. |
| `rey-compiler/src/typecheck/` | Checks declarations, expressions, calls, aggregates, control flow, and captures; returns checked program metadata. |
| `rey-compiler/src/ir/` | Defines and verifies typed IR; lowers source expressions and statements, links managed runtime hooks, and performs region/lifetime work. |
| `rey-compiler/src/native/x64/` | Encodes Linux x64 instructions and resolves local branches and calls. |
| `rey-compiler/src/native/image/x64/` | Writes the Linux x64 ELF executable image. |
| `runtime-rey/` | Provides Rey source for managed containers, strings, regions, I/O, and host operations. |

These modules are shared by the native compiler source and are compiled into the native executable. They do not describe the separate legacy LLVM pipeline.

## Managed values and regions

Managed aggregate values carry checked layout information into IR lowering. The runtime supplies operations for strings, vectors, maps, tagged values, and managed references. The compiler uses the checked layouts when it constructs values, loads fields, indexes containers, and connects runtime hooks.

With `--regions`, analysis assigns managed allocations to inferred lifetimes and emits promotion where a reference must outlive its source region. This is a compiler/runtime memory strategy; it does not imply that every language family or target has complete native conformance. Current positive and negative anchors are listed in the [Linux x64 native surface](V0.4-LINUX-X64-SURFACE.md).

## Verification

The SPEC ledger lint checks normative section inventory, fixture paths, named gaps, and the frozen stdout bytes for the four tracked examples. The native examples suite compiles each source with the managed Linux x64 command, executes the emitted file directly, checks exit status and exact stdout, and records hashes and raw process output. Give each run a fresh output directory:

```sh
sh tests/v04/linux-x64-spec/run.sh --lint --source . --out /tmp/rey-spec-lint
sh tests/v04/linux-x64-spec/run.sh --compiler ./rey --source . --out /tmp/rey-examples --suite examples
```

Passing the examples suite is focused evidence for those four programs. It is not a complete SPEC, multi-target, bootstrap, or package qualification. The current release target, package, and known limits are recorded in [`docs/V0.4-RELEASE-READINESS.md`](docs/V0.4-RELEASE-READINESS.md).

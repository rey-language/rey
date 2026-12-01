# Contributing to Rey

Rey is a language and compiler project with an unreleased v0.4 source line. Contributions to the language, compiler, runtime, tests, and documentation are welcome.

## Start here

Read the current [language specification](SPEC.md), [syntax guide](syntax.md), and the relevant [v0.4 execution plan](docs/V0.4-EXECUTION-PLAN.md) or contract before changing behavior. The [release readiness notes](docs/V0.4-RELEASE-READINESS.md) list known coverage and packaging limits.

The compiler source is under `rey-compiler/`; the direct v0.4 driver is `native-main.rey`. `main.rey` remains a legacy seed-compatible driver with the LLVM/Clang bridge. The Rust interpreter under `compiler/v1/` is used as a reference and bootstrap seed, not as the v0.4 native backend.

## Make a change

- Keep implemented syntax aligned with `syntax.md` and compiler fixtures; treat `SPEC.md` as the versioned v0.3 baseline.
- Add or update focused fixtures under `tests/conformance/`, `tests/native-typecheck/`, or the relevant `tests/v04/` area.
- For memory or backend changes, update the owning contract and validation record.
- Keep unsupported cases explicit; do not describe cross-generated images as native platform passes.
- Avoid changing pinned v0.3.1 seed expectations in test scripts unless the seed contract itself is intentionally revised.

The v0.4 Linux x86-64 self-host path is documented in [`scripts/v04-selfhost-linux-x64.sh`](scripts/v04-selfhost-linux-x64.sh). It requires a matching v0.3.1 seed and runtime and can be resource-intensive. The full bootstrap and release gates are still in progress; use the specific validation command named by the contract or fixture you change.

## Source layout

- `rey-compiler/src/lexer/`, `parser/`, `frontend/`, and `typecheck/` — source frontend and module graph
- `rey-compiler/src/ir/` — typed IR, lowering, verification, memory analysis, and optimization
- `rey-compiler/src/native/` — ARM64/x86-64 machine code and executable image writers
- `runtime-rey/` — native runtime, region, platform, and container code
- `tests/conformance/` and `tests/v04/` — language and compiler fixtures
- `docs/V0.4-*-CONTRACT.md` — behavior contracts and focused validation records

## Style and commits

Follow the surrounding Rey style: camelCase functions and fields, PascalCase types, and explicit types where they clarify IR or runtime boundaries. Keep comments focused on invariants and non-obvious decisions.

Use one logical change per commit with a short imperative subject, for example:

```text
docs: clarify native backend status
fix(ir): preserve region placement across promotion
feat(parser): support grouped imports
```

Describe the reason and validation evidence in the commit body when the subject is not enough.

## Architecture constraints

- The direct v0.4 native path emits machine code and images in Rey; do not route it through LLVM, Clang, an assembler, or an external linker.
- Managed values use compiler-inferred regions and safe promotion. Uncertain lifetimes must use conservative storage.
- Keep target support and test evidence precise. Linux x86-64 currently covers a scalar subset, and release readiness still requires native platform and package evidence.
- The legacy `main.rey` bridge and pinned v0.3.1 seed are bootstrap compatibility tools, not evidence for the direct backend.

# Rey roadmap

## Current milestone: v0.4.0 (unreleased)

The v0.4 source line is under active development. Rey's compiler is written in Rey and includes direct native code generation, typed IR, and compiler-inferred region memory management. The v0.4 package has not been released; the latest published compiler remains v0.3.1.

Current work is focused on:

- completing a reproducible self-host chain and full source coverage;
- validating native builds and runs on each release platform;
- finishing package installation and bootstrap evidence;
- recording matched benchmark data and remaining limitations.

The Linux x86-64 backend currently covers a scalar subset. Region-managed aggregates and broad source coverage are not complete on that target. See [release readiness](docs/V0.4-RELEASE-READINESS.md) for the release gates and [the execution plan](docs/V0.4-EXECUTION-PLAN.md) for implementation detail.

## Language and compiler direction

- Keep syntax and semantics defined by [`SPEC.md`](SPEC.md) and tested in the conformance fixtures.
- Continue direct ARM64 and x86-64 code generation and native image writing in Rey.
- Use inferred regions and conservative promotion for managed values; uncertain lifetimes must remain safe.
- Complete bootstrap, platform, and package gates before declaring v0.4 released.

Future proposals are tracked in the execution plan and are not current language features unless they are present in the specification and supported by compiler tests.

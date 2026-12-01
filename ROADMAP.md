# Rey v0.4 Roadmap

Rey v0.4 is developing a native compiler and runtime written in Rey. The current qualified native execution scope is Linux x64; other target names in the CLI do not establish platform qualification. The v0.4 release remains unqualified.

## Current position

Completed work includes direct Linux x64 executable emission, typed and managed IR, checked runtime layouts, inferred regions and promotion, binary64 formatting, native callable values, and snapshot captures. Wave 9 / S02 fixes the tracked examples and documents the native build interface.

The four example outputs and current SPEC anchors are recorded in [`docs/V0.4-LINUX-X64-SURFACE.md`](docs/V0.4-LINUX-X64-SURFACE.md). The examples suite builds each source with the native compiler and executes the output directly.

## Next planned slices

| Wave | Work | Acceptance focus |
|------|------|------------------|
| 10 / S03 | Recursive value equality | Structural tuple and tagged payload equality; reference identity at reference leaves; float equality at scalar leaves. |
| 11 / S04 | Indexed compound assignment | Evaluate each lvalue base and index once, preserve write barriers, and keep bounds, overflow, and zero checks. |
| 12 / X02 and Q01 | Measure one x64 code-generation change and prepare Linux x64 packaging | Keep or reject the candidate policy from measured results; package only a hash-matched proven compiler. |
| 13 / F01 | Complete Linux x64 float support | Add f64 to managed storage, pure-Rey float math, and a fixed numeric proof program. |
| 14 / Q02 | Qualify a final Linux x64 binary | Reproduce the required bootstrap, native correctness, performance, provenance, and package evidence. |

The native implementation contracts and broader execution context are in [`docs/V0.4-EXECUTION-PLAN.md`](docs/V0.4-EXECUTION-PLAN.md).

## Qualification still ahead

- The normal seed-to-S1-to-S2-to-S3 chain must complete with clean producer exits and byte-identical S2/S3 output.
- The required native SPEC, region, teardown, ABI, and output-publication suites must pass on the frozen release candidate.
- Linux x64 performance and resource budgets need current measurements.
- The package must contain the same verified binary and pass the isolated install checks.
- Other operating systems and CPU targets need their own current native execution evidence.

The examples suite is a focused source and CLI check. It does not establish those release gates or complete language conformance.

## Longer-term work

Future work includes broader native SPEC coverage, measured compiler and runtime optimization, additional platform backends, and distribution tooling. Each item needs a scoped acceptance gate and current execution evidence before it becomes a product claim.

## Not currently claimed

- Complete SPEC conformance.
- A normal three-stage fixed point or a release-ready package.
- Performance parity with C, C++, Rust, Zig, or Go.
- Native qualification for every target accepted by the CLI.

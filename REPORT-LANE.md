# Rey v0.4.1 Wave 1 — G1 harness lane report

## Findings

1. **Fixed (c0113f4):** Set the mixed six-sample compile-time gate to `< 13.0 s`; the code comment records Misbah's 2 Dec 2026 decision that 10 s is not a hard gate and roughly 11–13 s is acceptable.
2. **Fixed (c0113f4):** Evidence reports all six labeled compile-time samples, the mixed median, and the managed-only median separately.
3. **Fixed (c0113f4):** Timeout handling now retains phase events and reports the last phase reached with the timeout evidence.
4. **Fixed (c0113f4):** `cache-reuse` requires `REY_PHASE phase=runtime-artifact-hit` on the edited managed build, in addition to image-cache checks.
5. **Fixed (c0113f4):** `cache-invalidation` asserts nonzero trap status and expected pre-trap output, constructs and reads the layout struct, tests import rebinding, and corrupts the inner image while recomputing its outer record checksum before requiring clean miss, repair, and a subsequent hit.
6. **Fixed (c0113f4):** Darwin x64 cache-key separation uses the small scalar fixture, checks distinct Linux/Darwin keys, and verifies Mach-O x86_64 CPU type; managed trap and corruption checks remain Linux-only.
7. **Fixed (c0113f4):** Acceptance build timings do not enable retention profiling and remove `REY_MEM_STATS` plus all `REY_ALLOCATOR_*` variables from speed-run environments.
8. **Fixed (c0113f4):** Lexer parity compilers now use identical source and flags; evidence records fixture compile time, scanner execution time, and backend phase events and duration separately.

## Correctness risks

- No compiler build or G1 gate run was performed. Rey fixture syntax, the trap's exact pre-trap output, cache repair behavior, and the emitted Mach-O CPU type need rebuild/gate verification.
- The runtime artifact marker and the invalidation tests describe compiler behavior that is outside this lane; they remain unverified until the related compiler lanes are integrated.
- The malformed-image test assumes the current text record header (`payload-bytes`, `payload-digest`, and `end-header`) and image payload envelope (`rey-image-cache 1`) remain the cache format.

## Cross-lane needs

- **Managed runtime/backend lane:** Emit exactly `REY_PHASE phase=runtime-artifact-hit` when an edited managed build actually selects/reuses a runtime artifact. The gate requires this marker on the one-function edit.
- **Driver/import identity lane:** An early source-index hit must account for absent higher-priority import candidates. Adding `dependency-project/dep/main.rey` above the previously selected `dependency-project/src/dep/main.rey` must miss and produce `dependency=9`.
- **Driver/cache recovery lane:** When a record's outer checksum is valid but its inner native image fails decode/target validation, quarantine or remove that image record before rebuilding. The build must report a clean `REY_CACHE status=miss`, publish the rebuilt image, and hit on the following build.

## Commits

- `c0113f4 test(g1): strengthen timing and cache gate evidence`
- `docs: report G1 harness lane findings` — this report.

No compiler build, seed build, G1 gate, or fixture compile was run. `python3 -m py_compile tests/v041/gate.py` and `git diff --check` passed.

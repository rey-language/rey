# Rey v0.4.1 Wave 1 — par-runtime lane report

## Findings

1. **Partial** (`2c67c47`): added a runtime artifact cache request keyed by target, runtime ABI, compiler identity, and runtime source digest, with cache lookup/store wrappers. The build path still loads runtime source; the machine-code artifact codec, signature and relocation checks, section selection, rebasing, driver integration, and empty-cache seed are not implemented here.
2. **Fixed** (`e5a8748`): verified slot planning reuses proof for the same IR revision, omits `liveBefore` copies for slot analysis, uses numeric conflict-edge tables, spills only a function that exhausts liveness/coloring budgets, and emits phase markers for verification, liveness, coloring, and encoding. Post-transform emitter verification remains in place.
3. **Fixed** (`e5a8748`): Win64 alone builds the syscall selector index; presence scanning stops at its first match, and the same index feeds outgoing-argument sizing and emission.
4. **Partial** (`2c67c47`): hook membership is indexed and the conservative indirect-call target set expands once. A cached immutable runtime with reusable verification/effect summaries is still needed to avoid runtime verification and runtime work across scalar replacement and region completion.
5. **Fixed** (`1e87ca6`): lexer keyword classification uses numeric byte comparisons and returns kind plus canonical text together; ordinary identifiers are sliced once and scanning no longer rewinds and rereads the first identifier byte. Numeric separator handling and span updates were left unchanged by inspection.
6. **Fixed** (`2c67c47`): override traversal confirms a directory before calling `listDir`, follows the same symlink behavior as `fileExists`, and tracks normalized visited paths. A regular file is skipped instead of passed to `listDir`.
7. **Fixed** (`5ba6b35`): allocator flags are read through an explicitly Linux-scoped `/proc/self/environ` fallback and duplicate keys set each flag at most once; allocation fast-path safety checks are unchanged.

## Correctness risks and validation

- No compiler build, seed build, S1/S2/S3, G1 gate, test suite, or fixture compile was run, as required. Findings 2, 3, 5, 6, and 7 need rebuild/gate verification.
- The runtime artifact lookup wrappers return an opaque cache payload. A caller must validate its machine-code format and metadata before using a hit; the current build path does not call these wrappers.
- Override traversal follows symlinks to directories. Visited keys are lexically normalized paths rather than filesystem identities, so a cycle through distinct symlink aliases remains bounded by the existing depth limit and can report a walk failure.
- `FunctionSlots` now records whether a function requires spill-only emission. All in-repository constructors in this lane were updated, but the public API change needs a rebuild to catch other consumers.

## Cross-lane needs

- **Driver (`native-main.rey`):** compute a deterministic compiler-source identity, pass the open `CacheStore` and identity into managed runtime loading, call `lookupManagedRuntimeArtifact`, and only bypass source lowering after validating a hit. Preserve `loadRegionRuntime` for explicit source overrides and misses. Publish through `storeManagedRuntimeArtifact` after artifact validation.
- **Backend/emitter:** expose per-function runtime sections with stable symbol IDs, checked ABI signatures, target/layout identity, and function-call relocations. On a hit, select reachable sections and resolve relocations against the new image. Define and use an encoder/decoder for the opaque payload returned by the cache wrappers.
- **Cache/storage:** `ir::cache` already supplies the generic request, lookup, and opaque string store interface used here. The backend and driver need an agreed payload codec; binary-safe typed artifact storage would avoid a text encoding layer. A shipped or embedded verified artifact is also needed for an empty user cache to benefit on its first build.
- **Immutable runtime summaries:** the cached runtime representation needs verified signature/effect summaries that the linker can reuse without repeating runtime verification or copying runtime IR through user scalar replacement and region completion.

## Commits

- `2c67c47` — perf(managed): index runtime linking hot paths
- `e5a8748` — perf(backend): bound planning with per-function spill fallback
- `1e87ca6` — perf(lexer): classify keywords with numeric byte checks
- `5ba6b35` — fix(runtime): deduplicate allocator validation flags
- Docs commit: this report

**Compiler build run:** No.

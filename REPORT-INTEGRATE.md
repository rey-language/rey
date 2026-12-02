# Rey v0.4.1 Wave 1 integration report

## Merge result

Merged the four lane heads into the detached integration worktree, in order:

- Cache: `00b425d`
- Driver: `66a959a`
- Runtime: `955871f`
- Harness: `880f051`

The cache and driver merge conflicted in `rey-compiler/native-main.rey` and `REPORT-LANE.md`. In `native-main.rey`, the integrated publication path keeps the cache lane's `Result`-aware image encoding, atomic record publication, source-index ordering, and maintenance behavior, alongside the driver lane's recovery and identity changes. Lane reports were retained separately as `reports/lane-cache.md`, `reports/lane-driver.md`, `reports/lane-runtime.md`, and `reports/lane-harness.md`; no lane worktree was modified. The runtime merge had no code conflict. The harness merge only conflicted on the report file.

## Cross-lane gaps

| Gap | Status | Integration |
|---|---|---|
| Cache artifact invalidation API | Fixed | Added `invalidateArtifact` to remove the exact request record and legacy `.size` hint, and clear its protected-key entry. `cf9d257` |
| Verified x64 image wrappers | Fixed | Exported `emitImageVerified` and `emitImageVerifiedWithReuse` forwarding to the existing verified internal emitter. `84a6330` |
| Native marker I/O | Fixed in source | Added size and bounded-prefix reads plus same-directory staged atomic replacement to `rey_read_file`/`rey_write_file` in POSIX and Windows I/O. The self-hosted native compiler emits these C calls for the existing builtins. The managed containers path retains its own marker implementation. `038f8ed` |
| Embedded runtime copy | Fixed | Regenerated `rey-compiler/src/frontend/embedded_runtime/main.rey` with `scripts/embed-runtime.py`; `--check` passes. `993698f` |
| Warm-hit maintenance and fallback | Fixed | After a checked-graph cache hit republishes its source index, maintenance runs once. Index-write or maintenance `Result` errors disable the cache while preserving the already-published executable. `84a6330` |
| Cache request framing | Fixed | Cache request fields use length-prefixed frames; dependency keys include a count and individual frames. The record schema is `rey-cache 3`, with a matching cache ABI bump. `cf9d257` |
| Mach-O and PE target validation | Fixed in source | `validCachedImage` checks Mach-O cputype for x64/arm64 and PE `Machine == 0x8664`. `18c03a6` |
| Managed runtime artifact reuse | Partial, implemented as checked IR | Added a bounded canonical IR codec. A validated target/runtime-ABI/compiler/source-keyed hit skips runtime graph checking and lowering and emits `REY_PHASE phase=runtime-artifact-hit`. Runtime IR is still verified and re-emitted with the user program. There is no per-function machine-code section codec, relocation rebasing, or shipped seed artifact. `2c3401d` |
| Cache self-check gate and record format | Fixed in source | The existing named `cache-invalidation` case builds a no-std fixture that invokes both SHA-256 and sort self-checks. Malformed-image corruption now targets the raw image payload and expects the `rey-cache 3` header. `3846f8b` |
| Darwin x64 verified entry | Fixed in source | The cross-target driver selects the verified wrapper after region lowering, so it does not call the verification entry a second time. `84a6330` |

## Sol findings and final status

| Finding | Status across integrated lanes |
|---|---|
| 1. Repeated full cache-directory hashing during publication | **Mostly fixed in code.** Cache records use real file sizes and bounded header reads; maintenance runs once after image and index publication, including the checked-graph warm-hit path. Maintenance still scans the directory below budget. Performance is unmeasured. |
| 2. Reuse the managed runtime on source edits | **Partial.** Checked IR reuse skips runtime graph checking and lowering. Runtime verification, linking, and backend emission remain; machine-code section reuse and a cold-cache seed are absent. |
| 3. Hex image cache and repeated copies | **Fixed in code.** Image records carry length-delimited raw bytes, cache reads are size-bounded, and SHA-256 range hashing uses reusable scratch. The raw-byte paths rely on current internal byte-oriented string handling; no explicit byte accessor was introduced. Performance is unmeasured. |
| 4. Bound slot planning and redundant verification | **Fixed in source.** Runtime lane changes reuse verification for the same IR revision, remove per-instruction before/after snapshots from slot analysis, use numeric conflict tables, and spill only a function that exhausts planning budgets. Post-transform verification remains. No compiler or target gate verified it. |
| 5a. Lexer keyword and identifier hot path | **Fixed in source.** Numeric byte classification returns the keyword kind and text together; ordinary identifiers are sliced once. Lexer parity remains unrun. |
| 5b. Syscall selector planning | **Fixed in source.** Selector indexing is Win64-only, presence scanning stops on the first match, and the index is shared with outgoing-argument sizing. No target gate was run. |
| 5c. Reachability and repeated passes | **Partial.** Hook membership is indexed and conservative indirect-call targets expand once. Reusing immutable runtime summaries through verification, scalar replacement, and region completion is not implemented. |
| Records published in place / concurrent readers and writers | **Fixed in source.** Both host C paths stage beside the final file and replace atomically; the managed container marker path also stages and atomically renames. Host I/O failure behavior still needs runtime validation. |
| Warm image hit can survive import rebinding | **Fixed in source.** The early hit is restricted to a validated single-unit index; import-bearing graphs resolve and typecheck before image lookup. Explicit runtime/std overrides bypass artifact reuse. |
| Compiler identity was a handwritten constant; key framing ambiguous | **Fixed in source.** Staging scripts generate a deterministic compiler-source identity, cache schema/ABI were bumped, and request plus dependency-key serialization is framed. Raw string byte scanning remains tied to current internal semantics. |
| Invalid image can block repair; cache errors can fail an already-published build | **Mostly fixed.** Target headers are checked and invalid accepted records are invalidated before rebuild. Warm-hit index and maintenance `Result` failures disable caching after executable publication. Native I/O marker functions retain the existing void/fatal builtin failure convention, so every host filesystem error cannot be converted into an uncached fallback. |
| Sidecars, quarantine copies, and eviction accounting | **Mostly fixed.** `.size` hints and quarantine copies are removed; victims are unlinked after bounded header/size rechecks, and numeric fields are bounded. Maintenance still scans below budget; victim validation and unlink are not one atomic operation, and crashed C staging files are not reclaimed by the Rey cache scan. |
| Runtime override walker can recurse into regular files | **Fixed in source with a bounded symlink caveat.** The walker confirms directories and tracks normalized paths. Distinct symlink aliases are bounded by the existing depth limit rather than filesystem identity. |
| Embedded std retry depends on diagnostic text; byte scans need explicit byte semantics | **Partial.** Driver retry now uses structured import requests. The built-in runtime is still assumed not to import std, and byte-oriented scans have no explicit byte accessor in this checkout; no builtin was added. |
| ASCII singleton ownership in legacy C string path | **No change required.** The lane left the static immutable singleton table out of owning/freeable storage, consistent with Sol's inspection. It has no direct managed S1 saving. |
| SHA-256 and sort need independent checks | **Wired, not executed.** Cache lane host oracle checks were reported; both callable checks are now invoked by the named `cache-invalidation` gate case. |
| Allocator diagnostics and inherited debug flags | **Fixed in source.** The fallback is Linux-scoped and duplicate environment keys do not add flags repeatedly. Acceptance timing environments remove `REY_ALLOCATOR_*`. No allocator gate was run. |
| Lexer parity regression and Darwin x64 timeout evidence | **Harness changes fixed in source.** The parity compilers use identical source/flags and separate compile/scanner/backend timing. Timeouts retain phases; Darwin key separation uses a scalar fixture and checks Mach-O CPU type. Gate evidence is unrun. |
| G1 evidence and under-10-second Wave 1 requirement | **Evidence collection is wired; target is unproven.** The harness records all six labeled samples and separate mixed/managed medians, and checks runtime artifact reuse plus invalidation scenarios. The harness lane's 13-second threshold conflicted with authoritative `DECISIONS.md`; integration restores the under-10-second requirement. |

## Remaining risks

- No Rey source was typechecked or compiled. The runtime IR codec, runtime reuse path, gate fixture syntax, and cross-lane API linkage need the authorized future build and gate.
- No G1 gate, fixture compile, benchmark, seed build, S1/S2/S3, or compiler build was run. Therefore no performance improvement or runtime behavior is claimed as measured.
- POSIX `io.c` passed `cc -std=c11 -fsyntax-only`; Windows I/O was inspected but not compiled with a Windows toolchain. Atomic replacement and cache failure fallback need target verification.
- Runtime reuse is checked IR reuse only. Runtime emission, linking, and verification still run on edited builds; there is no per-function machine-code codec or empty-cache seed.
- The cache eviction scan still runs below budget, filesystem failures in void `readFile`/`writeFile` builtins can terminate the process, and crashed native staging files are not currently cleaned up.
- Existing internal string indexing is byte-oriented in this checkout, while `DECISIONS.md` specifies UTF-8 character indexing with explicit byte access. The integration added no language builtin; cache and scanner byte semantics remain a follow-up risk until the approved internal byte API is available.
- The harness threshold change follows `DECISIONS.md` even though `reports/lane-harness.md` records a 13-second lane assumption.

## Static checks performed

- `git diff --check` passed.
- `python3 -m ast` equivalent (`ast.parse`) passed for `tests/v041/gate.py`.
- `scripts/embed-runtime.py --check` passed.
- POSIX `io.c` passed a C11 syntax-only check with implicit declarations treated as errors.
- Static enum-map and marker-presence checks passed.

No compiler build or test gate was run.

## Integration commits

- `18c03a6` merge cache lane
- `18342e4` merge driver lane; resolved `native-main.rey` and preserved both lane intents
- `2724aed` merge runtime lane
- `cc6796c` merge harness lane; preserved both reports
- `038f8ed` native POSIX/Windows cache marker dispatch and atomic publication
- `cf9d257` artifact invalidation, request framing, and cache schema bump
- `84a6330` verified x64 wrappers and warm-hit maintenance/fallback
- `993698f` regenerated embedded runtime source
- `2c3401d` validated checked-IR runtime artifact reuse
- `3846f8b` raw cache record harness alignment, gate self-check fixture, and authoritative 10-second threshold

# Rey v0.4.1 Wave 1 — driver lane report

## Findings

1. **Compiler identity and cache-key framing — partial (aa2007f).** Added a deterministic, length-prefixed SHA-256 compiler-source identity generated into staged compiler sources, and fixed-width per-field digest framing for driver identities. The cache store's `CacheRequest` serializer and raw string byte hashing still need the cache-lane changes below.
2. **Import rebinding — fixed (aa2007f).** The early image hit now requires a validated single-unit source index. Import-bearing graphs resolve and typecheck again before lookup, so candidate-priority changes alter the checked graph key.
3. **Runtime/std overrides — fixed (aa2007f).** Explicit `--runtime-root` and `--std-root` disable artifact reuse, avoiding reuse across mutable override inputs.
4. **Invalid image record recovery — partial (aa2007f).** Invalid decoded or target-mismatched hits call `cache.invalidateArtifact`, then rebuild; cache-open and post-publication cache-write failures fall back without failing an already-published executable. The cache-lane API and target-header validation must be integrated.
5. **Embedded std retry and byte scanning — partial (aa2007f).** Removed rendered-error-text retry and added an import-request provider, invoked only on a std import. The agreed explicit byte accessor is absent from this checkout, so raw-byte hashing, image record offsets and lexer span scans still need the cross-lane work below.
6. **darwin-x64 verification — partial (aa2007f).** Managed cross-target misses dispatch through verified-image emitter entry points; the x64 backend must export the wrappers listed below.

## Correctness risks

- The current source references `cache.invalidateArtifact`, `emitImageVerified` and `emitImageVerifiedWithReuse`; the corresponding cross-lane APIs must land before integration can compile.
- `validCachedImage` must check Mach-O CPU type and PE COFF machine values in addition to the file signatures.
- The std provider materializes the embedded std bundle on the first std import; no-std graph checks do not materialize it.
- Builds that do not run the identity-generation script retain the marker and disable cache reuse. The production staging scripts updated here generate the identity before compilation.

## Cross-lane needs

- In `rey-compiler/src/ir/cache/main.rey`, export exactly `pub func invalidateArtifact(store: CacheStore, request: CacheRequest): Result<bool, string>`. It must remove/quarantine the exact artifact and its rebuildable metadata so a new artifact for the same request can be published. The driver calls this when an accepted image record fails decode or target validation, and when a stale source index must be refreshed.
- In the cache-owned image validation code, keep the driver call shape `validCachedImage(bytes: Vec<int>, target: string): bool` and validate Mach-O `cputype` at bytes 4–7 (`0x01000007` x64, `0x0100000c` arm64) plus PE `Machine` at `peOffset + 4` (`0x8664` x64).
- In `rey-compiler/src/ir/cache/main.rey`, frame every `CacheRequest` field unambiguously, including a count and framed elements for `dependencyKeys`; use the existing byte-length convention or fixed-width field digests instead of delimiter-only serialization. Update `digestText` to scan explicit UTF-8 bytes.
- Expose the existing verified x64 image path as `pub func emitImageVerified(program: IRProgram, target: string): Result<X64Image, string>` and `pub func emitImageVerifiedWithReuse(program: IRProgram, target: string): Result<X64Image, string>`, forwarding to `emitImageVerifiedInternal` with reuse false/true.
- The lexer, graph span indexing and cache codec need the approved explicit string-byte accessor for byte offsets. No source-level or runtime byte accessor exists in the reviewed tree; this lane did not add a builtin.

## Commits

- `aa2007f` — `fix(driver): bind cache hits to compiler and checked inputs`
- Documentation commit — this report.

No compiler build was run. Host-only checks passed: Python syntax parse, modified shell-script syntax checks, `git diff --check`, and an isolated identity-generator smoke check.

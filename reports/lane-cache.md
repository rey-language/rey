# Cache Storage, Codec, and Image Validation Lane

## Findings

1. **Partial** (`0feab68`, `986b6d9`): records and sequence metadata use the same-directory staged publish protocol; image precedes index, fresh-build maintenance runs once after both, and cache writes no longer read the final payload back; native host marker dispatch and maintenance after the warm-hit index write still need integration.
2. **Partial** (`0feab68`, `986b6d9`): pruning uses real file sizes, bounded 64 KiB header reads, verified victim headers, one heapsort ordering pass, and unlink; it still scans the directory once when maintenance runs even below budget, and the warm-hit store path needs a maintenance call.
3. **Fixed** (`0feab68`): `.size` files are no longer trusted or written; old sidecars and quarantine copies are removed, victims are unlinked, and record numeric fields use overflow-safe bounded decimal parsing.
4. **Fixed** (`0feab68`, `986b6d9`, `c9a69a1`): image payloads are length-delimited raw bytes, record schema and compiler ABI are bumped, reads are size-bounded before full allocation, and SHA-256 hashes byte ranges with reusable block and schedule scratch.
5. **Partial** (`0feab68`, `986b6d9`): cached images are checked before output publication, including Mach-O CPU types and PE machine type; an invalid existing record is repaired by atomic replacement, and `disableStore` is available to the driver. Native host I/O marker dispatch and warm-hit fallback handling remain cross-lane work.
6. **Fixed** (`c9a69a1`): Mach-O signing hashes each 4 KiB page through `sha256Range` without a page copy.
7. **Partial** (`c9a69a1`, `0feab68`): independent Python checks confirmed the nibble and power tables, SHA padding/rounds against `hashlib`, and duplicate/non-ASCII heapsort order; callable SHA-256 and sort self-checks were added, but the gate lane still needs to invoke them.
8. **Fixed**: `rey-compiler/runtime/string.c` was left unchanged. Its ASCII singleton array is static, is not added to the freeable string-pointer table, and is recognized explicitly by the pointer check.

## Correctness Risks

- The cache source calls `readFile` and `writeFile` with private NUL-prefixed marker paths. Native code generation emits calls to the C `rey_read_file`/`rey_write_file` functions, which currently do not dispatch these markers. Until the host I/O lane adds that dispatch, cache operations in the self-hosted compiler may fail before the managed `runtime-rey/containers` protocol is reached.
- `runtime-rey/containers/main.rey` is embedded in `rey-compiler/src/frontend/embedded_runtime/main.rey`; the generated embedded copy is stale until regenerated.
- A directory scan still runs once after fresh image/index publication even when total cache usage is below budget. Eviction rechecks size and header immediately before unlink, but that check and unlink are not one atomic operation against another compiler publishing the same key.
- Atomic sequence replacement prevents torn metadata, but concurrent read/modify/write operations can assign duplicate sequence values. This can affect eviction recency ordering, not record integrity.
- A process crash can leave a staged `.rey-o02-*` temporary file; active temporaries cannot be safely distinguished from abandoned ones with the current cache API.

## Cross-lane Needs

- In `rey-compiler/runtime/io.c` and `rey-compiler/runtime/io_windows.c`, route the existing `rey_write_file` marker `\0rey-cache-publish-v1\0` through checked same-directory staging and atomic replacement; route `rey_read_file` markers `\0rey-file-size-v1\0` and `\0rey-file-prefix-v1\0` through real file-size and bounded-prefix reads. Keep this inside existing file I/O dispatch; no new language builtin is needed. The current codegen emits these existing C calls directly.
- Regenerate `rey-compiler/src/frontend/embedded_runtime/main.rey` from `runtime-rey/**/*.rey` before the one rebuild.
- In the driver lane's cached-image hit path, call `cache.maintain` once after publishing the source index and treat cache Result failures as cache disablement while preserving the already-published executable. The fresh-build storage path already does this.
- In the gate lane, invoke `native::bytes::sha256KnownAnswerSelfTest()` and `ir::cache::cacheSortOrderSelfTest()` from a named gate case.

## Commits

- `0feab68 fix(cache): atomically publish records and prune by file metadata`
- `986b6d9 perf(cache): store native images as validated raw bytes`
- `c9a69a1 perf(bytes): hash ranges with reusable SHA-256 scratch`
- This report is committed separately as a docs commit.

No compiler build, Rey test suite, G1 gate, or fixture compilation was run. Small host Python oracle checks passed for the SHA tables, direct SHA padding/round formulas against `hashlib`, and heapsort duplicate/non-ASCII ordering.

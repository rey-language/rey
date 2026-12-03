# Rey v0.4.1 Wave 1 PERF report

## Scope and profile method

This pass used the existing S1 executable only to compile the managed G1 `println` fixture. It did not build S1 or run the full G1 gate. The cache enabled profile used a fresh cache under `/tmp`; no files in the integrate worktree or `build-integrate3` were changed, and no process was stopped.

`perf record` was unavailable because the host sets `perf_event_paranoid=4` and denies CPU events. A no-cache S1 fixture run under `strace -f -c` spent 0.0984 s in 23,061 syscalls, mostly `mmap` and `munmap`. That run was CPU bound; the syscall summary does not profile the cache path.

## Findings

| Profile evidence | Time |
|---|---:|
| G1 cold `lowering-start` to `lowering-done` | 239.729 s |
| G1 edit `lowering-start` to `runtime-artifact-hit` | 206.495 s |
| G1 warm `source-graph-check-done` to `cache-hit-decode-done` | 42.904 s |
| G1 image `cache-image-encode-done` to `cache-image-record-published` | 42.334 s |
| Fresh-cache S1 run, runtime IR lowering to next profile event | 199.948 s |
| Fresh-cache S1 runtime artifact record size | 3,179,675 bytes |
| Fresh-cache S1 image record publication after image encoding | 42.610 s |

The fresh-cache trace lowered the runtime IR by 23.507 s, then did not emit another retention event until 223.455 s. In that cache-enabled trace, runtime source graph checking took 14.180 s and `lowerProgram` took 8.132 s. The no-cache trace measured 14.079 s and 8.093 s for those same operations, and completed the whole managed lowering phase in 41.146 s. On the cache-enabled trace, `lowering-done` arrived at 242.482 s; runtime linking, verification, scalar replacement, and region lowering account for the final 19.027 s after the long artifact interval.

The cache code hashes each record payload with interpreted Rey SHA-256 in `commit` and again during lookup. A 741 KB image record takes about 42.6 s to publish. The runtime artifact is 3.18 MB, and the 199.948 s gap after runtime lowering is consistent with that payload hash plus checked-IR encoding and verification. The trace does not split those operations, so this attribution is an inference from the event boundaries, record size, and measured image hash interval. The edit trace's 206.495 s before `runtime-artifact-hit` follows the corresponding lookup, checked-IR decode, canonical re-encode, and verification path.

The runtime source set has 439,843 bytes and 16 files in this S1, compared with 426,104 bytes at `74225e2` (+3.2%). It lowers 438 functions, 5,566 blocks, and 16,954 instructions before pruning to 165 runtime functions. The source and marker changes may contribute to the roughly 22 s runtime graph-check and lowering work, but the measured 200 s cache-artifact interval is the dominant regression. These measurements do not isolate the source-growth contribution.

## Changes and expected phase effects

1. **Batch checked-IR artifact assembly.** `codecJoin` now joins fields in groups of 1,024 before joining the smaller chunk list. This reduces intermediate copies while encoding a runtime artifact on a cold cache and while checking canonical form on a hit. Expected effect: a substantial reduction in the roughly 200 s artifact interval on cold builds and in the 206 s edit-to-hit interval. The amount was not measured after the change.

2. **Look up the runtime artifact before lowering user IR.** The cache-enabled managed path now checks, decodes, and verifies the runtime artifact before calling `lowerManagedProgram`. On a valid hit, it returns the checked runtime IR without parsing or lowering runtime sources. Expected effect: the runtime hit is attempted first and avoids runtime source graph checking and lowering; the remaining cost is cache validation, artifact decode/verification, linking, and region completion.

3. **Use a binary cache record and a bounded payload checksum.** Schema 4 stores a fixed binary prefix, length-framed request fields, dependency keys, and the raw payload in one record string. Record payloads use one Adler-32 checksum per write and per validated lookup instead of converting the payload to a byte vector for pure-Rey SHA-256. SHA-256 remains in cache-key/source identity hashing and Mach-O signing. Maintenance still runs once after image and source-index publication; the record commit path does not prune the directory.

   Expected effects: most of the measured 42.3 s image-record publication and 42.9 s warm decode intervals should be removed with the payload SHA pass; image byte-string construction and the checked image decode loop remain. The 3.18 MB runtime artifact also avoids the full SHA pass during commit and lookup. Backend time (24.6 s in the supplied cold trace) and image publication are not targeted by these changes.

The codec and lookup changes are in `01ff120` (`perf(managed): batch runtime artifact encoding`). The binary record and probe alignment are in `0d925e4` (`perf(cache): use binary records and checksums`).

## Validation and risks

- The v0.4.0 seed built and ran `cache-seed-probe.rey`; it passed cold/warm lookup, edit, binary payload checksum rejection, maintenance, and eviction.
- The v0.4.0 seed built and ran a temporary codec probe with 1,100 IR instructions; `encodeCheckedIRArtifact` and `decodeCheckedIRArtifact` passed the batched-join round trip.
- The G1 Python binary-record mutation helper passed against an actual seed-generated binary record after recomputing its Adler-32 checksum.
- `python3 -m py_compile tests/v041/gate.py` and `git diff --check` passed.
- No post-change S1 compile-time run or full G1 gate was run, so the expected savings above remain unmeasured.
- Adler-32 detects ordinary accidental corruption but is not cryptographic; a deliberately constructed collision can pass the payload check. Cache identity keys continue to use SHA-256. Schema 4 rejects and maintenance removes older text records.
- A cache hit still decodes, canonical re-encodes, and verifies the full checked runtime IR. Batching reduces its string-copy cost, but it does not remove that work.

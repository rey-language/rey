# Rey v0.4.1 Wave 1 compile-speed fixes

No compiler build, fixture compile, benchmark, or G1 gate was run.

## (a) Cache record publishing

`native::bytes::sha256` did XOR/AND one bit at a time and recomputed rotation powers in loops. Cache identity also hashed each source again while making its unit key, then hashed it a third time while writing the source index. Cache ordering and string assembly used repeated scans/copies. Fixed with nibble lookup SHA-256 and power tables in `c259241`, and digest reuse, heap sorting, and balanced text assembly in `1b22e83`. The image payload digest still covers the full hex text, and hex encoding still doubles image payload size. `nextSequence` retains readbacks for its small sequence file.

## (b) Warm-hit decode

`parseRecord` copied the record tail and then copied the payload again. It now slices the payload once; the image length scan indexes characters without creating one-character slices. Full ASCII singleton strings also remove per-character heap allocation for the hex payload. Fixed in `1b22e83` and `c259241`. Partial final-path writes fail the declared-length, exact-trailer, or payload-digest checks on lookup and are quarantined. `.size` sidecars are written before records, ignored by the `.record` scan, and removed during quarantine. `cacheMoveFile` no longer rereads copies: sequence and report publication verify their destinations; quarantined files are never reused. Lookup still reads and hashes the complete record, and the payload remains hex encoded.

## (c) Managed runtime reload

Managed runtime loading appended and materialized the full embedded std source bundle even though the built-in runtime has no std imports. The driver now materializes embedded std sources only after a graph error points into the embedded std root; managed linking omits them for the built-in runtime and preserves them for explicit runtime overrides. Fixed in `1b22e83` and `59dea7b`. Runtime cache identity still includes the embedded std source hash. If the built-in runtime gains a std import, its embedded source graph must be updated. Checking and lowering the runtime sources still repeat on each managed miss; no persistent checked/lowered runtime artifact was added.

## (d) Backend

x64 emission rescanned every instruction in a function to resolve each raw syscall selector constant. It now builds one constant index for functions containing raw syscalls. Fixed in `a94d9fd`. The index maps the same `ConstI64` definitions and retains the prior `-1` fallback. Other backend passes were left unchanged where no clear quadratic path was established by inspection.

## Review of `dc59c7e`

The ASCII singleton data offset is statically checked against `REY_STR_HDR == 16`; pointer membership accepts only each singleton's exact data pointer. Static singleton storage is outside region allocations and is not freed by string teardown. Cache record parsing already checks payload length, exact trailer, and digest, so interrupted direct writes are rejected. Quarantine removes the matching `.size` file.

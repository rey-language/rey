# Rey v0.4.0 — release notes (draft)

Rey v0.4.0 introduces a self-hosted native compiler for Linux x86-64. This
draft records the implementation and bootstrap evidence available at the Wave
14 release-pack stage. The section 7 peak-memory gate remains open, so the
package does not claim that gate passed.

## Native x86-64 compiler

The v0.4 compiler emits Linux x86-64 machine code through Rey's native backend.
The shipped compiler is a statically linked ELF binary. Its compile path does
not invoke clang, LLVM, a C compiler, or an external linker. The Wave 13 F01
closure trace records the final S3 compiling and running `hello.rey` with an
empty `PATH`; the compiler trace contains only the compiler itself. See
[`docs/V0.4-LINUX-X64-RELEASE-EVIDENCE.md`](docs/V0.4-LINUX-X64-RELEASE-EVIDENCE.md)
for the recorded evidence and limits.

## Region-based memory management

The managed runtime uses explicit program, invocation, and iteration regions.
Compiler lowering carries region context and destination information, assigns
allocation groups, and promotes escaping values before a region ends. Region
reclamation releases storage still owned by the ending region; escaped values
remain owned by their destination region. The Wave 13 F01 report records the
region gate as passing: 16/16 normal cases, 16/16 stress cases, 21/21 direct
native cases, and 5/5 reclamation cases.

## Floating-point coverage

Binary64 values use eight-byte, non-pointer storage in managed aggregates and
the SysV XMM ABI on Linux x86-64. Linux x86-64 float execution is covered by the
existing native evidence. Windows x86-64, macOS arm64, and Linux arm64 have
object-level coverage only; no runtime execution claim is made for those
targets here.

## Bootstrap and trust chain

Two saved compiler chains converge to byte-identical fixed points:

1. **v0.4 chain:** the cached v0.4 compiler (`dc5f3e0bffaadbc00f1e657a3a7642b25e5f1224283cd3b65d45d1b498a02075`)
   built S1, then S1 built S2 and S2 built S3. S1, S2, and S3 each have SHA-256
   `365ffa8cb8b87119df34bad4c08e114b5ebf44b0907af8887b95abb94cfd7e83`.
2. **Pinned-seed chain after F03:** the v0.3.1 Linux x86-64 seed
   (`64c8bbe4e559a2355b79bfa0d357bd6e81d6dee92bbac73fe520165004883ee6`)
   built S1-fixed (`ee4e22a6fd85d7fa182fa1e51de87289abdc70d1eb2b5acb798842ac34bcfafa`).
   S1-fixed built S2, and S2 built S3. S2 and S3 are byte-identical at
   `35b411330c4c92b7cca7fbb0fc20ca995e8d1837dc76d33aeee5748f2577e122`.

The earlier pinned-seed S1 (`5003957f1de36a1257e6d576524f0fac9655fa521f01539e4291616f90ebcddc`)
did not build S2. F03 commit `9adeaac` fixed a lifetime bug in
`writeCheckedCompilerOutputBytes`: the writer created a temporary transactional
output path before encoding the compiler image, allowing later allocations to
reclaim the path. The failing writer consequently attempted to open an empty
path and exited before publishing S2. F03 encodes and keeps the image live
before constructing the output path. Its regression writes a deterministic
1 MiB image and checks the bytes and executable mode.

## Known issues and limits

- The section 7 measured-improvement gate requires at most 9 GiB peak RSS per
  self-build leg. The observed builds used roughly 28.5–31.7 GiB and ran
  single-threaded. The formal v0.4 S1-to-S2 and S2-to-S3 measurements were
  19:48.43 and 19:51.02, under the 1,320-second wall-time limit, but their
  29,931,068 KiB and 29,930,940 KiB peaks fail the memory limit by more than
  three times. The separate F03 S2-to-S3 run took 30:51.59; that seed-chain run
  is not a pass of the section 7 wall-time gate.
- This v0.4.0 package supplies Linux x86-64 only. There are no v0.4.0 macOS or
  Windows executables yet.
- Compiler builds are single-threaded. Multithreading is planned for v0.4.22.
- The embedded `--version` text in the packaged compiler still reports
  `rey 0.3.1`; the package version is recorded by its path, checksums, and
  bootstrap provenance.

## Roadmap

v0.4.1 is planned as the large feature and speed release and the public launch.
After that, v0.4.11, v0.4.12, and following releases are planned as smaller
CI/CD releases.

## Benchmarks

Wave 14 Part A will fill these tables during final integration. Values remain
pending; this draft introduces no benchmark measurements.

### Classic benchmarks

| Benchmark | Rey v0.4.0 | C | C++ | Rust | Go | Zig | Python | Node.js | Bend | Notes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Pending Part A results | — | — | — | — | — | — | — | — | — | — |

### Quirky benchmarks

| Benchmark | Rey v0.4.0 | Comparison results | Notes |
|---|---:|---:|---|
| Pending Wave 14 integration | — | — | — |

# Rey roadmap

## Released: v0.4.0

Rey v0.4.0 ships a self-hosted compiler for Linux x86-64. It writes native ELF executables directly and uses compiler-inferred region memory for managed values. The release notes and measured limits are in [`releases/v0.4.0.md`](releases/v0.4.0.md).

## Next: v0.4.1

| Area | Planned work |
|---|---|
| Compiler time | Reduce the roughly 60 second median program compile time and lower peak compiler memory. |
| Region reclamation | Reclaim short-lived allocations more promptly in long loops and recursive workloads. |
| Sorting and arrays | Improve sorting and large-array runtime and memory behavior. |
| Strings and parsing | Reduce copying and allocation in string operations and parser workloads. |
| Dispatch | Reduce indirect and dynamic dispatch overhead. |

These are targets for a later release. They are not v0.4.0 guarantees.

## Platform scope

Linux x86-64 is the v0.4.0 package target. The CLI recognizes other target names, and the source contains other backends, but those do not establish release packages or full platform qualification. Current Linux x86-64 coverage and named gaps are tracked in [`docs/V0.4-LINUX-X64-SURFACE.md`](docs/V0.4-LINUX-X64-SURFACE.md).

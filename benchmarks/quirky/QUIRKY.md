# Quirky benchmark highlights

The runner recorded 352 language/compiler/workload cells. Of those, 211
completed five measured runs plus a warmup and passed their reference
checksums; 141 are explicitly marked `unsupported`, and none failed. Each
timed process used `/usr/bin/time -v` and was pinned to one CPU in 6–10. Full
results are in `benchmarks/results/v0.4.0/quirky/<language-compiler>/<bench>.json`.

| Workload | Result | Context |
| --- | --- | --- |
| Brainfuck Mandelbrot | CPython 226.49 s; GCC C 12.18 s | Same 32-bit output checksum. Rust, Go, and Zig took about 27–29 s; Node.js took 40.19 s. |
| Ackermann(3, 8) × 100 | Rey headline S2 1.804 s; Clang C 0.0048 s | Rey’s recursive scalar kernel is much slower on this workload, while all outputs match. |
| 1,024-arm dispatch | Rey headline S2 0.279 s; GCC C 0.0022 s | The Rey match has a clear cost at this size; the likely cause is less efficient generated dispatch. |
| Two-million-object storm | Zig 6.89 s; GCC C 0.0208 s | Zig allocates each tiny object through `std.heap.page_allocator`; that per-object path likely explains much of the gap. |
| Tiny Forth interpreter | Bend HVM 53.35 s / 2,629,436 KiB; Bend C backend 0.0020 s | HVM includes parsing and checking for each invocation. The generated C backend is compiled once and runs as a native executable. |

The v0.4 Rey controls matched nine scalar kernels, including Ackermann,
Collatz, Takeuchi, Leibniz, Forth, branch/overflow loops, 1,024-arm dispatch,
and tail calls. Collection and fixture-I/O kernels are unsupported by the
current managed native backend. Older controls that cannot build the v0.4
source are also marked unsupported. Bend has matched tail-call and Forth
fixtures; its other 14 cells are unsupported because no matched Bend ports
were included.

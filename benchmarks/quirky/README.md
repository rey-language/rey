# Quirky kernels

`run.py` builds the matched suite for C (GCC/Clang), C++ (G++/Clang++), Rust,
Go, Zig, Python 3, Node.js, Bend, and available Rey compiler controls. It
records one contract-shaped JSON file for each benchmark/language/compiler
cell under `benchmarks/results/v0.4.0/quirky/<language-compiler>/<bench>.json`.

The kernels use the same deterministic work sizes across languages:
Ackermann(3, 8) repeated 100 times, Collatz starts 1..20,000, Takeuchi(12, 6,
0) repeated 100 times, Hofstadter Q(20,000), 64x64 Life for 64 generations,
50,000 Langton steps, 500,000 Leibniz terms, 20,000 executions of the tiny
Forth program, 2,000,000 short-lived tiny objects in 10,000-object batches, a
100,000-node linked list, 500,000 pseudo-random branches, one million 32-bit
wrapping LCG updates, the Brainfuck Mandelbrot and quine fixtures, 200,000
dispatches through a 1,024-case switch/match/table, and 6,000 tail calls. The
full source and constants are the executable specification for these workloads.

`allocation_storm` allocates individual records/objects and consumes their two
fields before releasing each batch. `linked_list_churn` traverses a 100,000-node
chain. These preserve the algorithm while allowing each language's allocator
and object representation to participate. Python and Node use an indexed
dispatch table where switch syntax is not idiomatic; compiled languages use a
switch or match. Notes in each result identify the implementation.

Every measured run and warmup is launched under `/usr/bin/time -v taskset -c`
with one CPU selected from 6-10. Native language builds and Bend's C generation
are not affinity-pinned; Rey benchmark-source builds use cores 6-10. The runner
compares outputs with the reference checksums in `run.py`; unsupported cells
are recorded as `unsupported` with the compiler diagnostic or missing matched
implementation stated in `notes`.

## Current feature limits

The v0.4 Rey compiler matched nine scalar kernels, including the generated
1,024-arm match. Dynamic collection and fixture-I/O kernels are unsupported by
the native managed backend; older compiler controls that cannot build this
source are also recorded unsupported. Every compiler listed in
`~/rey/wave14-shared/compilers.json` was attempted, with byte-identical controls
reusing one build. Bend has matched tail-call and tiny Forth interpreter
fixtures for both HVM CPU and its C backend; the remaining Bend cells are
unsupported because no matched implementations were added.

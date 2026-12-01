# Wave 14 classic benchmark group

Run the group with five measured samples, one warmup, and timed processes
restricted to Part A's CPUs:

```sh
RUSTC="$HOME/.cargo/bin/rustc" \
ZIG="$HOME/.local/zig-x86_64-linux-0.17.1/zig" \
python3 -B benchmarks/classic/run.py \
  --languages python,node,c-gcc,c-clang,cpp-gcc,cpp-clang,rust,go,zig \
  --runs 5 --warmups 1 --cores 0-5
```

The runner writes one contract-shaped JSON record for each benchmark and
toolchain under `benchmarks/results/v0.4.0/classic/`. Compiler builds run before
timed samples. Each timed sample uses `taskset -c 0-5` and `/usr/bin/time -v`;
the JSON stores high-resolution process wall time and GNU time peak RSS. The
Python driver supplies the reference checksum, and every other implementation
must match it on every warmup and measured sample.

| Benchmark | Input | Result checked |
|---|---:|---|
| Recursive Fibonacci | n = 35 | Fibonacci value |
| N-body | 3 bodies, 1,000 steps | Rounded final energy |
| Spectral norm | 100 × 100, 10 iterations | Rounded norm |
| Mandelbrot | 250 × 250, 50 iterations | Interior pixel count |
| Binary trees | depth 15 | Allocation tree-check total |
| Fannkuch redux | n = 8 | Signed checksum and maximum flips |
| FASTA | 200,000 generated bases | FNV-1a checksum |
| K-nucleotide | 200,000 generated bases, 5-mers | Hash-count checksum |
| Float matrix multiplication | 96 × 96 | Weighted rounded sum |
| Sieve | 2,000,000 | Prime count and prime sum |
| Quicksort | 10,000,000 deterministic integers | Sortedness and aggregate checksum |
| Mergesort | 10,000,000 deterministic integers | Sortedness and aggregate checksum |
| String building | 500,000 bytes | FNV-1a checksum |
| JSON-ish parsing | 100,000 JSON records | Parsed field sum |

The C and C++ frontend rows compile the same C-compatible translation unit;
the GNU++17 rows are marked in their notes and measure compiler-front-end
differences, not idiomatic C++ container code. Rust, Go, and Zig use native drivers.
The Bend driver measures recursive Fibonacci on its sequential CPU backend and
on its generated C backend. The Rey control drivers cover recursive Fibonacci
for every compiler in the shared registry; `compile-throughput.py` measures
each control compiling the same large standard-library math file.

The binary size and compile time describe the compiled image. Interpreted
Python and Node records use `null` for those fields. A missing fixture is left
out of the matrix; `unsupported` is reserved for a compiler that rejects a
required language feature.

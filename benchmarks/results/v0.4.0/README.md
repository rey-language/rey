# Rey v0.4.0 single-core benchmark results

This report covers 14 classic runtime benchmarks. The comparison includes Rey,
C (GCC and Clang), C++ (G++ and Clang++), Rust, Go, Zig, Python, and Node.js.
Bend and the separate quirky workload set are excluded.

## Method

Each implementation received one warmup and five timed runs. The reported run
time is the median of the timed samples. Each compile and runtime process was
pinned to one CPU with `taskset`; Go used `GOMAXPROCS=1`, and Node.js used
`UV_THREADPOOL_SIZE=1`. `/usr/bin/time -v` recorded peak resident memory.
Every timed result was checked against the benchmark checksum oracle. The raw
per-run measurements, checksums, compiler commands, and environment notes are
in [`rey-v0.4-final-single-core.csv`](rey-v0.4-final-single-core.csv).

The source fixtures and comparison programs are in the repository's
[`benchmarks/classic`](../../../classic/) directory. Detailed per-benchmark
medians and the calculation notes are in [`FINAL-TABLES.md`](FINAL-TABLES.md).

## Summary

- Rey's runtime geometric-mean ratio is 43.27x Go and 67.70x the C baseline;
  a ratio above 1 means Rey took longer.
- Rey used less peak RAM than both Go and C in 9 of 14 benchmarks. Across all
  14, the geometric-mean peak-RAM ratio is 1.25x Go and 1.31x C, driven by
  allocation-heavy workloads.
- Rey's per-program compile time has a 62.85 second median in these records.
- Peak memory grows sharply for `binary-trees`, `sieve`, `quicksort-10m`,
  `mergesort-10m`, and `string-building`.

These are measurements from one Linux x86-64 host, not cross-machine
performance guarantees. The compiler build-time comparison also uses the
saved Rey compile records and fresh single-core builds for the other compiled
languages, as noted in the detailed tables.

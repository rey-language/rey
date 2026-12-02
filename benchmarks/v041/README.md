# v0.4.1 benchmark and G0 harness

`tests/v041/gate.py` runs one gate per process. G0 can be run with explicit
compiler binaries and an evidence directory:

```sh
python3 tests/v041/gate.py g0 \
  --baseline /path/to/packaged-v0.4.0/rey \
  --candidate /path/to/candidate/rey \
  --output /path/to/evidence/g0 \
  --cpu 8
```

Use `--only harness`, `--only mem-stats`, or `--only vec-probe` to select one
case. The baseline compiler is needed by `harness`; the candidate is needed by
all cases. The default protocol uses one warmup and five measured runs. The
same `taskset -c N` pinning is applied to compiler and workload processes, and
`/usr/bin/time -v` supplies workload peak RSS. `--runs` and `--warmups` can be
changed for a shorter diagnostic run; record those values when comparing
evidence.

The runner supports all 14 unchanged official Rey fixtures; G0 selects the
quicksort, sieve, binary-trees, and string-building anchors. It reads their
input/checksum records from `benchmarks/results/v0.4.0/classic/`. A positive or negative checksum is
compared modulo 2^64, and the processed count must match exactly. A separate
self-check proves that a known checksum is accepted and changed checksums and
processed counts are rejected. The runner writes `baseline.json`,
`raw-samples.jsonl`, `phase-timings.json` (compiler-build and workload process
wall times), and `attribution.md` into the output directory.

## Memory counter assumptions

The G0 contract names `REY_MEM_STATS` as the runtime switch but does not freeze
its serialization. The gate assumes that `REY_MEM_STATS=1` enables counters
and an unset variable disables them. Counter diagnostics may appear on stdout
or stderr, or in a JSON/text/statistics file created in the isolated workload
directory. The reader accepts common aliases and retains raw output and fields
in the JSON evidence. It checks that counters appear only in the enabled run,
that enabled and disabled workload stdout match, and that requested/live/peak/
reclaimed bytes, promotion count/bytes, backing growth, retained bytes, and
allocation counts by layout or kind are present. Missing labels are listed in
evidence; the parser does not require one exact spelling or ordering.

The prefix check builds and runs the same fixture twice each with
`--opt-limit=0` and `--opt-limit=1`, then compares both outputs against each
other and the known checksum. It assumes these first two prefixes are
available, as the Wave 0 plan calls out the no-pass and fold prefixes. Pass
order, applied count, and first divergent prefix metadata are captured when
the compiler prints them; the diagnostic format remains intentionally open.

## Vec and bool probes

`tests/v041/g0/vec-probe.rey` compares growing Vecs against literals whose
capacity equals their element count. The modes separately run fill, in-place
quicksort partition/index work, checksum traversal, and a bool sieve. The
integer vector has 2,048 elements; the bool sieve uses 2,049 entries through
2,048. The official classic fixture input sizes remain unchanged.

Stride, allocation count, backing growth and retained-byte field names are
also accepted through aliases. A claim about Vec boxing needs an allocation
count, a bool-storage verdict needs a reported stride, and a retained-buffer
verdict needs both growth and retained-byte evidence. If the runtime does not
report the necessary measurement, the verdict is `unresolved` with a next
probe. Unresolved is a valid probe finding; a failed build, run, checksum, or
counter-enabled execution fails the `vec-probe` case.

# Linux x64 register-plan measurement

Run from the source tree with a pinned baseline compiler and a fresh candidate compiler:

```sh
sh tests/v04/x64-code-quality/run.sh "$BASE" "$REY" "$SRC" "$W/codegen" --repeats 9
```

The candidate wrapper enables the existing `--reuse-slots` policy while the baseline keeps its prior default. Numeric (10,000,000 iterations) and churn (256 rounds) each use two warmups and nine measured executions, matched source, the independent checksum oracle, nine compilation samples, and GNU time compile/RSS reports. `x64-code-quality.json` preserves the input compiler hashes, benchmark reports, per-workload medians, the default-policy threshold inputs, differential results, and the planner counts.

`--register-plan-stats PATH` writes the planner outcome for the just-emitted image after exact readback. It reports planned functions, functions that fell back to the spill-only emitter after the bounded planning attempt failed, and f64 functions that deliberately remain on the spill-only path. The per-function planning work limit remains one million charged operations. This flag does not affect normal builds.

The differential set executes stack-argument/spill, branch-copy, live-across-syscall, callable, f64 ABI, and checked-trap fixtures under both the slot-only baseline and the candidate policy. The full R01 region gate and native ABI suites are separate acceptance gates and must also pass before a default decision is eligible.

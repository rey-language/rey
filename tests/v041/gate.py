#!/usr/bin/env python3
"""Run exactly one Rey v0.4.1 gate and save machine-readable evidence."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/v041"))
sys.path.insert(0, str(ROOT))

import harness
import memory


Case = Callable[[argparse.Namespace], dict[str, Any]]


def case_harness(args: argparse.Namespace) -> dict[str, Any]:
    self_check = harness.known_checksum_self_check()
    (args.output / "harness-self-check.json").write_text(
        json.dumps(self_check, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if not self_check["passed"]:
        return {"passed": False, "self_check": self_check}
    if not args.baseline:
        raise ValueError("harness requires --baseline or REY_BASELINE_COMPILER")
    result = harness.run_anchors(
        args.baseline, args.candidate, args.output,
        cpu=args.cpu, runs=args.runs, warmups=args.warmups,
        benches=harness.G0_ANCHORS,
    )
    return {
        "passed": result["passed"],
        "self_check": self_check,
        "anchors_passed": result["passed"],
        "baseline_json": str(args.output / "baseline.json"),
        "raw_samples": str(args.output / "raw-samples.jsonl"),
        "phase_timings": str(args.output / "phase-timings.json"),
        "attribution_report": str(args.output / "attribution.md"),
    }


def case_mem_stats(args: argparse.Namespace) -> dict[str, Any]:
    result = memory.run_mem_stats(args.candidate, args.output, cpu=args.cpu)
    return {"passed": result["passed"], "evidence": str(args.output / "mem-stats/mem-stats.json")}


def case_vec_probe(args: argparse.Namespace) -> dict[str, Any]:
    result = memory.run_vec_probe(
        args.candidate, args.output, cpu=args.cpu, runs=args.runs, warmups=args.warmups
    )
    verdicts = {name: detail["verdict"] for name, detail in result["verdicts"].items()}
    return {
        "passed": result["passed"],
        "verdicts": verdicts,
        "evidence": str(args.output / "vec-probe/vec-probe.json"),
    }


# Later waves add their named cases under g1 through g5; each gate remains an
# independent list, so a verifier invocation can select exactly one gate.
GATES: dict[str, list[tuple[str, Case]]] = {
    "g0": [
        ("harness", case_harness),
        ("mem-stats", case_mem_stats),
        ("vec-probe", case_vec_probe),
    ],
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gate", choices=tuple(GATES), help="run one gate only")
    all_cases = tuple(dict.fromkeys(name for cases in GATES.values() for name, _ in cases))
    parser.add_argument("--only", choices=all_cases, help="run one named case in the selected gate")
    parser.add_argument("--baseline", default=os.environ.get("REY_BASELINE_COMPILER"), help="packaged v0.4.0 compiler path (or REY_BASELINE_COMPILER)")
    parser.add_argument("--candidate", default=os.environ.get("REY_CANDIDATE_COMPILER"), help="candidate compiler path (or REY_CANDIDATE_COMPILER)")
    parser.add_argument("--output", type=Path, required=True, help="directory for JSON evidence, raw samples and reports")
    parser.add_argument("--cpu", type=int, default=0, help="single CPU number for taskset pinning")
    parser.add_argument("--runs", type=int, default=5, help="measured runs per workload")
    parser.add_argument("--warmups", type=int, default=1, help="untimed warmup runs per workload")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    selected = dict(GATES[args.gate])
    if args.only and args.only not in selected:
        parser.error(f"case {args.only!r} is not registered for gate {args.gate!r}")
    if not args.candidate:
        parser.error("--candidate or REY_CANDIDATE_COMPILER is required")
    if args.runs < 1 or args.warmups < 0:
        parser.error("--runs must be >= 1 and --warmups must be >= 0")
    if args.cpu < 0:
        parser.error("--cpu must be a non-negative CPU number")
    args.output = args.output.expanduser().resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    case_names = [args.only] if args.only else list(selected)
    started_utc = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    started = time.perf_counter()
    case_results: dict[str, Any] = {}
    for name in case_names:
        try:
            case_results[name] = selected[name](args)
        except Exception as error:  # Preserve evidence from later cases in the same gate run.
            case_results[name] = {"passed": False, "error": f"{type(error).__name__}: {error}"}
    passed = all(result.get("passed", False) for result in case_results.values())
    evidence = {
        "schema": "rey-v041-gate-v1",
        "gate": args.gate,
        "source_revision": harness.repo_revision(),
        "selected_cases": case_names,
        "started_utc": started_utc,
        "elapsed_s": time.perf_counter() - started,
        "cpu": args.cpu,
        "runs": args.runs,
        "warmups": args.warmups,
        "baseline_compiler": str(args.baseline) if args.baseline else None,
        "candidate_compiler": str(args.candidate),
        "output_directory": str(args.output),
        "cases": case_results,
        "passed": passed,
    }
    temporary = args.output / "gate.json.tmp"
    temporary.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(args.output / "gate.json")
    print(json.dumps({"gate": args.gate, "cases": case_results, "passed": passed}, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

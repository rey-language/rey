#!/usr/bin/env python3
"""Differential ABI checks and a bounded x64 register-plan measurement."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import statistics
import subprocess
import sys
import time
from pathlib import Path


HERE = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def make_policy_wrapper(path: Path, compiler: Path) -> None:
    quoted = shlex.quote(str(compiler))
    path.write_text(
        "#!/bin/sh\n"
        "set -eu\n"
        f"compiler={quoted}\n"
        "if [ \"${1-}\" = build ]; then\n"
        "    exec \"$compiler\" \"$@\" --reuse-slots\n"
        "fi\n"
        "exec \"$compiler\" \"$@\"\n"
    )
    path.chmod(0o755)


def run_checked(command: list[str], timeout: int, *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"command failed to complete: {command!r}: {exc}") from exc
    if result.returncode != 0:
        raise RuntimeError(
            f"command exited {result.returncode}: {command!r}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def parse_stats(path: Path) -> dict[str, str]:
    require(path.is_file(), f"register plan stats report is missing: {path}")
    result: dict[str, str] = {}
    for line in path.read_text().splitlines():
        key, separator, value = line.partition("=")
        require(bool(separator) and key not in result, f"invalid register plan stats line: {line!r}")
        result[key] = value
    required = {
        "policy", "register_plan_attempted", "register_plan_planned_functions",
        "register_plan_fallback_functions", "register_plan_skipped_f64_functions", "fallback_reason",
    }
    require(set(result) == required, f"register plan stats fields differ: {sorted(result)}")
    return result


def compile_run_pair(
    label: str,
    source: Path,
    base: Path,
    candidate: Path,
    out: Path,
    extra: list[str],
    expected_stdout: bytes | None = None,
    expected_status: int = 0,
) -> dict[str, object]:
    observations: dict[str, dict[str, object]] = {}
    for name, compiler, use_reuse in (("base", base, False), ("candidate", candidate, True)):
        directory = out / label / name
        directory.mkdir(parents=True, exist_ok=True)
        image = directory / "program"
        command = [str(compiler), "build", str(source), "-o", str(image), "--target", "linux-x64", *extra]
        if use_reuse:
            command.append("--reuse-slots")
        started = time.perf_counter()
        build = subprocess.run(command, text=True, capture_output=True, timeout=1200, check=False)
        elapsed = time.perf_counter() - started
        (directory / "build.stdout").write_text(build.stdout)
        (directory / "build.stderr").write_text(build.stderr)
        require(build.returncode == 0, f"{label}/{name}: compiler exited {build.returncode}: {build.stderr[-2000:]}")
        require(image.is_file() and os.access(image, os.X_OK), f"{label}/{name}: compiler image is missing or not executable")
        started = time.perf_counter()
        try:
            execution = subprocess.run([str(image)], text=False, capture_output=True, timeout=60, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RuntimeError(f"{label}/{name}: image execution failed: {exc}") from exc
        (directory / "run.stdout").write_bytes(execution.stdout)
        (directory / "run.stderr").write_bytes(execution.stderr)
        observations[name] = {
            "build_seconds": elapsed,
            "image_sha256": digest(image),
            "status": execution.returncode,
            "stdout_sha256": hashlib.sha256(execution.stdout).hexdigest(),
            "stderr_sha256": hashlib.sha256(execution.stderr).hexdigest(),
            "stdout": execution.stdout.decode(errors="replace"),
            "stderr": execution.stderr.decode(errors="replace"),
        }
        require(execution.returncode == expected_status,
                f"{label}/{name}: exit {execution.returncode}, expected {expected_status}")
        if expected_stdout is not None:
            require(execution.stdout == expected_stdout,
                    f"{label}/{name}: stdout differs from the fixed oracle")
    require(observations["base"]["status"] == observations["candidate"]["status"], f"{label}: status differs")
    require(observations["base"]["stdout_sha256"] == observations["candidate"]["stdout_sha256"],
            f"{label}: stdout differs between slot-only and reuse-slots images")
    require(observations["base"]["stderr_sha256"] == observations["candidate"]["stderr_sha256"],
            f"{label}: stderr differs between slot-only and reuse-slots images")
    return observations


def benchmark(args: argparse.Namespace, wrapper: Path, out: Path, workload: str) -> tuple[dict[str, object], Path]:
    benchmark_out = out / "benchmark" / workload
    command = [
        sys.executable, "-B", str(args.source / "benchmarks/v04/run.py"),
        "--languages", "rey", "--workloads", workload,
        "--rey", str(wrapper), "--baseline-rey", str(args.base),
        "--warmups", "2", "--repeats", str(args.repeats), "--timeout", "600",
        "--output-dir", str(benchmark_out),
    ]
    if workload == "numeric":
        command.extend(["--size", "10000000"])
    result = run_checked(command, 7200, cwd=args.source)
    (out / "benchmark" / f"{workload}.stdout").write_text(result.stdout)
    (out / "benchmark" / f"{workload}.stderr").write_text(result.stderr)
    files = sorted(benchmark_out.glob("results-*.json"))
    require(len(files) == 1, f"expected one benchmark report, found {len(files)}")
    return json.loads(files[0].read_text()), files[0]


def measure_stats(
    args: argparse.Namespace, source: Path, out: Path, label: str,
    flags: list[str] | None = None,
) -> dict[str, str]:
    image = out / f"{label}.stats-image"
    report = out / f"{label}.register-plan.stats"
    command = [
        str(args.rey), "build", str(source), "-o", str(image), "--target", "linux-x64",
        *(flags if flags is not None else ["--managed", "--regions"]),
        "--reuse-slots", "--register-plan-stats", str(report),
    ]
    run_checked(command, 1200)
    return parse_stats(report)


def summarize_measurement(payloads: dict[str, tuple[dict[str, object], Path]], repeats: int) -> dict[str, object]:
    summary: dict[str, object] = {}
    report_paths = {}
    for name, (payload, report_path) in payloads.items():
        results = payload["results"]
        require(isinstance(results, list) and len(results) == 1, f"{name}: benchmark report must contain one cell")
        record = results[0]
        require(record["status"] == "complete", f"{name}: benchmark cell is incomplete")
        base = record["baseline"]
        candidate_build = record["build"]["summary"]["median"]
        base_build = base["build"]["summary"]["median"]
        candidate_rss = record["build"]["rss_summary"]["median"]
        base_rss = base["build"]["rss_summary"]["median"]
        candidate_run = record["workload_summary"]["median_seconds"]
        base_run = base["workload_summary"]["median_seconds"]
        require(all(isinstance(value, (int, float)) for value in
                    (candidate_build, base_build, candidate_rss, base_rss, candidate_run, base_run)),
                f"{name}: benchmark report omits compile/RSS/runtime medians")
        summary[name] = {
            "compile_seconds": {"base": base_build, "reuse_slots": candidate_build,
                                "regression_percent": 100.0 * (candidate_build / base_build - 1.0)},
            "compile_peak_rss_kib": {"base": base_rss, "reuse_slots": candidate_rss,
                                     "regression_percent": 100.0 * (candidate_rss / base_rss - 1.0)},
            "runtime_seconds": {"base": base_run, "reuse_slots": candidate_run,
                                "improvement_percent": 100.0 * (1.0 - candidate_run / base_run)},
            "samples": repeats,
            "size": record["size"],
        }
        report_paths[name] = str(report_path)
    max_compile = max(summary[name]["compile_seconds"]["regression_percent"] for name in summary)
    max_rss = max(summary[name]["compile_peak_rss_kib"]["regression_percent"] for name in summary)
    numeric_win = summary["numeric"]["runtime_seconds"]["improvement_percent"] >= 15.0
    budgets = max_compile <= 5.0 and max_rss <= 5.0
    eligible = numeric_win and budgets
    summary["decision_inputs"] = {
        "target_workload": "numeric",
        "target_runtime_improvement_at_least_15_percent": numeric_win,
        "all_compile_medians_within_5_percent": max_compile <= 5.0,
        "all_compile_rss_medians_within_5_percent": max_rss <= 5.0,
        "measured_policy_eligible_before_region_and_abi_gates": eligible,
        "default_change": (
            "rejected by measured thresholds; retain old default"
            if not eligible else "pending full region/ABI gate results"
        ),
    }
    summary["benchmark_reports"] = report_paths
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--rey", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=9)
    args = parser.parse_args()
    args.base = args.base.resolve(strict=True)
    args.rey = args.rey.resolve(strict=True)
    args.source = args.source.resolve(strict=True)
    args.out = args.out.resolve(strict=True)
    require(args.repeats == 9, "Wave 12 measurements require nine recorded runs")

    wrapper = args.out / "rey-reuse-slots"
    make_policy_wrapper(wrapper, args.rey)
    benchmark_payloads = {
        workload: benchmark(args, wrapper, args.out, workload)
        for workload in ("numeric", "churn")
    }
    measurement = summarize_measurement(benchmark_payloads, args.repeats)

    fixtures = HERE / "fixtures"
    expected = (fixtures / "spills-branches-syscalls.expected").read_bytes()
    differential: dict[str, object] = {}
    differential["abi_spills_branch_copies_syscall_clobber"] = compile_run_pair(
        "abi-spills-branches-syscalls", fixtures / "spills-branches-syscalls.rey",
        args.base, args.rey, args.out / "differential", ["--managed", "--regions"], expected,
    )
    differential["integer_divide_trap"] = compile_run_pair(
        "integer-divide-trap", fixtures / "divide-zero.rey", args.base, args.rey,
        args.out / "differential", [], expected_status=1,
    )
    callable_fixture = args.source / "tests/v04/native-callables/calls.rey"
    callable_expected = (args.source / "tests/v04/native-callables/calls.expected").read_bytes()
    differential["callable_abi"] = compile_run_pair(
        "callable-abi", callable_fixture, args.base, args.rey, args.out / "differential",
        ["--managed", "--regions", "--runtime-root", str(args.source / "runtime-rey")], callable_expected,
    )
    f64_fixture = args.source / "tests/v04/native-f64/core.rey"
    differential["f64_abi_and_traps"] = compile_run_pair(
        "f64-abi-and-traps", f64_fixture, args.base, args.rey, args.out / "differential", [],
    )
    f64_stats = measure_stats(args, f64_fixture, args.out, "f64", [])
    require(int(f64_stats["register_plan_skipped_f64_functions"]) > 0,
            "f64 fixture did not report its documented spill-only register path")
    differential["f64_register_path"] = f64_stats
    for case in ("div-positive-zero", "div-negative-zero", "rem-positive-zero", "rem-negative-zero"):
        source = args.source / f"tests/v04/native-f64/{case}.rey"
        differential[case] = compile_run_pair(
            case, source, args.base, args.rey, args.out / "differential", [], expected_status=1,
        )

    worktree = args.source
    runtime_root = worktree / "runtime-rey"
    diagnostics: dict[str, object] = {}
    for workload in ("numeric", "churn"):
        stats = measure_stats(args, worktree / f"benchmarks/v04/fixtures/rey/{workload}.rey", args.out, workload)
        require(stats["register_plan_attempted"] == "true", f"{workload}: register-plan attempt was not measured")
        diagnostics[workload] = stats
    require(runtime_root.is_dir(), "runtime sources are missing")

    report = {
        "schema": "rey-v04-x64-code-quality-v1",
        "base_sha256": digest(args.base),
        "candidate_sha256": digest(args.rey),
        "source_revision": subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "HEAD"], text=True,
            capture_output=True, check=True,
        ).stdout.strip(),
        "measurement": measurement,
        "register_plan_counts": diagnostics,
        "differential": differential,
        "default_policy": (
            "measured policy rejected; retain old default"
            if not measurement["decision_inputs"]["measured_policy_eligible_before_region_and_abi_gates"]
            else "unchanged pending full R01 region and ABI gates"
        ),
    }
    report_path = args.out / "x64-code-quality.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    for name in ("numeric", "churn"):
        item = measurement[name]
        print(
            f"{name}: compile {item['compile_seconds']['base']:.3f}s -> {item['compile_seconds']['reuse_slots']:.3f}s "
            f"({item['compile_seconds']['regression_percent']:+.1f}%), "
            f"RSS {item['compile_peak_rss_kib']['base']:.0f} -> {item['compile_peak_rss_kib']['reuse_slots']:.0f} KiB "
            f"({item['compile_peak_rss_kib']['regression_percent']:+.1f}%), "
            f"runtime {item['runtime_seconds']['base']:.6f}s -> {item['runtime_seconds']['reuse_slots']:.6f}s "
            f"({item['runtime_seconds']['improvement_percent']:+.1f}%)"
        )
    for name, stats in diagnostics.items():
        print(f"{name}: planned={stats['register_plan_planned_functions']} fallback={stats['register_plan_fallback_functions']}")
    print(f"x64 report: {report_path}")
    print("PASS x64 differential")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, ValueError, KeyError, IndexError) as exc:
        print(f"FAIL x64 differential: {exc}", file=sys.stderr)
        raise SystemExit(1)

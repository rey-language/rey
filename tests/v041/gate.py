#!/usr/bin/env python3
"""Run exactly one Rey v0.4.1 gate and save machine-readable evidence."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks/v041"))
sys.path.insert(0, str(ROOT / "tests/v041/g1"))
sys.path.insert(0, str(ROOT))

import harness
import memory
import allocator_modes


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


def case_lexer_parity(args: argparse.Namespace) -> dict[str, Any]:
    if not args.wave0:
        raise ValueError("lexer-parity requires --wave0 or REY_WAVE0_COMPILER")

    lexer_path = "rey-compiler/src/lexer/main.rey"
    baseline_source = subprocess.run(
        ["git", "show", f"ee6650b:{lexer_path}"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    candidate_source = (ROOT / lexer_path).read_text(encoding="utf-8")
    probe_source = (ROOT / "tests/v041/g1/lexer-parity.rey").read_text(encoding="utf-8")
    expected = (ROOT / "tests/v041/g1/lexer-parity.expected").read_text(encoding="utf-8")
    case_output = args.output / "lexer-parity"
    case_output.mkdir(parents=True, exist_ok=True)
    evidence_path = case_output / "lexer-parity.json"

    def save_evidence() -> None:
        temporary = evidence_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temporary.replace(evidence_path)

    compilers = (("wave0", args.wave0, baseline_source), ("candidate", args.candidate, candidate_source))
    records: dict[str, Any] = {}
    clean_env = os.environ.copy()
    clean_env.pop("REY_MEM_STATS", None)

    for label, compiler_value, lexer_source in compilers:
        compiler_path = Path(str(compiler_value)).expanduser().resolve()
        compiler_sha256 = harness.sha256_file(compiler_path) if compiler_path.is_file() else None
        work = case_output / label
        source_dir = work / "src"
        lexer_dir = source_dir / "lexer"
        lexer_dir.mkdir(parents=True, exist_ok=True)
        probe_path = source_dir / "main.rey"
        probe_path.write_text(probe_source, encoding="utf-8")
        (lexer_dir / "main.rey").write_text(lexer_source, encoding="utf-8")
        binary = work / "lexer-parity"
        command = [
            str(compiler_path), "build", str(probe_path), "-o", str(binary),
            "--target", "linux-x64", "--regions", "--managed",
        ]
        started = time.perf_counter()
        try:
            build = subprocess.run(
                command, cwd=ROOT, capture_output=True, text=True,
                timeout=180, check=False, env=clean_env,
            )
            build_elapsed = time.perf_counter() - started
        except (OSError, subprocess.TimeoutExpired) as error:
            records[label] = {
                "passed": False,
                "command": command,
                "build_error": f"{type(error).__name__}: {error}",
            }
            save_evidence()
            return {"passed": False, "evidence": str(evidence_path), "compilers": records}

        build_ok = build.returncode == 0 and binary.is_file()
        build_record: dict[str, Any] = {
            "compiler_path": str(compiler_path),
            "compiler_sha256": compiler_sha256,
            "command": command,
            "build_elapsed_s": build_elapsed,
            "build_returncode": build.returncode,
            "build_stdout": build.stdout[-2000:],
            "build_stderr": build.stderr[-4000:],
            "build_ok": build_ok,
        }
        if not build_ok:
            records[label] = {"passed": False, **build_record}
            save_evidence()
            return {"passed": False, "evidence": str(evidence_path), "compilers": records}

        binary.chmod(binary.stat().st_mode | 0o111)
        run_started = time.perf_counter()
        try:
            run = subprocess.run(
                [str(binary)], cwd=ROOT, capture_output=True, text=True,
                timeout=30, check=False, env=clean_env,
            )
            run_elapsed = time.perf_counter() - run_started
        except (OSError, subprocess.TimeoutExpired) as error:
            records[label] = {
                "passed": False,
                **build_record,
                "run_error": f"{type(error).__name__}: {error}",
            }
            save_evidence()
            return {"passed": False, "evidence": str(evidence_path), "compilers": records}

        run_ok = run.returncode == 0 and run.stdout == expected
        records[label] = {
            "passed": run_ok,
            **build_record,
            "run_elapsed_s": run_elapsed,
            "run_returncode": run.returncode,
            "stdout": run.stdout,
            "stderr": run.stderr[-2000:],
            "golden_match": run.stdout == expected,
        }
        if not run_ok:
            break

    passed = len(records) == 2 and all(item.get("passed", False) for item in records.values())
    save_evidence()
    return {"passed": passed, "evidence": str(evidence_path), "compilers": records}

def case_allocator_modes(args: argparse.Namespace) -> dict[str, Any]:
    result = allocator_modes.run_allocator_modes(args.candidate, args.output, cpu=args.cpu)
    return {"passed": result["passed"], "evidence": str(args.output / "allocator-modes/allocator-modes.json")}

def _capture_build(command: list[str], timeout: int = 300) -> dict[str, Any]:
    started = time.perf_counter()
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1, env={
            **{key: value for key, value in os.environ.items() if key != "REY_MEM_STATS"},
            "REY_COMPILER_RETENTION_PROFILE": "1",
        },
    )
    stderr_lines: list[str] = []
    phase_events: list[dict[str, Any]] = []

    def drain_stderr() -> None:
        assert process.stderr is not None
        for line in process.stderr:
            elapsed = time.perf_counter() - started
            stderr_lines.append(line)
            if line.startswith(("REY_PHASE ", "REY_RETENTION ", "REY_CACHE ", "REY_CACHE_INDEX ")):
                phase_events.append({"elapsed_s": elapsed, "event": line.strip()})

    stderr_reader = threading.Thread(target=drain_stderr, daemon=True)
    stderr_reader.start()
    try:
        returncode = process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        stderr_reader.join()
        if process.stdout is not None:
            process.stdout.read()
        raise
    stderr_reader.join()
    stdout = process.stdout.read() if process.stdout is not None else ""
    stderr = "".join(stderr_lines)
    phase_markers = [
        (event["elapsed_s"], event["event"].split("phase=", 1)[1])
        for event in phase_events if event["event"].startswith("REY_PHASE phase=")
    ]
    intervals = [
        {"from": before_name, "to": after_name, "elapsed_s": round(after_time - before_time, 6)}
        for (before_time, before_name), (after_time, after_name)
        in zip(phase_markers, phase_markers[1:])
    ]
    return {
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "elapsed_s": time.perf_counter() - started,
        "phase_events": phase_events,
        "phase_intervals": intervals,
    }

def _cache_build(candidate: str, source: Path, output: Path, cache_dir: Path,
                 target: str = "linux-x64", extra: tuple[str, ...] = ()) -> dict[str, Any]:
    command = [candidate, "build", str(source), "-o", str(output), "--target", target,
               "--cache-dir", str(cache_dir), *extra]
    result = _capture_build(command)
    if result["returncode"] != 0:
        raise RuntimeError(
            f"compiler failed ({result['returncode']}): {' '.join(command)}\n"
            f"stdout:\n{result['stdout']}\nstderr:\n{result['stderr']}"
        )
    cache_lines = [line for line in result["stderr"].splitlines() if line.startswith("REY_CACHE status=")]
    if not cache_lines:
        raise RuntimeError(f"compiler omitted REY_CACHE status: {result['stderr']}")
    fields = dict(item.split("=", 1) for item in cache_lines[0].split()[1:] if "=" in item)
    return {"elapsed_s": result["elapsed_s"], "command": command, "stdout": result["stdout"],
            "stderr": result["stderr"], "status": fields.get("status"),
            "reason": fields.get("reason"), "key": fields.get("key"),
            "phase_events": result["phase_events"], "phase_intervals": result["phase_intervals"],
            "image_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}


def case_compile_time(args: argparse.Namespace) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="rey-compile-time-") as temp_name:
        temp = Path(temp_name)
        def measure(name: str, original: str, before: str, after: str) -> dict[str, Any]:
            source = temp / f"{name}.rey"
            source.write_text(original, encoding="utf-8")
            cache_dir = temp / f"{name}-cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            cold = _cache_build(args.candidate, source, temp / f"{name}-cold-image", cache_dir)
            warm = _cache_build(args.candidate, source, temp / f"{name}-warm-image", cache_dir)
            source.write_text(source.read_text(encoding="utf-8").replace(before, after), encoding="utf-8")
            edited = _cache_build(args.candidate, source, temp / f"{name}-edited-image", cache_dir)
            times = [cold["elapsed_s"], warm["elapsed_s"], edited["elapsed_s"]]
            return {
                "cold_s": cold["elapsed_s"], "warm_s": warm["elapsed_s"],
                "edit_s": edited["elapsed_s"], "median_s": statistics.median(times),
                "cache_states": [cold["status"], warm["status"], edited["status"]],
                "phase_events": {"cold": cold["phase_events"], "warm": warm["phase_events"], "edit": edited["phase_events"]},
                "phase_intervals": {"cold": cold["phase_intervals"], "warm": warm["phase_intervals"], "edit": edited["phase_intervals"]},
            }

        scalar = measure(
            "scalar", "func value(): int { return 41; }\nfunc main(): void { var result = value(); }\n",
            "return 41;", "return 42;",
        )
        managed = measure(
            "managed", 'func main(): void { println("cold program"); }\n',
            "cold program", "edited program",
        )
        samples = [
            scalar["cold_s"], scalar["warm_s"], scalar["edit_s"],
            managed["cold_s"], managed["warm_s"], managed["edit_s"],
        ]
        states_ok = scalar["cache_states"] == ["miss", "hit", "miss"] and managed["cache_states"] == ["miss", "hit", "miss"]
        median = statistics.median(samples)
        return {
            "passed": states_ok and median < 10.0,
            "median_s": median, "under_10_s_median": median < 10.0,
            "cache_states_ok": states_ok, "scalar": scalar, "managed": managed,
        }


def _run_native_image(path: Path) -> dict[str, Any]:
    result = subprocess.run([str(path)], capture_output=True, text=True, timeout=30)
    return {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}


def case_cache_reuse(args: argparse.Namespace) -> dict[str, Any]:
    fixture = ROOT / "tests/v041/g1/cache-reuse.rey"
    with tempfile.TemporaryDirectory(prefix="rey-cache-reuse-") as temp_name:
        temp = Path(temp_name)
        source = temp / "cache-reuse.rey"
        source.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
        cache_dir = temp / "cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        cold_path = temp / "cold-image"
        cold = _cache_build(args.candidate, source, cold_path, cache_dir)
        if cold["status"] != "miss":
            raise AssertionError(f"cold build should miss, got {cold['status']}")
        cold_run = _run_native_image(cold_path)
        if cold_run["returncode"] != 0 or cold_run["stdout"] != "value=41\n":
            raise AssertionError(f"unexpected cold executable result: {cold_run}")

        warm_path = temp / "warm-image"
        warm = _cache_build(args.candidate, source, warm_path, cache_dir)
        if warm["status"] != "hit" or cold_path.read_bytes() != warm_path.read_bytes():
            raise AssertionError("warm cache did not reproduce the cold image byte-for-byte")
        warm_run = _run_native_image(warm_path)
        if warm_run != cold_run:
            raise AssertionError(f"warm executable differs from cold executable: {warm_run}")

        edited_text = source.read_text(encoding="utf-8").replace("return 41;", "return 42;")
        if edited_text == source.read_text(encoding="utf-8"):
            raise AssertionError("one-function edit did not find its source witness")
        source.write_text(edited_text, encoding="utf-8")
        edited_path = temp / "edited-image"
        edited = _cache_build(args.candidate, source, edited_path, cache_dir)
        if edited["status"] != "miss":
            raise AssertionError("one-function edit reused a stale linked image")
        edited_run = _run_native_image(edited_path)
        if edited_run["returncode"] != 0 or edited_run["stdout"] != "value=42\n":
            raise AssertionError(f"edited executable has the wrong output: {edited_run}")

        edited_warm_path = temp / "edited-warm-image"
        edited_warm = _cache_build(args.candidate, source, edited_warm_path, cache_dir)
        if edited_warm["status"] != "hit" or edited_path.read_bytes() != edited_warm_path.read_bytes():
            raise AssertionError("warm build after a one-function edit did not reuse its image")
        if _run_native_image(edited_warm_path) != edited_run:
            raise AssertionError("edited cached executable differs from the fresh edited executable")
        return {"passed": True, "cold_s": cold["elapsed_s"], "warm_s": warm["elapsed_s"],
                "edit_s": edited["elapsed_s"], "edited_warm_s": edited_warm["elapsed_s"],
                "cold_image_sha256": cold["image_sha256"], "warm_image_sha256": warm["image_sha256"],
                "edited_image_sha256": edited["image_sha256"], "edited_warm_image_sha256": edited_warm["image_sha256"],
                "cache_states": [cold["status"], warm["status"], edited["status"], edited_warm["status"]],
                "phase_events": {"cold": cold["phase_events"], "warm": warm["phase_events"],
                                 "edit": edited["phase_events"], "edited_warm": edited_warm["phase_events"]},
                "phase_intervals": {"cold": cold["phase_intervals"], "warm": warm["phase_intervals"],
                                    "edit": edited["phase_intervals"], "edited_warm": edited_warm["phase_intervals"]}}


def case_cache_invalidation(args: argparse.Namespace) -> dict[str, Any]:
    fixture = ROOT / "tests/v041/g1/cache-invalidation.rey"
    with tempfile.TemporaryDirectory(prefix="rey-cache-invalidation-") as temp_name:
        temp = Path(temp_name)
        source = temp / "cache-invalidation.rey"
        source.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
        cache_dir = temp / "cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        builds: dict[str, dict[str, Any]] = {}

        first_path = temp / "cold-image"
        builds["cold"] = _cache_build(args.candidate, source, first_path, cache_dir)
        if builds["cold"]["status"] != "miss":
            raise AssertionError("first cache-invalidation build should miss")
        first_run = _run_native_image(first_path)

        warm_path = temp / "warm-image"
        builds["warm"] = _cache_build(args.candidate, source, warm_path, cache_dir)
        if builds["warm"]["status"] != "hit" or _run_native_image(warm_path) != first_run:
            raise AssertionError("cached trap executable differs from fresh trap executable")
        if first_path.read_bytes() != warm_path.read_bytes():
            raise AssertionError("cached trap image differs from fresh trap image")

        key = builds["warm"]["key"]
        record = cache_dir / f"{key}.record"
        damaged = record.read_bytes()
        record.write_bytes(b"corrupt" + damaged[7:])
        repaired_path = temp / "repaired-image"
        builds["corrupt"] = _cache_build(args.candidate, source, repaired_path, cache_dir)
        if builds["corrupt"]["status"] != "miss" or builds["corrupt"]["reason"] != "corrupt":
            raise AssertionError(f"corrupt cache record was not rejected: {builds['corrupt']}")
        if repaired_path.read_bytes() != first_path.read_bytes() or _run_native_image(repaired_path) != first_run:
            raise AssertionError("corrupt-record recovery changed the rebuilt image or trap")

        def build_variant(name: str, target: str = "linux-x64", extra: tuple[str, ...] = ()) -> dict[str, Any]:
            result = _cache_build(args.candidate, source, temp / f"{name}-image", cache_dir, target, extra)
            if result["status"] != "miss":
                raise AssertionError(f"{name} change did not invalidate the cache: {result}")
            builds[name] = result
            return result

        build_variant("abi", extra=("--cache-abi", "g1-abi-change"))
        build_variant("flags", extra=("--fold-constants",))
        build_variant("target", target="darwin-x64")

        project = temp / "dependency-project"
        (project / "dep").mkdir(parents=True)
        main_source = project / "main.rey"
        dependency = project / "dep" / "main.rey"
        main_source.write_text(
            'import dep;\nfunc main(): void { println("dependency=" + dep.value().toString()); }\n',
            encoding="utf-8",
        )
        dependency.write_text("pub func value(): int { return 7; }\n", encoding="utf-8")
        builds["dependency"] = _cache_build(args.candidate, main_source, temp / "dependency-image", cache_dir)
        if builds["dependency"]["status"] != "miss":
            raise AssertionError("first dependency build should miss")
        dependency.write_text("pub func value(): int { return 8; }\n", encoding="utf-8")
        builds["dependency-edit"] = _cache_build(args.candidate, main_source, temp / "dependency-edit-image", cache_dir)
        if builds["dependency-edit"]["status"] != "miss":
            raise AssertionError("dependency source edit did not invalidate the cache")
        dependency_run = _run_native_image(temp / "dependency-edit-image")
        if dependency_run["returncode"] != 0 or dependency_run["stdout"] != "dependency=8\n":
            raise AssertionError(f"dependency edit rebuilt the wrong executable: {dependency_run}")

        source.write_text(source.read_text(encoding="utf-8").replace(
            "    second: int,", "    second: int,\n    third: int,"), encoding="utf-8")
        build_variant("layout")

        runtime_copy = temp / "runtime-override"
        shutil.copytree(ROOT / "runtime-rey", runtime_copy)
        runtime_option = ("--runtime-root", str(runtime_copy))
        build_variant("source-override", extra=runtime_option)
        runtime_file = runtime_copy / "regions" / "main.rey"
        runtime_file.write_text(runtime_file.read_text(encoding="utf-8") + "\n// cache identity change\n", encoding="utf-8")
        build_variant("source-override-edit", extra=runtime_option)

        return {"passed": True, "builds": builds, "trap_result": first_run,
                "dependency_edit_result": dependency_run,
                "invalidations": ["abi", "target", "flags", "dependency", "layout", "source-override", "corrupt-record"]}


# Later waves add their named cases under g1 through g5; each gate remains an
# independent list, so a verifier invocation can select exactly one gate.
GATES: dict[str, list[tuple[str, Case]]] = {
    "g0": [
        ("harness", case_harness),
        ("mem-stats", case_mem_stats),
        ("vec-probe", case_vec_probe),
    ],
    "g1": [
        ("lexer-parity", case_lexer_parity),
        ("allocator-modes", case_allocator_modes),
        ("compile-time", case_compile_time),
        ("cache-reuse", case_cache_reuse),
        ("cache-invalidation", case_cache_invalidation),
    ],
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gate", choices=tuple(GATES), help="run one gate only")
    all_cases = tuple(dict.fromkeys(name for cases in GATES.values() for name, _ in cases))
    parser.add_argument("--only", choices=all_cases, help="run one named case in the selected gate")
    parser.add_argument("--baseline", default=os.environ.get("REY_BASELINE_COMPILER"), help="packaged v0.4.0 compiler path (or REY_BASELINE_COMPILER)")
    parser.add_argument("--wave0", default=os.environ.get("REY_WAVE0_COMPILER"), help="Wave 0 compiler path for G1 lexer parity (or REY_WAVE0_COMPILER)")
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
        "wave0_compiler": str(args.wave0) if args.wave0 else None,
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

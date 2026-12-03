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
import struct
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


def _speed_env() -> dict[str, str]:
    """Environment for acceptance timings and ordinary fixture execution."""
    clean = os.environ.copy()
    for key in list(clean):
        if (key == "REY_MEM_STATS" or key == "REY_COMPILER_RETENTION_PROFILE"
                or key.startswith("REY_ALLOCATOR_")):
            clean.pop(key, None)
    return clean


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

    lexer_path = ROOT / "rey-compiler/src/lexer/main.rey"
    lexer_source = lexer_path.read_text(encoding="utf-8")
    probe_source = (ROOT / "tests/v041/g1/lexer-parity.rey").read_text(encoding="utf-8")
    expected = (ROOT / "tests/v041/g1/lexer-parity.expected").read_text(encoding="utf-8")
    case_output = args.output / "lexer-parity"
    case_output.mkdir(parents=True, exist_ok=True)
    evidence_path = case_output / "lexer-parity.json"

    # Both compiler executables consume this exact source tree and the same
    # arguments. The scanner executable is timed separately from compilation.
    shared_source_dir = case_output / "shared-source"
    lexer_dir = shared_source_dir / "lexer"
    lexer_dir.mkdir(parents=True, exist_ok=True)
    probe_path = shared_source_dir / "main.rey"
    probe_path.write_text(probe_source, encoding="utf-8")
    (lexer_dir / "main.rey").write_text(lexer_source, encoding="utf-8")
    source_sha256 = hashlib.sha256(
        probe_source.encode("utf-8") + b"\0" + lexer_source.encode("utf-8")
    ).hexdigest()
    compiler_flags = ["--target", "linux-x64", "--regions", "--managed"]

    def save_evidence() -> None:
        temporary = evidence_path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temporary.replace(evidence_path)

    compilers = (("wave0", args.wave0), ("candidate", args.candidate))
    records: dict[str, Any] = {}
    clean_env = _speed_env()

    for label, compiler_value in compilers:
        compiler_path = Path(str(compiler_value)).expanduser().resolve()
        compiler_sha256 = harness.sha256_file(compiler_path) if compiler_path.is_file() else None
        work = case_output / label
        work.mkdir(parents=True, exist_ok=True)
        binary = work / "lexer-parity"
        command = [
            str(compiler_path), "build", str(probe_path), "-o", str(binary),
            *compiler_flags,
        ]
        try:
            build = _capture_build(command, env=clean_env)
        except OSError as error:
            records[label] = {
                "passed": False,
                "command": command,
                "build_error": f"{type(error).__name__}: {error}",
            }
            save_evidence()
            return {"passed": False, "evidence": str(evidence_path), "compilers": records}

        build_ok = build["returncode"] == 0 and not build["timed_out"] and binary.is_file()
        phase_names = [
            event["event"].split("phase=", 1)[1]
            for event in build["phase_events"]
            if event["event"].startswith("REY_PHASE phase=")
        ]
        backend_start = next(
            (event["elapsed_s"] for event in build["phase_events"]
             if event["event"] == "REY_PHASE phase=backend-start"),
            None,
        )
        backend_done = next(
            (event["elapsed_s"] for event in reversed(build["phase_events"])
             if event["event"] == "REY_PHASE phase=backend-done"),
            None,
        )
        backend_started = False
        backend_phase_events: list[dict[str, Any]] = []
        for event in build["phase_events"]:
            is_phase = event["event"].startswith("REY_PHASE phase=")
            if is_phase and event["event"] == "REY_PHASE phase=backend-start":
                backend_started = True
            if backend_started:
                backend_phase_events.append(event)
            if is_phase and event["event"] == "REY_PHASE phase=backend-done":
                break
        build_record: dict[str, Any] = {
            "compiler_path": str(compiler_path),
            "compiler_sha256": compiler_sha256,
            "command": command,
            "shared_source_sha256": source_sha256,
            "compiler_flags": compiler_flags,
            "fixture_compile_time_s": build["elapsed_s"],
            "build_elapsed_s": build["elapsed_s"],
            "build_returncode": build["returncode"],
            "build_timed_out": build["timed_out"],
            "build_stdout": build["stdout"][-2000:],
            "build_stderr": build["stderr"][-4000:],
            "last_phase": build["last_phase"],
            "phase_events": build["phase_events"],
            "phase_intervals": build["phase_intervals"],
            "phase_names": phase_names,
            "backend_phase_events": backend_phase_events,
            "backend_elapsed_s": (
                round(backend_done - backend_start, 6)
                if backend_start is not None and backend_done is not None else None
            ),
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
            "scanner_execution_s": run_elapsed,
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

# No wall-clock cap: Misbah 3 Dec 2026 decision; do not reintroduce.
def _capture_build(
    command: list[str],
    env: dict[str, str] | None = None, profile: bool = False,
) -> dict[str, Any]:
    """Capture output and phase evidence without limiting build duration."""
    started = time.perf_counter()
    build_env = dict(env) if env is not None else os.environ.copy()
    for key in list(build_env):
        if (key == "REY_MEM_STATS" or key == "REY_COMPILER_RETENTION_PROFILE"
                or key.startswith("REY_ALLOCATOR_")):
            build_env.pop(key, None)
    if profile:
        build_env["REY_COMPILER_RETENTION_PROFILE"] = "1"
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1, env=build_env,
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
    timed_out = False
    try:
        returncode = process.wait(timeout=None)
    except subprocess.TimeoutExpired:
        timed_out = True
        process.kill()
        returncode = process.wait()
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
        "last_phase": phase_markers[-1][1] if phase_markers else None,
        "timed_out": timed_out,
        "timeout_s": None,
    }


def _cache_build(candidate: str, source: Path, output: Path, cache_dir: Path,
                 target: str = "linux-x64", extra: tuple[str, ...] = (),
                 allow_cache_bypass: bool = False) -> dict[str, Any]:
    command = [candidate, "build", str(source), "-o", str(output), "--target", target,
               "--cache-dir", str(cache_dir), *extra]
    result = _capture_build(command)
    if result["timed_out"] or result["returncode"] != 0:
        failure_label = "timed out" if result["timed_out"] else f"failed ({result['returncode']})"
        raise RuntimeError(
            f"compiler {failure_label}: "
            f"build elapsed {result['elapsed_s']:.6f} s; "
            f"{' '.join(command)}; last phase reached: {result['last_phase']!r}\n"
            f"phase events: {json.dumps(result['phase_events'], sort_keys=True)}\n"
            f"stdout:\n{result['stdout']}\nstderr:\n{result['stderr']}"
        )
    cache_lines = [line for line in result["stderr"].splitlines() if line.startswith("REY_CACHE status=")]
    if not cache_lines:
        if not allow_cache_bypass:
            raise RuntimeError(
                f"compiler omitted REY_CACHE status after {result['elapsed_s']:.6f} s; "
                f"last phase reached: {result['last_phase']!r}\n"
                f"phase events: {json.dumps(result['phase_events'], sort_keys=True)}\n"
                f"{result['stderr']}"
            )
        return {"elapsed_s": result["elapsed_s"], "command": command, "stdout": result["stdout"],
                "stderr": result["stderr"], "status": "disabled", "reason": "cache bypassed by runtime override",
                "key": "", "phase_events": result["phase_events"], "phase_intervals": result["phase_intervals"],
                "last_phase": result["last_phase"], "timed_out": result["timed_out"],
                "image_sha256": hashlib.sha256(output.read_bytes()).hexdigest() if output.is_file() else None}
    parsed_cache_lines = [
        dict(item.split("=", 1) for item in line.split()[1:] if "=" in item)
        for line in cache_lines
    ]
    fields = parsed_cache_lines[0]
    key = next((line["key"] for line in reversed(parsed_cache_lines) if line.get("key")), "")
    return {"elapsed_s": result["elapsed_s"], "command": command, "stdout": result["stdout"],
            "stderr": result["stderr"], "status": fields.get("status"),
            "reason": fields.get("reason"), "key": key,
            "phase_events": result["phase_events"], "phase_intervals": result["phase_intervals"],
            "last_phase": result["last_phase"], "timed_out": result["timed_out"],
            "image_sha256": hashlib.sha256(output.read_bytes()).hexdigest() if output.is_file() else None}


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
                "last_phase": {"cold": cold["last_phase"], "warm": warm["last_phase"], "edit": edited["last_phase"]},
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
            {"fixture": "scalar", "state": "cold", "elapsed_s": scalar["cold_s"]},
            {"fixture": "scalar", "state": "warm", "elapsed_s": scalar["warm_s"]},
            {"fixture": "scalar", "state": "edit", "elapsed_s": scalar["edit_s"]},
            {"fixture": "managed", "state": "cold", "elapsed_s": managed["cold_s"]},
            {"fixture": "managed", "state": "warm", "elapsed_s": managed["warm_s"]},
            {"fixture": "managed", "state": "edit", "elapsed_s": managed["edit_s"]},
        ]
        states_ok = scalar["cache_states"] == ["miss", "hit", "miss"] and managed["cache_states"] == ["miss", "hit", "miss"]
        mixed_median = statistics.median(sample["elapsed_s"] for sample in samples)
        managed_median = managed["median_s"]
        target_s = 13.0  # Report-only target; passing depends on cache states and correctness, never compile speed.
        under_target = mixed_median < target_s
        if mixed_median > target_s:
            target_note = (
                f"Over target: mixed median {mixed_median:.3f} s exceeds the "
                f"{target_s:.1f} s report-only target."
            )
        elif mixed_median == target_s:
            target_note = f"At target: mixed median equals the {target_s:.1f} s report-only target."
        else:
            target_note = None
        return {
            "passed": states_ok,
            "target_s": target_s,
            "six_compile_time_samples": samples,
            "mixed_median_s": mixed_median,
            "managed_median_s": managed_median,
            "under_target": under_target,
            "target_note": target_note,
            "cache_states_ok": states_ok, "scalar": scalar, "managed": managed,
        }


def _run_native_image(path: Path) -> dict[str, Any]:
    result = subprocess.run([str(path)], capture_output=True, text=True, timeout=30, env=_speed_env())
    return {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}


def _assert_trap_result(result: dict[str, Any], expected_stdout: str, label: str) -> None:
    if result["returncode"] in (None, 0):
        raise AssertionError(f"{label} should exit nonzero after the intentional division trap: {result}")
    if result["stdout"] != expected_stdout:
        raise AssertionError(f"{label} produced unexpected output before the intentional trap: {result}")


def _phase_names(build: dict[str, Any]) -> list[str]:
    return [
        event["event"].split("phase=", 1)[1]
        for event in build["phase_events"]
        if event["event"].startswith("REY_PHASE phase=")
    ]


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
        runtime_reuse_phase = "runtime-artifact-hit"
        edited_phases = _phase_names(edited)
        if runtime_reuse_phase not in edited_phases:
            raise AssertionError(
                "edited managed build did not prove runtime artifact reuse; expected "
                f"REY_PHASE phase={runtime_reuse_phase}, got phases {edited_phases}"
            )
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
                "runtime_artifact_reuse_proven": True,
                "runtime_artifact_reuse_marker": f"REY_PHASE phase={runtime_reuse_phase}",
                "phase_events": {"cold": cold["phase_events"], "warm": warm["phase_events"],
                                 "edit": edited["phase_events"], "edited_warm": edited_warm["phase_events"]},
                "phase_intervals": {"cold": cold["phase_intervals"], "warm": warm["phase_intervals"],
                                    "edit": edited["phase_intervals"], "edited_warm": edited_warm["phase_intervals"]}}


def case_cache_self_check(args: argparse.Namespace) -> dict[str, Any]:
    fixture = ROOT / "tests/v041/g1/cache-self-check.rey"
    with tempfile.TemporaryDirectory(prefix="rey-cache-self-check-") as temp_name:
        temp = Path(temp_name)
        source_root = temp / "compiler-project" / "src"
        shutil.copytree(ROOT / "rey-compiler/src", source_root)
        source = source_root / "cache-self-check.rey"
        source.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
        image = temp / "cache-self-check-image"
        command = [str(args.candidate), "build", str(source), "-o", str(image), "--target", "linux-x64"]
        build = _capture_build(command)
        if build["timed_out"] or build["returncode"] != 0 or not image.is_file():
            raise AssertionError(
                f"cache self-check fixture build failed; last phase={build['last_phase']!r}; "
                f"build elapsed={build['elapsed_s']:.6f} s; "
                f"stderr={build['stderr']}"
            )
        run = subprocess.run([str(image)], capture_output=True, text=True, timeout=10, check=False)
        expected = "sha256=ok cache-sort=ok\n"
        if run.returncode != 0 or run.stdout != expected:
            raise AssertionError(f"cache self-check fixture failed: {run}")
        return {"passed": True, "command": command, "stdout": run.stdout,
                "build_elapsed_s": build["elapsed_s"],
                "phase_events": build["phase_events"], "last_phase": build["last_phase"]}


def _rewrite_image_payload_with_valid_record_checksum(record: bytes) -> bytes:
    header_marker = b"end-header\n"
    header_marker_at = record.find(header_marker)
    if header_marker_at < 0:
        raise AssertionError("cache record has no end-header marker")
    header_end = header_marker_at + len(header_marker)
    header = record[:header_end]
    if not header.startswith(b"rey-cache 3\n"):
        raise AssertionError("cache record does not use the framed rey-cache 3 header")
    payload_count_lines = [line for line in header.splitlines() if line.startswith(b"payload-bytes ")]
    digest_lines = [line for line in header.splitlines() if line.startswith(b"payload-digest ")]
    if len(payload_count_lines) != 1 or len(digest_lines) != 1:
        raise AssertionError("cache record has malformed payload metadata")
    payload_count = int(payload_count_lines[0].split(b" ", 1)[1])
    payload_end = header_end + payload_count
    payload = bytearray(record[header_end:payload_end])
    old_digest = digest_lines[0].split(b" ", 1)[1]
    if len(payload) != payload_count or record[payload_end:] != b"\n" + old_digest + b"\n":
        raise AssertionError("cache record payload bounds or trailer are invalid")
    if len(payload) < 64:
        raise AssertionError("raw native image payload is too short")
    payload[0] = 0 if payload[0] != 0 else 1
    new_digest = hashlib.sha256(payload).hexdigest().encode("ascii")
    old_header_digest = b"payload-digest " + old_digest
    new_header_digest = b"payload-digest " + new_digest
    if header.count(old_header_digest) != 1:
        raise AssertionError("cache record checksum header is ambiguous")
    header = header.replace(old_header_digest, new_header_digest, 1)
    return header + bytes(payload) + b"\n" + new_digest + b"\n"


def case_cache_invalidation(args: argparse.Namespace) -> dict[str, Any]:
    fixture = ROOT / "tests/v041/g1/cache-invalidation.rey"
    cache_self_check = case_cache_self_check(args)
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
        _assert_trap_result(first_run, "layout=42\nbefore-trap\n", "cold trap executable")

        warm_path = temp / "warm-image"
        builds["warm"] = _cache_build(args.candidate, source, warm_path, cache_dir)
        warm_run = _run_native_image(warm_path)
        _assert_trap_result(warm_run, "layout=42\nbefore-trap\n", "warm trap executable")
        if builds["warm"]["status"] != "hit" or warm_run != first_run:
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
        repaired_run = _run_native_image(repaired_path)
        _assert_trap_result(repaired_run, "layout=42\nbefore-trap\n", "outer-checksum recovery executable")
        if repaired_path.read_bytes() != first_path.read_bytes() or repaired_run != first_run:
            raise AssertionError("corrupt-record recovery changed the rebuilt image or trap")

        # Damage the inner native image while keeping its cache-record checksum
        # valid. The driver must reject, rebuild and replace this record cleanly.
        record.write_bytes(_rewrite_image_payload_with_valid_record_checksum(record.read_bytes()))
        malformed_path = temp / "malformed-image-repaired"
        builds["malformed-image"] = _cache_build(args.candidate, source, malformed_path, cache_dir)
        if builds["malformed-image"]["status"] != "miss":
            raise AssertionError(f"malformed image payload was not a clean miss: {builds['malformed-image']}")
        malformed_run = _run_native_image(malformed_path)
        _assert_trap_result(malformed_run, "layout=42\nbefore-trap\n", "malformed-image recovery executable")
        if malformed_run != first_run or malformed_path.read_bytes() != first_path.read_bytes():
            raise AssertionError("malformed-image recovery changed the rebuilt image or trap")
        repaired_warm_path = temp / "malformed-image-repair-warm"
        builds["malformed-image-repair-warm"] = _cache_build(
            args.candidate, source, repaired_warm_path, cache_dir
        )
        if (builds["malformed-image-repair-warm"]["status"] != "hit"
                or repaired_warm_path.read_bytes() != first_path.read_bytes()):
            raise AssertionError("malformed image record was not replaced by a valid reusable record")

        def build_variant(name: str, target: str = "linux-x64", extra: tuple[str, ...] = ()) -> dict[str, Any]:
            result = _cache_build(args.candidate, source, temp / f"{name}-image", cache_dir, target, extra)
            if result["status"] != "miss":
                raise AssertionError(f"{name} change did not invalidate the cache: {result}")
            builds[name] = result
            return result

        build_variant("abi", extra=("--cache-abi", "g1-abi-change"))
        build_variant("flags", extra=("--fold-constants",))

        target_fixture = ROOT / "tests/v041/g1/target-separation.rey"
        linux_target_path = temp / "target-linux-x64-image"
        builds["target-linux-x64"] = _cache_build(
            args.candidate, target_fixture, linux_target_path, cache_dir, "linux-x64"
        )
        darwin_target_path = temp / "target-darwin-x64-image"
        builds["target-darwin-x64"] = _cache_build(
            args.candidate, target_fixture, darwin_target_path, cache_dir, "darwin-x64"
        )
        if builds["target-linux-x64"]["status"] != "miss" or builds["target-darwin-x64"]["status"] != "miss":
            raise AssertionError("scalar target-separation builds should both miss")
        if builds["target-linux-x64"]["key"] == builds["target-darwin-x64"]["key"]:
            raise AssertionError("Linux x64 and Darwin x64 cache keys were not separated")
        darwin_bytes = darwin_target_path.read_bytes()
        if len(darwin_bytes) < 32 or darwin_bytes[:4] != bytes.fromhex("cffaedfe"):
            raise AssertionError("Darwin x64 scalar output is not a 64-bit Mach-O image")
        darwin_cpu_type = struct.unpack_from("<I", darwin_bytes, 4)[0]
        if darwin_cpu_type != 0x01000007:
            raise AssertionError(f"Darwin x64 Mach-O CPU type is {darwin_cpu_type:#x}, expected 0x01000007")
        builds["target-darwin-x64"]["macho_cpu_type"] = f"0x{darwin_cpu_type:08x}"

        project = temp / "dependency-project"
        main_source = project / "main.rey"
        dependency = project / "src" / "dep" / "main.rey"
        dependency.parent.mkdir(parents=True)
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

        higher_priority_dependency = project / "dep" / "main.rey"
        higher_priority_dependency.parent.mkdir(parents=True)
        higher_priority_dependency.write_text("pub func value(): int { return 9; }\n", encoding="utf-8")
        builds["import-rebinding"] = _cache_build(
            args.candidate, main_source, temp / "import-rebinding-image", cache_dir
        )
        if builds["import-rebinding"]["status"] != "miss":
            raise AssertionError("adding a higher-priority import candidate did not invalidate the cache")
        import_rebinding_run = _run_native_image(temp / "import-rebinding-image")
        if import_rebinding_run["returncode"] != 0 or import_rebinding_run["stdout"] != "dependency=9\n":
            raise AssertionError(f"import rebinding used the wrong dependency: {import_rebinding_run}")

        layout_text = source.read_text(encoding="utf-8")
        layout_replacements = (
            ("    pub second: int,", "    pub second: int,\n    pub third: int,"),
            ("var witness = LayoutWitness { first: 19, second: 23 };",
             "var witness = LayoutWitness { first: 19, second: 23, third: 29 };"),
            ("witness.first + witness.second).toString()",
             "witness.first + witness.second + witness.third).toString()"),
        )
        for before, after in layout_replacements:
            if layout_text.count(before) != 1:
                raise AssertionError(f"layout fixture source witness is not unique: {before!r}")
            layout_text = layout_text.replace(before, after, 1)
        source.write_text(layout_text, encoding="utf-8")
        layout_path = temp / "layout-image"
        builds["layout"] = _cache_build(args.candidate, source, layout_path, cache_dir)
        if builds["layout"]["status"] != "miss":
            raise AssertionError("constructed and read struct layout change did not invalidate the cache")
        layout_run = _run_native_image(layout_path)
        _assert_trap_result(layout_run, "layout=71\nbefore-trap\n", "changed-layout trap executable")

        runtime_copy = temp / "runtime-override"
        shutil.copytree(ROOT / "runtime-rey", runtime_copy)
        runtime_option = ("--runtime-root", str(runtime_copy))
        name = "source-override"
        result = _cache_build(args.candidate, source, temp / f"{name}-image", cache_dir,
                              extra=runtime_option, allow_cache_bypass=True)
        if result["status"] != "disabled":
            raise AssertionError(f"{name} should bypass the artifact cache with --runtime-root: {result}")
        if any(event["event"].startswith(("REY_CACHE ", "REY_CACHE_INDEX ")) for event in result["phase_events"]):
            raise AssertionError(f"{name} emitted cache events despite --runtime-root: {result['phase_events']}")
        override_run = _run_native_image(temp / f"{name}-image")
        _assert_trap_result(override_run, "layout=71\nbefore-trap\n", f"{name} executable")
        builds[name] = result
        runtime_file = runtime_copy / "regions" / "main.rey"
        runtime_file.write_text(runtime_file.read_text(encoding="utf-8") + "\n// cache identity change\n", encoding="utf-8")
        name = "source-override-edit"
        result = _cache_build(args.candidate, source, temp / f"{name}-image", cache_dir,
                              extra=runtime_option, allow_cache_bypass=True)
        if result["status"] != "disabled":
            raise AssertionError(f"{name} should bypass the artifact cache with --runtime-root: {result}")
        if any(event["event"].startswith(("REY_CACHE ", "REY_CACHE_INDEX ")) for event in result["phase_events"]):
            raise AssertionError(f"{name} emitted cache events despite --runtime-root: {result['phase_events']}")
        override_edit_run = _run_native_image(temp / f"{name}-image")
        _assert_trap_result(override_edit_run, "layout=71\nbefore-trap\n", f"{name} executable")
        builds[name] = result

        return {"passed": True, "cache_self_check": cache_self_check, "builds": builds, "trap_result": first_run,
                "trap_status_nonzero": first_run["returncode"],
                "dependency_edit_result": dependency_run,
                "import_rebinding_result": import_rebinding_run,
                "layout_result": layout_run,
                "malformed_image_repair_result": malformed_run,
                "invalidations": ["abi", "target", "flags", "dependency", "import-rebinding",
                                  "layout", "source-override-cache-bypass", "corrupt-record", "malformed-image"]}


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

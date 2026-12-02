#!/usr/bin/env python3
"""Run the pinned v0.4.0 Rey anchors with single-core JSON evidence."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
CLASSIC = ROOT / "benchmarks/classic"
CLASSIC_RESULTS = ROOT / "benchmarks/results/v0.4.0/classic"
CLASSIC_BENCHES = (
    "fib-recursive", "n-body", "spectral-norm", "mandelbrot", "binary-trees",
    "fannkuch-redux", "fasta", "k-nucleotide", "float-matmul", "sieve",
    "quicksort-10m", "mergesort-10m", "string-building", "json-ish-parse",
)
G0_ANCHORS = ("quicksort-10m", "sieve", "binary-trees", "string-building")
CLASSIC_INPUTS = {
    "fib-recursive": "n = 35",
    "n-body": "3 bodies, 1,000 steps",
    "spectral-norm": "100 x 100, 10 iterations",
    "mandelbrot": "250 x 250, 50 iterations",
    "binary-trees": "depth 15",
    "fannkuch-redux": "n = 8",
    "fasta": "200,000 generated bases",
    "k-nucleotide": "200,000 generated bases, 5-mers",
    "float-matmul": "96 x 96",
    "sieve": "2,000,000",
    "quicksort-10m": "10,000,000 deterministic integers",
    "mergesort-10m": "10,000,000 deterministic integers",
    "string-building": "500,000 bytes",
    "json-ish-parse": "100,000 JSON records",
}
CHECKSUM_LINE = re.compile(r"^checksum=(-?\d+)\s+processed=(\d+)\s*$")
RSS_LINE = re.compile(r"Maximum resident set size \(kbytes\):\s*(\d+)")
MASK64 = (1 << 64) - 1


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def repo_revision() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT,
            capture_output=True, text=True, check=False, timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    revision = result.stdout.strip()
    return revision if result.returncode == 0 and revision else None


def checksum_from_output(output: str) -> tuple[int, int] | None:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if len(lines) != 1:
        return None
    match = CHECKSUM_LINE.fullmatch(lines[0])
    return (int(match.group(1)), int(match.group(2))) if match else None


def checksum_matches(output: str, expected: str) -> bool:
    actual = checksum_from_output(output)
    wanted = CHECKSUM_LINE.fullmatch(expected.strip())
    if actual is None or wanted is None:
        return False
    return (actual[0] & MASK64) == (int(wanted.group(1)) & MASK64) and actual[1] == int(wanted.group(2))


def known_checksum_self_check() -> dict[str, Any]:
    """Exercise the checksum oracle comparison, including its negative path."""
    expected = "checksum=9697611070717296615 processed=10000000"
    good = "checksum=9697611070717296615 processed=10000000\n"
    bad_checksum = "checksum=9697611070717296614 processed=10000000\n"
    bad_count = "checksum=9697611070717296615 processed=9999999\n"
    checks = {
        "known_good_accepted": checksum_matches(good, expected),
        "bad_checksum_rejected": not checksum_matches(bad_checksum, expected),
        "bad_processed_count_rejected": not checksum_matches(bad_count, expected),
    }
    return {"passed": all(checks.values()), "checks": checks, "oracle": expected}


def _read_oracle(bench: str) -> str:
    path = CLASSIC_RESULTS / f"{bench}--rey--rey-v0.4-chain-release.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    value = record.get("checksum")
    if not isinstance(value, str) or CHECKSUM_LINE.fullmatch(value.strip()) is None:
        raise ValueError(f"missing or invalid checksum oracle in {path}")
    return value


def _pinned(command: list[str], cpu: int) -> list[str]:
    taskset = shutil.which("taskset")
    if taskset is None:
        raise RuntimeError("single-core methodology requires taskset")
    return [taskset, "-c", str(cpu), *command]


def _timed(
    command: list[str],
    timeout_s: int,
    cpu: int,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        result = subprocess.run(
            _pinned(command, cpu), capture_output=True, text=True,
            timeout=timeout_s, check=False, env=env,
        )
        timed_out = False
        returncode = result.returncode
        stdout = result.stdout
        stderr = result.stderr
    except subprocess.TimeoutExpired as error:
        timed_out = True
        returncode = None
        stdout = error.stdout or ""
        stderr = error.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
    except OSError as error:
        timed_out = False
        returncode = None
        stdout = ""
        stderr = str(error)
    elapsed_s = time.perf_counter() - started
    rss_match = RSS_LINE.search(stderr)
    return {
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "elapsed_s": elapsed_s,
        "peak_rss_kib": int(rss_match.group(1)) if rss_match else None,
        "timed_out": timed_out,
    }


def _compiler(path_value: str | Path) -> Path:
    text = str(Path(str(path_value)).expanduser())
    resolved = shutil.which(text) if not Path(text).exists() else text
    if resolved is None:
        raise FileNotFoundError(f"compiler not found: {text}")
    path = Path(resolved).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"compiler is not a file: {path}")
    return path


def _atomic_json(path: Path, value: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _safe(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value)


def run_anchors(
    baseline_compiler: str | Path,
    candidate_compiler: str | Path,
    output_dir: str | Path,
    *,
    cpu: int = 0,
    runs: int = 5,
    warmups: int = 1,
    benches: tuple[str, ...] = CLASSIC_BENCHES,
) -> dict[str, Any]:
    """Build and run selected official Rey classics with both compiler binaries."""
    if runs < 1 or warmups < 0:
        raise ValueError("runs must be >= 1 and warmups must be >= 0")
    if not benches:
        raise ValueError("at least one classic benchmark must be selected")
    unknown = [bench for bench in benches if bench not in CLASSIC_BENCHES]
    if unknown:
        raise ValueError(f"unknown classic benchmark(s): {', '.join(unknown)}")
    output = Path(output_dir).resolve()
    builds_dir = output / "builds"
    builds_dir.mkdir(parents=True, exist_ok=True)
    compilers = {
        "baseline": _compiler(baseline_compiler),
        "candidate": _compiler(candidate_compiler),
    }
    compiler_info = {
        label: {"path": str(path), "sha256": sha256_file(path)}
        for label, path in compilers.items()
    }
    records: dict[str, Any] = {}
    clean_env = os.environ.copy()
    clean_env.pop("REY_MEM_STATS", None)
    raw_path = output / "raw-samples.jsonl"
    phases: list[dict[str, Any]] = []
    with raw_path.open("w", encoding="utf-8") as raw_file:
        for bench in benches:
            source = CLASSIC / "fixtures/rey" / f"{bench}.rey"
            if not source.is_file():
                raise FileNotFoundError(f"official Rey fixture is missing: {source}")
            expected = _read_oracle(bench)
            records[bench] = {
                "source": str(source.relative_to(ROOT)),
                "source_sha256": sha256_file(source),
                "input": CLASSIC_INPUTS[bench],
                "expected": expected,
                "compilers": {},
            }
            for label, compiler in compilers.items():
                key = f"{label}-{bench}"
                binary = builds_dir / _safe(key)
                command = [
                    str(compiler), "build", str(source), "-o", str(binary),
                    "--target", "linux-x64", "--regions", "--managed",
                ]
                binary.unlink(missing_ok=True)
                build = _timed(command, 2400, cpu, env=clean_env)
                build_ok = build["returncode"] == 0 and not build["timed_out"] and binary.is_file()
                if build_ok:
                    binary.chmod(binary.stat().st_mode | 0o111)
                build_record = {
                    "command": _pinned(command, cpu),
                    "elapsed_s": build["elapsed_s"],
                    "returncode": build["returncode"],
                    "timed_out": build["timed_out"],
                    "ok": build_ok,
                    "stdout_tail": build["stdout"][-4000:],
                    "stderr_tail": build["stderr"][-4000:],
                }
                phases.append({"bench": bench, "compiler": label, "phase": "compile", **build_record})
                samples: list[dict[str, Any]] = []
                timed_values: list[float] = []
                rss_values: list[int] = []
                if build_ok:
                    for index in range(warmups + runs):
                        kind = "warmup" if index < warmups else "measured"
                        command_run = ["/usr/bin/time", "-v", "--", str(binary)]
                        sample = _timed(command_run, 3600, cpu, env=clean_env)
                        matched = checksum_matches(sample["stdout"], expected)
                        ok = sample["returncode"] == 0 and not sample["timed_out"] and matched
                        sample_record = {
                            "bench": bench,
                            "compiler": label,
                            "command": _pinned(command_run, cpu),
                            "kind": kind,
                            "index": index,
                            "elapsed_s": sample["elapsed_s"],
                            "peak_rss_kib": sample["peak_rss_kib"],
                            "returncode": sample["returncode"],
                            "timed_out": sample["timed_out"],
                            "checksum_ok": matched,
                            "ok": ok,
                            "stdout": sample["stdout"],
                            "stderr": sample["stderr"][-8000:],
                        }
                        raw_file.write(json.dumps(sample_record, sort_keys=True) + "\n")
                        raw_file.flush()
                        samples.append(sample_record)
                        phases.append({
                            "bench": bench, "compiler": label, "phase": "program",
                            "kind": kind, "index": index,
                            "elapsed_s": sample["elapsed_s"],
                            "peak_rss_kib": sample["peak_rss_kib"],
                            "ok": ok,
                        })
                        if kind == "measured" and sample["elapsed_s"] is not None:
                            timed_values.append(sample["elapsed_s"])
                        if sample["peak_rss_kib"] is not None:
                            rss_values.append(sample["peak_rss_kib"])
                success = build_ok and len(timed_values) == runs and all(item["ok"] for item in samples)
                records[bench]["compilers"][label] = {
                    "compiler": compiler_info[label],
                    "binary": str(binary),
                    "binary_sha256": sha256_file(binary) if binary.is_file() else None,
                    "build": build_record,
                    "samples": samples,
                    "median_s": statistics.median(timed_values) if timed_values else None,
                    "peak_rss_kib": max(rss_values) if rss_values else None,
                    "passed": success,
                }

    baseline = {
        "schema": "rey-v041-g0-baseline-v1",
        "source_revision": repo_revision(),
        "method": {
            "source": "benchmarks/classic/fixtures/rey",
            "official_reference": "benchmarks/results/v0.4.0/classic/*--rey--rey-v0.4-chain-release.json",
            "cpu": cpu,
            "pinning": "taskset -c <cpu> for compiler and workload processes",
            "rss": "/usr/bin/time -v maximum resident set size",
            "warmups": warmups,
            "runs": runs,
            "benchmarks": list(benches),
            "checksum": "signed integer outputs compare modulo 2^64 and require an exact processed count",
        },
        "compilers": compiler_info,
        "anchors": records,
        "passed": all(
            record["compilers"][label]["passed"]
            for record in records.values()
            for label in compilers
        ),
    }
    _atomic_json(output / "baseline.json", baseline)
    _atomic_json(output / "phase-timings.json", {
        "granularity": "wall time for each compiler build and generated workload process",
        "phases": phases,
    })
    _write_attribution(output / "attribution.md", baseline)
    return baseline


def _write_attribution(path: Path, baseline: dict[str, Any]) -> None:
    rows = [
        "# G0 anchor attribution",
        "",
        "These are end-to-end measurements. They show where time and process RSS moved; they do not identify a cause on their own.",
        "",
        "| Anchor | Compiler | Compile seconds | Runtime median seconds | Peak RSS KiB | Checksum |",
        "|---|---|---:|---:|---:|---|",
    ]
    for bench, record in baseline["anchors"].items():
        for label, item in record["compilers"].items():
            rows.append(
                f"| {bench} | {label} | {item['build']['elapsed_s']:.3f} | "
                f"{item['median_s'] if item['median_s'] is not None else 'n/a'} | "
                f"{item['peak_rss_kib'] if item['peak_rss_kib'] is not None else 'n/a'} | "
                f"{'pass' if item['passed'] else 'fail'} |"
            )
    rows.extend((
        "",
        "Compare `baseline` and `candidate` compile and runtime columns within each anchor. Use `phase-timings.json` and `raw-samples.jsonl` for individual observations. Vec allocation, payload stride, and retained growth evidence is reported separately by the `vec-probe` case.",
        "",
    ))
    path.write_text("\n".join(rows), encoding="utf-8")

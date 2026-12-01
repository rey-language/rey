#!/usr/bin/env python3
"""Measure Rey compiler throughput on the same large Rey source for each control."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = Path("/home/ubuntu/rey/wave14-shared/compilers.json")
SOURCE_INPUT = ROOT / "std/src/math/main.rey"
OUT = ROOT / "benchmarks/results/v0.4.0/classic"
BUILD = ROOT / "build/v04/classic"
SOURCE = BUILD / "compile-throughput.rey"


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def timed(command):
    started = time.perf_counter()
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=2400)
        elapsed = time.perf_counter() - started
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, None, None, str(exc)
    rss = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", proc.stderr)
    detail = proc.stdout + "\n" + proc.stderr
    return proc.returncode, elapsed, int(rss.group(1)) if rss else None, detail[-4000:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cores", default="0-5")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--compilers", help="comma-separated registry names to run")
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    if args.runs < 5 or args.warmups < 1:
        raise SystemExit("runs must be >= 5 and warmups >= 1")
    compilers = json.loads(args.registry.read_text())
    selected = set(args.compilers.split(",")) if args.compilers else None
    BUILD.mkdir(parents=True, exist_ok=True)
    SOURCE.write_text(SOURCE_INPUT.read_text(encoding="utf-8") + "\nfunc main(): void {}\n", encoding="utf-8")
    lines = sum(1 for _ in SOURCE.open(encoding="utf-8"))
    out = args.output.resolve()
    (BUILD / "compiler-builds").mkdir(parents=True, exist_ok=True)
    for compiler in compilers:
        if selected is not None and compiler["name"] not in selected:
            continue
        path = Path(compiler["path"])
        actual_sha = sha(path) if path.is_file() else None
        if actual_sha != compiler["sha256"]:
            print(f"{compiler['name']}: compiler hash mismatch; skipped", flush=True)
            continue
        samples, rsses, failures = [], [], []
        artifact = None
        total = args.warmups + args.runs
        for i in range(total):
            artifact = BUILD / "compiler-builds" / f"{compiler['name']}-{i+1:02d}"
            command = ["taskset", "-c", args.cores, "/usr/bin/time", "-v", "--", str(path), "build", str(SOURCE), "-o", str(artifact), "--target", "linux-x64", "--regions", "--managed"]
            rc, seconds, rss, detail = timed(command)
            if rc != 0 or seconds is None or rss is None or not artifact.is_file():
                failures.append({"sample": i + 1, "returncode": rc, "detail": detail})
                continue
            rsses.append(rss)
            if i >= args.warmups:
                samples.append(seconds)
        ok = len(samples) == args.runs and not failures
        unsupported_markers = ("unknown option", "unrecognized option", "unsupported", "unknown intrinsic", "unknown type", "unknown command", "unexpected argument", "file not found", "invalid numeric literal")
        failure_text = " ".join(item.get("detail", "").lower() for item in failures)
        status = "ok" if ok else "unsupported" if failures and any(marker in failure_text for marker in unsupported_markers) else "compile_failed"
        median = statistics.median(samples) if samples else None
        record = {
            "bench": "compile-time-throughput",
            "lang": "rey-compiler",
            "compiler": f"{compiler['name']} ({compiler['version']})",
            "compiler_sha256": actual_sha,
            "cores": args.cores,
            "runs": samples,
            "median_s": median,
            "min_s": min(samples) if samples else None,
            "stddev_s": statistics.pstdev(samples) if samples else None,
            "peak_rss_kib": max(rsses) if rsses else None,
            "binary_bytes": artifact.stat().st_size if artifact and artifact.is_file() else None,
            "compile_s": median,
            "checksum_ok": ok,
            "status": status,
            "source": str(SOURCE),
            "source_lines": lines,
            "lines_per_second": lines / median if median and median > 0 else None,
            "notes": f"{args.warmups} warmups; compiler build timed with taskset -c {args.cores} and /usr/bin/time -v; output is not executed because the workload measures compile throughput.",
        }
        if failures:
            record["failures"] = failures
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", compiler["name"])
        (out / f"compile-time-throughput--rey-{safe}.json").write_text(json.dumps(record, indent=2) + "\n")
        print(f"{compiler['name']}: {record['status']} lines/s={record['lines_per_second']}", flush=True)


if __name__ == "__main__":
    main()

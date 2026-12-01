#!/usr/bin/env python3
"""Run supported classic Rey fixtures with every control in compilers.json."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REGISTRY = Path("/home/ubuntu/rey/wave14-shared/compilers.json")
OUT = ROOT / "benchmarks/results/v0.4.0/classic"
BUILD = ROOT / "build/v04/classic"
PATTERN = re.compile(r"checksum=(-?\d+) processed=(\d+)")
CLASSIC_SOURCE = HERE / "fixtures/rey/classic.rey"
MASK64 = (1 << 64) - 1
BENCHES = (
    "fib-recursive", "n-body", "spectral-norm", "mandelbrot", "binary-trees",
    "fannkuch-redux", "fasta", "k-nucleotide", "float-matmul", "sieve",
    "quicksort-10m", "mergesort-10m", "string-building", "json-ish-parse",
)


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def elapsed(stderr):
    m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", stderr)
    return int(m.group(1)) if m else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--benches", default=",".join(BENCHES))
    p.add_argument("--cores", default="0-5")
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--warmups", type=int, default=1)
    p.add_argument("--registry", type=Path, default=REGISTRY)
    p.add_argument("--oracle-dir", type=Path)
    p.add_argument("--output", type=Path, default=OUT)
    args = p.parse_args()
    if args.runs < 5 or args.warmups < 1:
        raise SystemExit("runs must be >=5 and warmups >=1")
    registry = json.loads(args.registry.read_text())
    output = args.output.resolve()
    oracle_dir = args.oracle_dir.resolve() if args.oracle_dir else BUILD / "oracle"
    output.mkdir(parents=True, exist_ok=True)
    builds = {}
    measurements = {}
    for bench in [x for x in args.benches.split(",") if x]:
        specific = HERE / "fixtures/rey" / f"{bench}.rey"
        source = specific if specific.is_file() else CLASSIC_SOURCE
        if not source.is_file():
            print(f"{bench}: no Rey fixture", flush=True)
            continue
        oracle_file = oracle_dir / f"{bench}.json"
        oracle_text = json.loads(oracle_file.read_text()).get("checksum") if oracle_file.is_file() else None
        oracle_match = PATTERN.fullmatch(oracle_text or "")
        oracle_checksum = int(oracle_match.group(1)) if oracle_match else None
        oracle_processed = int(oracle_match.group(2)) if oracle_match else None
        for info in registry:
            compiler = Path(info["path"])
            actual_sha = sha(compiler) if compiler.is_file() else None
            if actual_sha != info["sha256"]:
                print(f"{bench} {info['name']}: compiler unavailable or hash changed", flush=True)
                continue
            binary_dir = BUILD / "bin"
            binary_dir.mkdir(parents=True, exist_ok=True)
            build_key = (actual_sha, str(source.resolve()))
            if build_key not in builds:
                binary = binary_dir / f"rey-{actual_sha[:12]}-{source.stem}"
                build = [str(compiler), "build", str(source), "-o", str(binary), "--target", "linux-x64", "--regions", "--managed"]
                started = time.perf_counter()
                try:
                    built = subprocess.run(build, capture_output=True, text=True, timeout=2400)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    built = None
                    build_error = str(exc)
                else:
                    build_error = (built.stdout + "\n" + built.stderr)[-4000:]
                compile_s = time.perf_counter() - started
                if built is None or built.returncode != 0 or not binary.is_file():
                    msg = build_error.lower()
                    unsupported = any(x in msg for x in ("unknown option", "unrecognized option", "unsupported", "unknown type", "unknown intrinsic", "unknown function", "unknown command", "cannot infer return type", "requires a number", "unexpected argument", "file not found", "invalid numeric literal"))
                    builds[build_key] = {"binary": None, "compile_s": compile_s, "status": "unsupported" if unsupported else "build_failed", "error": build_error}
                else:
                    binary.chmod(binary.stat().st_mode | 0o111)
                    builds[build_key] = {"binary": binary, "compile_s": compile_s, "status": "ok", "error": ""}
            build_info = builds[build_key]
            if build_info["status"] != "ok":
                result = {
                    "bench": bench, "lang": "rey", "compiler": f"{info['name']} ({info['version']})",
                    "compiler_sha256": actual_sha, "cores": args.cores, "runs": [],
                    "median_s": None, "min_s": None, "stddev_s": None, "peak_rss_kib": None,
                    "binary_bytes": None, "compile_s": build_info["compile_s"], "checksum_ok": False,
                    "status": build_info["status"], "notes": build_info["error"],
                }
            else:
                binary = build_info["binary"]
                measurement_key = (actual_sha, bench)
                if measurement_key in measurements:
                    result = dict(measurements[measurement_key])
                    result["compiler"] = f"{info['name']} ({info['version']})"
                    result["notes"] += " Reused identical SHA-256 compiler artifact measurement."
                else:
                    samples, rsses, errors = [], [], []
                    for i in range(args.warmups + args.runs):
                        command = ["taskset", "-c", args.cores, "/usr/bin/time", "-v", "--", str(binary)]
                        if source == CLASSIC_SOURCE:
                            command.append(bench)
                        start_run = time.perf_counter()
                        try:
                            proc = subprocess.run(command, capture_output=True, text=True, timeout=3600)
                            wall = time.perf_counter() - start_run
                            peak = elapsed(proc.stderr)
                            match = PATTERN.fullmatch(proc.stdout.strip())
                            if proc.returncode != 0 or match is None or peak is None:
                                errors.append({"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr[-2000:]})
                                continue
                            actual = int(match.group(1)) & MASK64
                            expected = oracle_checksum & MASK64 if oracle_checksum is not None else None
                            good = (actual == expected and int(match.group(2)) == oracle_processed) if expected is not None else True
                            if not good:
                                errors.append({"expected_checksum": oracle_checksum, "actual_checksum": match.group(1), "expected_processed": oracle_processed, "actual_processed": int(match.group(2))})
                            rsses.append(peak)
                            if i >= args.warmups:
                                samples.append(wall)
                        except (OSError, subprocess.TimeoutExpired) as exc:
                            errors.append({"error": str(exc)})
                    ok = len(samples) == args.runs and not errors
                    result = {
                        "bench": bench, "lang": "rey", "compiler": f"{info['name']} ({info['version']})",
                        "compiler_sha256": actual_sha, "cores": args.cores, "runs": samples,
                        "median_s": statistics.median(samples) if samples else None,
                        "min_s": min(samples) if samples else None,
                        "stddev_s": statistics.pstdev(samples) if samples else None,
                        "peak_rss_kib": max(rsses) if rsses else None,
                        "binary_bytes": binary.stat().st_size, "compile_s": build_info["compile_s"],
                        "checksum_ok": ok, "status": "ok" if ok else "run_failed", "checksum": oracle_checksum,
                        "processed": oracle_processed,
                        "notes": f"{args.warmups} warmups; timed binary runs pinned with taskset -c {args.cores}; /usr/bin/time -v records peak RSS; signed outputs normalize modulo 2^64 when compared.",
                    }
                    extra_notes = {
                        "fasta": "Uses four 16-bit limbs for exact FNV-1a 64-bit updates because Rey v0.4 has no bitwise operators.",
                        "string-building": "Builds a fixed-length byte vector, then hashes it with four 16-bit limbs for exact FNV-1a 64-bit arithmetic.",
                        "k-nucleotide": "Uses a direct-address 1024-entry histogram for the full 10-bit 5-mer key space instead of a general hash map.",
                        "json-ish-parse": "The bundled Rey stdlib has no general JSON parser; this port scans the fixed JSON fixture and parses its id, score, active flag, and name string on every iteration.",
                    }
                    if bench in extra_notes:
                        result["notes"] += " " + extra_notes[bench]
                    if errors:
                        result["errors"] = errors
                    measurements[measurement_key] = dict(result)
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", info["name"])
            (output / f"{bench}--rey--{safe}.json").write_text(json.dumps(result, indent=2) + "\n")
            print(f"{bench} {info['name']}: {result['status']}", flush=True)


if __name__ == "__main__":
    main()

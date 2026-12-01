#!/usr/bin/env python3
"""Run the matched classic benchmark group and emit the Wave 14 JSON contract."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BENCHES = (
    "fib-recursive", "n-body", "spectral-norm", "mandelbrot", "binary-trees",
    "fannkuch-redux", "fasta", "k-nucleotide", "float-matmul", "sieve",
    "quicksort-10m", "mergesort-10m", "string-building", "json-ish-parse",
)
LANGS = ("c-gcc", "c-clang", "cpp-gcc", "cpp-clang", "rust", "go", "zig", "python", "node")
REY_REGISTRY = Path("/home/ubuntu/rey/wave14-shared/compilers.json")
OUT = ROOT / "benchmarks/results/v0.4.0/classic"
BUILD = ROOT / "build/v04/classic"
ORACLE_DIR = BUILD / "oracle"
OUT_PATTERN = re.compile(r"checksum=(-?\d+) processed=(\d+)")


def digest(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def resolved(exe: str) -> Path | None:
    found = shutil.which(exe)
    return Path(found).resolve() if found else None


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--benches", default=",".join(BENCHES))
    p.add_argument("--languages", default="python,node,c-gcc,c-clang,cpp-gcc,cpp-clang,rust,go,zig", help="implemented toolchains from: " + ", ".join(LANGS))
    p.add_argument("--cores", default="0-5")
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--warmups", type=int, default=1)
    p.add_argument("--output", type=Path, default=OUT)
    return p.parse_args()


def command_for(lang: str, source: Path, bench: str, binary: Path | None):
    if lang == "python":
        return [sys.executable, str(source), bench], [sys.executable, "--version"]
    if lang == "node":
        exe = os.environ.get("NODE", "node")
        return [exe, str(source), bench], [exe, "--version"]
    if lang in ("c-gcc", "c-clang", "cpp-gcc", "cpp-clang"):
        compiler = {"c-gcc": "gcc", "c-clang": "clang", "cpp-gcc": "g++", "cpp-clang": "clang++"}[lang]
        flags = ["-O2", "-std=c++17" if lang.startswith("cpp") else "-std=c11"]
        if lang.startswith("cpp"):
            flags.extend(["-x", "c++"])
        command = [compiler, *flags, str(source), "-o", str(binary), "-lm"]
        return [str(binary), bench], command
    if lang == "rust":
        compiler = os.environ.get("RUSTC", "rustc")
        return [str(binary), bench], [compiler, "--edition=2021", "-O", str(source), "-o", str(binary)]
    if lang == "go":
        compiler = os.environ.get("GO", "go")
        return [str(binary), bench], [compiler, "build", "-trimpath", "-o", str(binary), str(source)]
    if lang == "zig":
        compiler = os.environ.get("ZIG", "zig")
        return [str(binary), bench], [compiler, "build-exe", "-O", "ReleaseFast", "-lc", str(source), f"-femit-bin={binary}"]
    raise ValueError(lang)


def parse_run(stderr: str) -> tuple[float | None, int | None]:
    elapsed = re.search(r"Elapsed \(wall clock\) time \([^\n]+\):\s*([0-9:.]+)", stderr)
    rss = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", stderr)
    seconds = None
    if elapsed:
        seconds = 0.0
        for part in elapsed.group(1).split(":"):
            seconds = seconds * 60.0 + float(part)
    return seconds, int(rss.group(1)) if rss else None


def record_path(out: Path, bench: str, lang: str, compiler: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", compiler)
    return out / f"{bench}--{lang}--{safe}.json"


def run_cell(bench: str, lang: str, cores: str, runs: int, warmups: int, out: Path):
    fixture_lang = {"c-gcc": "c", "c-clang": "c", "cpp-gcc": "cpp", "cpp-clang": "cpp"}.get(lang, lang)
    ext = {"c": "c", "cpp": "cpp", "rust": "rs", "go": "go", "zig": "zig", "python": "py", "node": "js"}[fixture_lang]
    source = HERE / "fixtures" / fixture_lang / f"{bench}.{ext}"
    if lang == "zig":
        source = HERE / "fixtures/zig/driver.zig"
    if fixture_lang in ("c", "cpp"):
        source = HERE / "fixtures/c/driver.c"
    if lang == "python":
        source = HERE / "fixtures/python/driver.py"
    if lang == "node":
        source = HERE / "fixtures/node/driver.js"
    if lang == "rust":
        source = HERE / "fixtures/rust/driver.rs"
    if lang == "go":
        source = HERE / "fixtures/go/driver.go"
    compiler_path = resolved({"c-gcc":"gcc", "c-clang":"clang", "cpp-gcc":"g++", "cpp-clang":"clang++", "rust":os.environ.get("RUSTC", "rustc"), "go":os.environ.get("GO", "go"), "zig":os.environ.get("ZIG", "zig"), "python":sys.executable, "node":os.environ.get("NODE", "node")}[lang])
    if not source.is_file() or compiler_path is None:
        return None
    version_cmd = [str(compiler_path), "version"] if lang in ("go", "zig") else [str(compiler_path), "--version"]
    try:
        version_result = subprocess.run(version_cmd, capture_output=True, text=True, timeout=10)
        version = (version_result.stdout or version_result.stderr).splitlines()[0]
    except (OSError, subprocess.TimeoutExpired):
        version = str(compiler_path)
    binary = BUILD / "bin" / f"{lang}-{bench}"
    binary.parent.mkdir(parents=True, exist_ok=True)
    launch, build = command_for(lang, source, bench, binary)
    compile_s = None
    binary_bytes = None
    if lang not in ("python", "node"):
        build_start = time.perf_counter()
        built = subprocess.run(build, capture_output=True, text=True, timeout=1800)
        compile_s = time.perf_counter() - build_start
        if built.returncode != 0 or not binary.is_file():
            failed = {
                "bench": bench, "lang": lang, "compiler": version,
                "compiler_sha256": digest(compiler_path), "cores": cores,
                "runs": [], "median_s": None, "min_s": None, "stddev_s": None,
                "peak_rss_kib": None, "binary_bytes": None, "compile_s": compile_s,
                "checksum_ok": False, "status": "build_failed",
                "notes": built.stderr[-4000:],
            }
            out.mkdir(parents=True, exist_ok=True)
            record_path(out, bench, lang, version).write_text(json.dumps(failed, indent=2) + "\n")
            return failed
        binary_bytes = binary.stat().st_size

    oracle_path = ORACLE_DIR / f"{bench}.json"
    reference_checksum = None
    if lang != "python" and oracle_path.is_file():
        try:
            reference_checksum = json.loads(oracle_path.read_text()).get("checksum")
        except (OSError, json.JSONDecodeError):
            pass
    expected = str(reference_checksum) if reference_checksum is not None else None
    samples = []
    rsses = []
    errors = []
    for index in range(warmups + runs):
        command = ["taskset", "-c", cores, "/usr/bin/time", "-v", "--", *launch]
        try:
            started = time.perf_counter()
            proc = subprocess.run(command, capture_output=True, text=True, timeout=3600)
            seconds = time.perf_counter() - started
            _, rss = parse_run(proc.stderr)
            match = OUT_PATTERN.fullmatch(proc.stdout.strip())
            value = match.group(0) if match else None
            if proc.returncode != 0 or value is None or seconds is None or rss is None:
                errors.append({"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr[-2000:]})
                continue
            if expected is None:
                expected = value
            if value != expected:
                errors.append({"expected": expected, "actual": value})
            rsses.append(rss)
            if index >= warmups:
                samples.append(seconds)
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append({"error": str(exc)})
    ok = len(samples) == runs and not errors
    result = {
        "bench": bench, "lang": lang, "compiler": version,
        "compiler_sha256": digest(compiler_path), "cores": cores,
        "runs": samples,
        "median_s": statistics.median(samples) if samples else None,
        "min_s": min(samples) if samples else None,
        "stddev_s": statistics.pstdev(samples) if samples else None,
        "peak_rss_kib": max(rsses) if rsses else None,
        "binary_bytes": binary_bytes, "compile_s": compile_s,
        "checksum_ok": ok, "status": "ok" if ok else "run_failed",
        "checksum": expected, "notes": f"{warmups} warmups; high-resolution process wall time; timed samples pinned with taskset -c {cores}; /usr/bin/time -v records peak RSS.",
    }
    if lang.startswith("cpp"):
        result["notes"] += " The shared C-compatible translation unit is parsed as GNU++17; this compares compiler front ends, not idiomatic C++ container code."
    if errors:
        result["errors"] = errors
    out.mkdir(parents=True, exist_ok=True)
    if lang == "python" and expected is not None:
        oracle_path.parent.mkdir(parents=True, exist_ok=True)
        oracle_path.write_text(json.dumps({"bench": bench, "checksum": expected, "source": str(source)}) + "\n")
    record_path(out, bench, lang, version).write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    args = cli()
    benches = [x.strip() for x in args.benches.split(",") if x.strip()]
    langs = [x.strip() for x in args.languages.split(",") if x.strip()]
    unknown = set(benches) - set(BENCHES)
    if unknown or args.runs < 5 or args.warmups < 1:
        raise SystemExit(f"unknown benchmarks={sorted(unknown)}; runs must be >=5 and warmups >=1")
    args.output = args.output.resolve()
    for lang in langs:
        if lang not in LANGS:
            raise SystemExit(f"unknown language: {lang}")
    for bench in benches:
        for lang in langs:
            result = run_cell(bench, lang, args.cores, args.runs, args.warmups, args.output)
            if result is None:
                print(f"{bench:20} {lang:10} missing fixture or compiler", flush=True)
            else:
                print(f"{bench:20} {lang:10} {result.get('status')}", flush=True)


if __name__ == "__main__":
    main()

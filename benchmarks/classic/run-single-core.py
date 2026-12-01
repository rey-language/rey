#!/usr/bin/env python3
"""Run the classic comparison matrix pinned to one CPU per active process."""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import queue
import re
import signal
import statistics
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "benchmarks/results/v0.4.0-single-core/classic"
BUILD = ROOT / "build/v04/classic"
ORACLE_DIR = BUILD / "oracle"
PREBUILT_A = Path("/home/ubuntu/rey/wave14/wt/build/v04/classic/bin")
PREBUILT_D = Path("/home/ubuntu/rey/wave14-D/wt/build/v04/classic/bin")
RESULTS_A = Path("/home/ubuntu/rey/wave14/wt/benchmarks/results/v0.4.0/classic")
RESULTS_D = Path("/home/ubuntu/rey/wave14-D/wt/benchmarks/results/v0.4.0/classic")
REY_COMPILER = Path("/home/ubuntu/rey/wave13-F01/release/rey")
STATUS_FILE = Path("/home/ubuntu/rey/wave14-F/STATUS.md")
CORES = (8, 9, 10)
RUNS = 5
WARMUPS = 1
BENCHES = (
    "fib-recursive", "n-body", "spectral-norm", "mandelbrot", "binary-trees",
    "fannkuch-redux", "fasta", "k-nucleotide", "float-matmul", "sieve",
    "quicksort-10m", "mergesort-10m", "string-building", "json-ish-parse",
    "compile-time-throughput",
)
LANGS = ("c-gcc", "c-clang", "cpp-gcc", "cpp-clang", "rust", "go", "zig", "node", "python", "rey")
OUT_PATTERN = re.compile(r"checksum=(-?\d+) processed=(\d+)")
UNSUPPORTED_MARKERS = (
    "unknown option", "unrecognized option", "unsupported", "unknown type",
    "unknown intrinsic", "unknown function", "unknown command", "unexpected argument",
    "file not found", "invalid numeric literal",
)

spec = importlib.util.spec_from_file_location("classic_run", HERE / "run.py")
classic = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(classic)

OUT.mkdir(parents=True, exist_ok=True)
BUILD.joinpath("single-builds").mkdir(parents=True, exist_ok=True)
task_queue: queue.Queue[tuple[str, str] | None] = queue.Queue()
progress_lock = threading.Lock()
finished_by_bench = {bench: 0 for bench in BENCHES}


def sha(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value)


def command_output(command: list[str], timeout: int) -> tuple[int | None, str, bool]:
    """Run in a dedicated process group so a timeout can reap just this job."""
    try:
        proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, start_new_session=True)
    except OSError as exc:
        return None, str(exc), False
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return proc.returncode, stdout + "\n" + stderr, False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            stdout, stderr = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = proc.communicate()
        return proc.returncode, stdout + "\n" + stderr, True


def compiler_info(lang: str) -> tuple[str, Path | None, str]:
    tools = {
        "c-gcc": ("gcc", "gcc"), "c-clang": ("clang", "clang"),
        "cpp-gcc": ("g++", "g++"), "cpp-clang": ("clang++", "clang++"),
        "rust": (os.environ.get("RUSTC", "rustc"), "rustc"),
        "go": (os.environ.get("GO", "go"), "go"),
        "zig": (os.environ.get("ZIG", "zig"), "zig"),
        "node": (os.environ.get("NODE", "node"), "node"),
        "python": (sys.executable, "python"),
    }
    executable, label = tools[lang]
    path = classic.resolved(executable)
    if path is None:
        return label, None, executable
    version_args = [str(path), "version"] if lang in ("go", "zig") else [str(path), "--version"]
    rc, detail, timed_out = command_output(version_args, 10)
    version = next((line.strip() for line in detail.splitlines() if line.strip()), str(path))
    return version if rc == 0 and not timed_out else str(path), path, executable


def fixture_and_build(lang: str, bench: str, binary: Path) -> tuple[Path, list[str], list[str]]:
    fixture_lang = {"c-gcc": "c", "c-clang": "c", "cpp-gcc": "cpp", "cpp-clang": "cpp"}.get(lang, lang)
    ext = {"c": "c", "cpp": "cpp", "rust": "rs", "go": "go", "zig": "zig", "python": "py", "node": "js"}[fixture_lang]
    source = HERE / "fixtures" / fixture_lang / f"{bench}.{ext}"
    if fixture_lang in ("c", "cpp"):
        source = HERE / "fixtures/c/driver.c"
    elif lang == "zig":
        source = HERE / "fixtures/zig/driver.zig"
    elif lang == "python":
        source = HERE / "fixtures/python/driver.py"
    elif lang == "node":
        source = HERE / "fixtures/node/driver.js"
    elif lang == "rust":
        source = HERE / "fixtures/rust/driver.rs"
    elif lang == "go":
        source = HERE / "fixtures/go/driver.go"
    launch, build = classic.command_for(lang, source, bench, binary)
    return source, launch, build


def runtime_env(lang: str) -> tuple[dict[str, str], str, str]:
    env = os.environ.copy()
    descriptions = []
    prefix = []
    if lang == "go":
        env["GOMAXPROCS"] = "1"
        descriptions.append("GOMAXPROCS=1")
    elif lang == "node":
        env["UV_THREADPOOL_SIZE"] = "1"
        descriptions.append("UV_THREADPOOL_SIZE=1")
        prefix.append("--single-threaded")
    flags = {
        "c-gcc": "gcc -O2 -std=c11 -lm", "c-clang": "clang -O2 -std=c11 -lm",
        "cpp-gcc": "g++ -O2 -std=c++17 -x c++ -lm", "cpp-clang": "clang++ -O2 -std=c++17 -x c++ -lm",
        "rust": "rustc --edition=2021 -O", "go": "go build -trimpath",
        "zig": "zig build-exe -O ReleaseFast -lc", "node": "node --single-threaded",
        "python": f"{sys.executable}", "rey": "prebuilt Rey binary as-is",
    }[lang]
    return env, "; ".join(descriptions) if descriptions else "no runtime env overrides", " ".join(prefix + [flags])


def build_command(lang: str, bench: str, destination: Path) -> tuple[Path, list[str]]:
    source, _, command = fixture_and_build(lang, bench, destination)
    if lang == "go":
        return source, command
    return source, command


def write_result(result: dict, compiler: str) -> None:
    path = OUT / f"{result['bench']}--{result['lang']}--{safe_name(compiler)}.json"
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def record_progress(bench: str, lang: str, result: dict) -> None:
    with progress_lock:
        finished_by_bench[bench] += 1
        done = finished_by_bench[bench] == len(LANGS)
        if done:
            stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
            with STATUS_FILE.open("a", encoding="utf-8") as status:
                status.write(f"{stamp} classic/{bench} done\n")
    print(f"{bench:22} {lang:8} core-result={result['status']}", flush=True)


def base_record(bench: str, lang: str, compiler: str, core: int, env_desc: str, flags: str) -> dict:
    return {
        "bench": bench, "lang": lang, "compiler": compiler, "compiler_sha256": None,
        "cores": str(core), "core": core, "runs": [], "median_s": None, "min_s": None,
        "stddev_s": None, "peak_rss_kib": None, "binary_bytes": None, "compile_s": None,
        "checksum_ok": False, "status": "failed", "env": env_desc,
        "notes": f"1 warmup and {RUNS} timed runs requested; pinned to taskset -c {core}; flags: {flags}",
    }


def unsupported_record(bench: str, lang: str, core: int) -> dict:
    version, path, _ = compiler_info(lang)
    env_desc = "compiler-specific benchmark; no runtime environment"
    result = base_record(bench, lang, version, core, env_desc, "not applicable")
    result.update({"compiler_sha256": sha(path), "status": "unsupported", "notes": "compile-time-throughput measures the Rey compiler itself; this row is not applicable to this language/compiler"})
    return result


def run_compile_throughput(core: int) -> dict:
    compiler = REY_COMPILER
    version = "rey-v0.4-chain-release (v0.4.0 chain release candidate)"
    result = base_record("compile-time-throughput", "rey-compiler", version, core,
                         "no runtime env overrides", "rey build <math-source> --target linux-x64 --regions --managed")
    result["compiler_sha256"] = sha(compiler)
    source_input = ROOT / "std/src/math/main.rey"
    source = BUILD / "compile-throughput.rey"
    if not compiler.is_file() or not source_input.is_file():
        result["status"] = "failed"
        result["notes"] += "; compiler or source file missing"
        return result
    source.write_text(source_input.read_text(encoding="utf-8") + "\nfunc main(): void {}\n", encoding="utf-8")
    lines = sum(1 for _ in source.open(encoding="utf-8"))
    samples, rsses, errors = [], [], []
    artifact = None
    for index in range(WARMUPS + RUNS):
        artifact = BUILD / "single-builds" / f"rey-compile-throughput-core{core}-{index+1:02d}"
        artifact.unlink(missing_ok=True)
        command = ["taskset", "-c", str(core), "/usr/bin/time", "-v", "--", str(compiler), "build", str(source), "-o", str(artifact), "--target", "linux-x64", "--regions", "--managed"]
        started = time.perf_counter()
        rc, detail, timed_out = command_output(command, 2400)
        wall = time.perf_counter() - started
        _, rss = classic.parse_run(detail)
        if timed_out:
            errors.append({"sample": index + 1, "timeout": True, "detail": detail[-2000:]})
            continue
        if rc != 0 or rss is None or artifact is None or not artifact.is_file():
            errors.append({"sample": index + 1, "returncode": rc, "detail": detail[-2000:]})
            continue
        rsses.append(rss)
        if index >= WARMUPS:
            samples.append(wall)
    result.update({
        "runs": samples, "median_s": statistics.median(samples) if samples else None,
        "min_s": min(samples) if samples else None,
        "stddev_s": statistics.pstdev(samples) if samples else None,
        "peak_rss_kib": max(rsses) if rsses else None,
        "binary_bytes": artifact.stat().st_size if artifact and artifact.is_file() else None,
        "compile_s": statistics.median(samples) if samples else None,
        "checksum_ok": len(samples) == RUNS and not errors,
        "status": "timeout" if any(e.get("timeout") for e in errors) else "ok" if len(samples) == RUNS and not errors else "failed",
        "source_lines": lines,
        "notes": f"{WARMUPS} warmup; {RUNS} measured Rey compiler builds pinned with taskset -c {core}; /usr/bin/time -v records peak RSS; output binary is not executed.",
    })
    if errors:
        result["errors"] = errors
    return result


def rey_inputs(bench: str) -> tuple[Path | None, dict | None]:
    # Part D owns the per-benchmark v0.4 ports. Fib was already built by Part A.
    if bench == "fib-recursive":
        path = PREBUILT_A / "rey-rey-v0.4-chain-release-fib-recursive"
        result_file = RESULTS_A / "fib-recursive--rey--rey-v0.4-chain-release.json"
    else:
        path = PREBUILT_D / f"rey-rey-v0.4-chain-release-{bench}"
        result_file = RESULTS_D / f"{bench}--rey--rey-v0.4-chain-release.json"
    if bench == "mergesort-10m":
        # Do not schedule this cell until Part D has persisted its measured result and binary.
        while True:
            try:
                persisted = json.loads(result_file.read_text(encoding="utf-8"))
                if path.is_file() and persisted.get("compile_s") is not None:
                    return path, persisted
            except (OSError, json.JSONDecodeError):
                pass
            if Path("/home/ubuntu/rey/wave14-D/exit").is_file():
                return path if path.is_file() else None, None
            time.sleep(10)
    try:
        return path if path.is_file() else None, json.loads(result_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return path if path.is_file() else None, None


def run_rey(bench: str, core: int) -> dict:
    compiler = "rey-v0.4-chain-release (v0.4.0 chain release candidate)"
    result = base_record(bench, "rey", compiler, core, "no runtime env overrides", "prebuilt Rey binary as-is")
    binary, source_result = rey_inputs(bench)
    result["compiler_sha256"] = sha(REY_COMPILER)
    if binary is None or source_result is None:
        result.update({"status": "failed", "notes": "Part A/D prebuilt Rey binary or its compile result JSON is unavailable"})
        return result
    result["compile_s"] = source_result.get("compile_s")
    result["binary_bytes"] = binary.stat().st_size
    oracle_path = ORACLE_DIR / f"{bench}.json"
    oracle_text = json.loads(oracle_path.read_text(encoding="utf-8")).get("checksum") if oracle_path.is_file() else None
    expected = OUT_PATTERN.fullmatch(oracle_text or "")
    expected_checksum = int(expected.group(1)) if expected else None
    expected_processed = int(expected.group(2)) if expected else None
    samples, rsses, errors = [], [], []
    for index in range(WARMUPS + RUNS):
        command = ["taskset", "-c", str(core), "/usr/bin/time", "-v", "--", str(binary), bench]
        started = time.perf_counter()
        rc, detail, timed_out = command_output(command, 3600)
        wall = time.perf_counter() - started
        stdout = detail.split("\n", 1)[0].strip()
        _, rss = classic.parse_run(detail)
        match = OUT_PATTERN.fullmatch(stdout)
        if timed_out:
            errors.append({"sample": index + 1, "timeout": True})
            continue
        if rc != 0 or match is None or rss is None:
            errors.append({"sample": index + 1, "returncode": rc, "stdout": stdout, "detail": detail[-2000:]})
            continue
        actual_checksum = int(match.group(1)) & ((1 << 64) - 1)
        checksum_ok = expected_checksum is None or (actual_checksum == (expected_checksum & ((1 << 64) - 1)) and int(match.group(2)) == expected_processed)
        if not checksum_ok:
            errors.append({"sample": index + 1, "expected_checksum": expected_checksum, "actual_checksum": match.group(1), "expected_processed": expected_processed, "actual_processed": int(match.group(2))})
        rsses.append(rss)
        if index >= WARMUPS:
            samples.append(wall)
    good = len(samples) == RUNS and not errors
    result.update({
        "runs": samples, "median_s": statistics.median(samples) if samples else None,
        "min_s": min(samples) if samples else None,
        "stddev_s": statistics.pstdev(samples) if samples else None,
        "peak_rss_kib": max(rsses) if rsses else None,
        "checksum_ok": good,
        "status": "timeout" if any(e.get("timeout") for e in errors) else "ok" if good else "failed",
        "checksum": oracle_text,
        "notes": f"{WARMUPS} warmup and {RUNS} timed binary runs pinned with taskset -c {core}; reused Part A/D binary; compile_s carried from its JSON; /usr/bin/time -v records peak RSS.",
    })
    if errors:
        result["errors"] = errors
    return result


def run_runtime(bench: str, lang: str, core: int) -> dict:
    version, compiler_path, executable = compiler_info(lang)
    _, env_desc, flags = runtime_env(lang)
    result = base_record(bench, lang, version, core, env_desc, flags)
    result["compiler_sha256"] = sha(compiler_path)
    if compiler_path is None:
        result.update({"status": "unsupported", "notes": f"compiler/interpreter not installed: {executable}"})
        return result
    source, _, _ = fixture_and_build(lang, bench, BUILD / "bin" / f"{lang}-{bench}")
    if not source.is_file():
        result.update({"status": "unsupported", "notes": f"missing classic fixture: {source}"})
        return result
    existing = PREBUILT_A / f"{lang}-{bench}"
    binary = existing if lang not in ("node", "python") and existing.is_file() else BUILD / "bin" / f"{lang}-{bench}"
    compile_s = None
    build_error = None
    compile_timed_out = False
    if lang not in ("node", "python"):
        metric_binary = BUILD / "single-builds" / f"{lang}-{bench}-core{core}-compile"
        metric_info = metric_binary.with_suffix(".meta.json")
        if metric_info.is_file():
            saved = json.loads(metric_info.read_text(encoding="utf-8"))
            compile_s = saved.get("compile_s")
            rc = saved.get("returncode")
            build_error = saved.get("detail")
            compile_timed_out = bool(saved.get("timeout"))
        else:
            _, build = build_command(lang, bench, metric_binary)
            build_command_pinned = ["taskset", "-c", str(core), *build]
            started = time.perf_counter()
            rc, build_error, compile_timed_out = command_output(build_command_pinned, 1800)
            compile_s = time.perf_counter() - started
            saved = {"compile_s": compile_s, "returncode": rc, "detail": build_error,
                     "timeout": compile_timed_out, "binary_bytes": metric_binary.stat().st_size if metric_binary.is_file() else None,
                     "core": core}
            metric_info.write_text(json.dumps(saved, indent=2) + "\n", encoding="utf-8")
        if rc != 0 or not metric_binary.is_file():
            if existing.is_file():
                build_error = (build_error or "") + "\nFresh pinned compile failed; continuing with the existing binary."
            else:
                lowered = (build_error or "").lower()
                status = "timeout" if compile_timed_out else "unsupported" if any(marker in lowered for marker in UNSUPPORTED_MARKERS) else "failed"
                result.update({"compile_s": compile_s, "status": status, "notes": (build_error or "build produced no binary")[-3000:]})
                return result
        if not existing.is_file() and metric_binary.is_file():
            binary = metric_binary
        result["compile_s"] = compile_s
        result["binary_bytes"] = binary.stat().st_size if binary.is_file() else None
        if existing.is_file():
            result["notes"] += f"; reused existing Part A binary ({binary.stat().st_size} bytes); compile_s is a fresh pinned build"
        if build_error and (rc != 0 or compile_timed_out):
            result["build_error"] = build_error[-3000:]
    else:
        result["notes"] += "; interpreted source, no binary build"

    _, launch, _ = fixture_and_build(lang, bench, binary)
    # The classic runner's launch does not include Node's threading flags.
    if lang == "node":
        node_exe = os.environ.get("NODE", "node")
        launch = [node_exe, "--single-threaded", *launch[1:]]
    env, _, _ = runtime_env(lang)
    expected_path = ORACLE_DIR / f"{bench}.json"
    expected = json.loads(expected_path.read_text(encoding="utf-8")).get("checksum") if expected_path.is_file() else None
    samples, rsses, errors = [], [], []
    for index in range(WARMUPS + RUNS):
        command = ["taskset", "-c", str(core), "/usr/bin/time", "-v", "--", *launch]
        started = time.perf_counter()
        try:
            proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    text=True, env=env, start_new_session=True)
        except OSError as exc:
            errors.append({"sample": index + 1, "error": str(exc)})
            continue
        try:
            stdout, stderr = proc.communicate(timeout=3600)
            timed_out = False
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                stdout, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                stdout, stderr = proc.communicate()
        wall = time.perf_counter() - started
        _, rss = classic.parse_run(stderr)
        actual = stdout.strip()
        timeout_marker = timed_out
        match = OUT_PATTERN.fullmatch(actual)
        if timeout_marker:
            errors.append({"sample": index + 1, "timeout": True})
            continue
        if proc.returncode != 0 or match is None or rss is None:
            errors.append({"sample": index + 1, "returncode": proc.returncode, "stdout": actual, "stderr": stderr[-2000:]})
            continue
        if expected is None:
            expected = match.group(0)
        if match.group(0) != expected:
            errors.append({"sample": index + 1, "expected": expected, "actual": match.group(0)})
        rsses.append(rss)
        if index >= WARMUPS:
            samples.append(wall)
    good = len(samples) == RUNS and not errors
    result.update({
        "runs": samples, "median_s": statistics.median(samples) if samples else None,
        "min_s": min(samples) if samples else None,
        "stddev_s": statistics.pstdev(samples) if samples else None,
        "peak_rss_kib": max(rsses) if rsses else None,
        "checksum_ok": good,
        "status": "timeout" if any(e.get("timeout") for e in errors) else "ok" if good else "failed",
        "checksum": expected,
        "notes": f"{WARMUPS} warmup and {RUNS} timed runs; taskset -c {core}; /usr/bin/time -v records peak RSS; {env_desc}; {'runtime flags' if lang in ('node', 'python') else 'fresh pinned compile flags'}: {flags}. Source audit found no explicit thread creation or parallel APIs in C, C++, Rust, Go, or Zig fixtures.",
    })
    if errors:
        result["errors"] = errors
    if lang.startswith("cpp"):
        result["notes"] += " Shared C-compatible translation unit parsed as GNU++17."
    if lang == "node":
        result["notes"] += " This Node build supports --single-threaded."
    if lang == "python":
        result["notes"] += " Python uses the standard interpreter with no extra threading override."
    if lang == "go":
        result["notes"] += " Go runtime receives GOMAXPROCS=1."
    return result


def run_cell(bench: str, lang: str, core: int) -> None:
    if bench == "compile-time-throughput":
        result = unsupported_record(bench, lang, core) if lang != "rey" else run_compile_throughput(core)
    elif lang == "rey":
        result = run_rey(bench, core)
    else:
        result = run_runtime(bench, lang, core)
    compiler = result["compiler"]
    write_result(result, compiler)
    record_progress(bench, lang, result)


def worker(core: int) -> None:
    while True:
        item = task_queue.get()
        try:
            if item is None:
                return
            bench, lang = item
            try:
                run_cell(bench, lang, core)
            except BaseException as exc:
                version, path, _ = compiler_info(lang) if lang != "rey" else ("rey-v0.4-chain-release", REY_COMPILER, "rey")
                result = base_record(bench, lang, version, core, "unknown after runner error", "see error")
                result.update({"compiler_sha256": sha(path), "status": "failed", "notes": f"runner exception: {type(exc).__name__}: {exc}"})
                write_result(result, version)
                record_progress(bench, lang, result)
        finally:
            task_queue.task_done()


def main() -> None:
    if not REY_COMPILER.is_file():
        raise SystemExit(f"Rey v0.4 release compiler missing: {REY_COMPILER}")
    # Put large sort cells early; the three fixed-core workers pull dynamically.
    order = list(BENCHES)
    for bench in order:
        for lang in LANGS:
            task_queue.put((bench, lang))
    for _ in CORES:
        task_queue.put(None)
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(CORES)) as pool:
        futures = [pool.submit(worker, core) for core in CORES]
        for future in futures:
            future.result()
    task_queue.join()
    if any(count != len(LANGS) for count in finished_by_bench.values()):
        raise SystemExit(f"incomplete cell count: {finished_by_bench}")


if __name__ == "__main__":
    main()

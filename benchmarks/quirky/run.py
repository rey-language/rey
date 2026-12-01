#!/usr/bin/env python3
"""Build and measure the Wave 14 quirky kernels on the assigned CPU set."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import queue
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[2]
QUIRKY = ROOT / "benchmarks" / "quirky"
SOURCES = QUIRKY / "sources"
FIXTURES = QUIRKY / "fixtures"
RESULTS = ROOT / "benchmarks" / "results" / "v0.4.0" / "quirky"
CORES = (6, 7, 8, 9, 10)
REPEATS = 5
BENCHES = (
    "ackermann", "collatz", "tak", "hofstadter_q", "brainfuck_mandel",
    "game_of_life", "langtons_ant", "leibniz_pi", "forth_interpreter",
    "allocation_storm", "linked_list_churn", "branch_torture",
    "integer_overflow", "quine_self_print", "huge_dispatch", "tail_call_loop",
)
EXPECTED = {
    "ackermann": "204500",
    "collatz": "17647279",
    "tak": "100",
    "hofstadter_q": "10199999301",
    "brainfuck_mandel": "51135393",
    "game_of_life": "934020",
    "langtons_ant": "420630318",
    "leibniz_pi": "3141590653",
    "forth_interpreter": "980000",
    "allocation_storm": "4043858000000",
    "linked_list_churn": "654993450000",
    "branch_torture": "141235466",
    "integer_overflow": "1715846193",
    "quine_self_print": "3769411414",
    "huge_dispatch": "1737553818",
    "tail_call_loop": "6000",
}
TIME_RSS = re.compile(r"Maximum resident set size \(kbytes\):\s*(\d+)")
CHECKSUM = re.compile(r"^checksum=(-?\d+)\s*$", re.MULTILINE)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def executable(name: str) -> Path:
    found = shutil.which(name)
    if not found and name == "rustc":
        rustup = Path.home() / ".cargo" / "bin" / "rustup"
        if rustup.is_file():
            found = subprocess.check_output([str(rustup), "which", "rustc"], text=True).strip()
    if not found:
        raise FileNotFoundError(f"required executable is unavailable: {name}")
    return Path(found).resolve()


def run_build(cmd: Sequence[str]) -> tuple[float, str]:
    start = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    elapsed = time.perf_counter() - start
    if proc.returncode:
        raise RuntimeError(f"build failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr[-8000:]}")
    return elapsed, proc.stderr


@dataclass
class Candidate:
    lang: str
    compiler: str
    compiler_path: Path
    version: str
    command: list[str]
    binary_bytes: int
    compile_s: float
    compiler_sha256: str
    notes: str = ""
    supported: bool = True
    supported_benches: set[str] | None = None
    argument_bench: bool = False
    fixed_command: bool = False
    commands_by_bench: dict[str, list[str]] | None = None

    def invocation(self, bench: str) -> list[str]:
        if self.commands_by_bench is not None and bench in self.commands_by_bench:
            return list(self.commands_by_bench[bench])
        if self.fixed_command:
            return list(self.command)
        if self.argument_bench:
            return [*self.command, bench]
        return [*self.command, bench, str(FIXTURES)]


def build_candidates(outdir: Path, selected: set[str] | None) -> list[Candidate]:
    outdir.mkdir(parents=True, exist_ok=True)
    csrc = SOURCES / "quirky.c"
    rustsrc = SOURCES / "quirky.rs"
    gosrc = SOURCES / "quirky.go"
    zigsrc = SOURCES / "quirky.zig"
    py_src = SOURCES / "quirky.py"
    js_src = SOURCES / "quirky.js"
    candidates: list[Candidate] = []

    def want(lang: str) -> bool:
        return selected is None or lang.lower() in selected

    def add_compiled(lang: str, compiler: str, compiler_path: Path, version: str, cmd: list[str], binary: Path, notes: str = "") -> None:
        elapsed, _ = run_build(cmd)
        candidates.append(Candidate(lang, compiler, compiler_path, version, [str(binary)], binary.stat().st_size, elapsed, sha256_file(compiler_path), notes))

    if want("c"):
        gcc = executable("gcc")
        gcc_ver = subprocess.check_output([str(gcc), "--version"], text=True).splitlines()[0]
        p = outdir / "quirky-c-gcc"
        add_compiled("C", "gcc -O2", gcc, gcc_ver, [str(gcc), "-O2", str(csrc), "-o", str(p)], p)
        clang = executable("clang")
        clang_ver = subprocess.check_output([str(clang), "--version"], text=True).splitlines()[0]
        p = outdir / "quirky-c-clang"
        add_compiled("C", "clang -O2", clang, clang_ver, [str(clang), "-O2", str(csrc), "-o", str(p)], p)
    if want("c++"):
        gxx = executable("g++")
        gxx_ver = subprocess.check_output([str(gxx), "--version"], text=True).splitlines()[0]
        p = outdir / "quirky-cpp-g++"
        add_compiled("C++", "g++ -O2", gxx, gxx_ver, [str(gxx), "-O2", "-x", "c++", str(csrc), "-o", str(p)], p, "C-compatible source compiled in C++ mode.")
        clangxx = executable("clang++")
        clangxx_ver = subprocess.check_output([str(clangxx), "--version"], text=True).splitlines()[0]
        p = outdir / "quirky-cpp-clang++"
        add_compiled("C++", "clang++ -O2", clangxx, clangxx_ver, [str(clangxx), "-O2", "-x", "c++", str(csrc), "-o", str(p)], p, "C-compatible source compiled in C++ mode.")
    if want("rust"):
        rustc = executable("rustc")
        rust_ver = subprocess.check_output([str(rustc), "--version"], text=True).strip()
        p = outdir / "quirky-rust"
        add_compiled("Rust", "rustc -O", rustc, rust_ver, [str(rustc), "-O", str(rustsrc), "-o", str(p)], p)
    if want("go"):
        go = executable("go")
        go_ver = subprocess.check_output([str(go), "version"], text=True).strip()
        p = outdir / "quirky-go"
        add_compiled("Go", "go build", go, go_ver, [str(go), "build", "-trimpath", "-ldflags=-s -w", "-o", str(p), str(gosrc)], p)
    if want("zig"):
        zig_py = Path("/home/ubuntu/rey/wave14-shared/zig-python")
        zig_bin = zig_py / "ziglang" / "zig"
        if not zig_bin.exists():
            raise FileNotFoundError(f"Zig binary not found under {zig_py}")
        zig_ver = subprocess.check_output([sys.executable, "-m", "ziglang", "version"], text=True, env={**os.environ, "PYTHONPATH": str(zig_py)}).strip()
        p = outdir / "quirky-zig"
        env = {**os.environ, "PYTHONPATH": str(zig_py)}
        start = time.perf_counter()
        proc = subprocess.run([sys.executable, "-m", "ziglang", "build-exe", str(zigsrc), "-O", "ReleaseFast", "-lc", f"-femit-bin={p}"], cwd=ROOT, env=env, text=True, capture_output=True)
        elapsed = time.perf_counter() - start
        if proc.returncode:
            raise RuntimeError(f"Zig build failed:\n{proc.stderr[-8000:]}")
        candidates.append(Candidate("Zig", f"zig {zig_ver} ReleaseFast", zig_bin.resolve(), f"Zig {zig_ver}", [str(p)], p.stat().st_size, elapsed, sha256_file(zig_bin.resolve())))
    if want("python"):
        py = executable("python3")
        py_ver = subprocess.check_output([str(py), "--version"], text=True).strip()
        candidates.append(Candidate("Python 3", py_ver, py, py_ver, [str(py), str(py_src)], 0, 0.0, sha256_file(py), f"Interpreted source size: {py_src.stat().st_size} bytes."))
    if want("node"):
        node = executable("node")
        node_ver = subprocess.check_output([str(node), "--version"], text=True).strip()
        candidates.append(Candidate("Node.js", f"Node.js {node_ver}", node, node_ver, [str(node), str(js_src)], 0, 0.0, sha256_file(node), f"Interpreted source size: {js_src.stat().st_size} bytes."))
    if want("rey"):
        candidates.extend(build_rey_candidates(outdir))
    if want("bend"):
        candidates.extend(build_bend_candidates(outdir))
    return candidates


REY_SUPPORTED = {
    "ackermann", "collatz", "tak", "leibniz_pi", "forth_interpreter",
    "branch_torture", "integer_overflow", "huge_dispatch", "tail_call_loop",
}


def build_rey_candidates(outdir: Path) -> list[Candidate]:
    controls_path = Path("/home/ubuntu/rey/wave14-shared/compilers.json")
    controls = json.loads(controls_path.read_text()) if controls_path.is_file() else []
    known = {entry.get("path") for entry in controls}
    required = [
        {
            "name": "rey-v0.4-F03-seed-S2",
            "path": "/home/ubuntu/rey/wave13-F03/attempt1/out/S2",
            "version": "v0.4.0 F03-fixed S2 (headline)",
            "sha256": "35b411330c4c92b7cca7fbb0fc20ca995e8d1837dc76d33aeee5748f2577e122",
        },
        {
            "name": "rey-v0.4-chain-release",
            "path": "/home/ubuntu/rey/wave13-F01/release/rey",
            "version": "v0.4.0 chain release candidate",
            "sha256": "365ffa8cb8b87119df34bad4c08e114b5ebf44b0907af8887b95abb94cfd7e83",
        },
    ]
    for item in required:
        if item["path"] not in known:
            controls.append(item)
    source = SOURCES / "quirky.rey"
    entries: list[tuple[dict, Path, str] | Candidate] = []
    unique: dict[str, tuple[dict, Path, str]] = {}
    candidates: list[Candidate] = []
    for entry in controls:
        compiler_path = Path(entry["path"])
        expected_sha = entry.get("sha256", "")
        name = entry.get("name", compiler_path.name)
        version = entry.get("version", "unknown")
        if not compiler_path.is_file():
            entries.append(Candidate("Rey", name, compiler_path, version, [], 0, 0.0, expected_sha, f"unsupported: compiler file is missing at {compiler_path}", False, REY_SUPPORTED, True))
            continue
        actual_sha = sha256_file(compiler_path)
        if expected_sha and actual_sha != expected_sha:
            entries.append(Candidate("Rey", name, compiler_path, version, [], 0, 0.0, actual_sha, f"unsupported: compiler SHA-256 differs from compilers.json ({expected_sha})", False, REY_SUPPORTED, True))
            continue
        info = (entry, compiler_path, actual_sha)
        entries.append(info)
        unique.setdefault(actual_sha, info)

    def build_one(index: int, info: tuple[dict, Path, str]):
        entry, compiler_path, actual_sha = info
        name = entry.get("name", compiler_path.name)
        binary = outdir / f"quirky-rey-{actual_sha[:12]}"
        cmd = ["taskset", "-c", str(CORES[index % len(CORES)]), str(compiler_path), "build", str(source), "-o", str(binary), "--target", "linux-x64", "--regions", "--managed"]
        started = time.perf_counter()
        proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        elapsed = time.perf_counter() - started
        if proc.returncode or not binary.is_file():
            detail = (proc.stderr or proc.stdout).strip()[-1800:]
            detail = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", detail) or f"compiler exited with status {proc.returncode} and no diagnostic"
            note = f"unsupported: compiler could not build the matched scalar benchmark source ({detail})"
            return ([], elapsed, 0, name, False, note)
        detail = "The compiler source supports scalar kernels. Dynamic arrays, object churn, and Brainfuck are recorded unsupported because the native managed backend rejects the needed collection and I/O features."
        if not os.access(binary, os.X_OK):
            os.chmod(binary, binary.stat().st_mode | 0o111)
            detail += " The compiler emitted a valid ELF image without executable mode bits; the runner added those bits before invocation."
        return ([str(binary)], elapsed, binary.stat().st_size, name, True, detail)

    built_by_hash = {}
    unique_items = list(unique.items())
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(len(CORES), len(unique_items)))) as pool:
        futures = {sha: pool.submit(build_one, index, info) for index, (sha, info) in enumerate(unique_items)}
        for sha, future in futures.items():
            built_by_hash[sha] = future.result()

    for item in entries:
        if isinstance(item, Candidate):
            candidates.append(item)
            continue
        entry, compiler_path, actual_sha = item
        name = entry.get("name", compiler_path.name)
        version = entry.get("version", "unknown")
        command, compile_s, binary_bytes, first_name, built, detail = built_by_hash[actual_sha]
        note = detail
        if name != first_name:
            note = f"Byte-identical compiler alias of {first_name}; reuses its source-build outcome. {detail}"
        candidates.append(Candidate("Rey", name, compiler_path, version, command, binary_bytes, compile_s, actual_sha, note, built, REY_SUPPORTED, True))
    return candidates


def build_bend_candidates(outdir: Path) -> list[Candidate]:
    bend = Path("/home/ubuntu/rey/bench-bend/bend-home/bin/bend")
    sources = {
        "tail_call_loop": SOURCES / "tail_call_loop.bend",
        "forth_interpreter": SOURCES / "forth_interpreter.bend",
    }
    supported = set(sources)
    if not bend.is_file():
        return [Candidate("Bend", "Bend unavailable", bend, "unknown", [], 0, 0.0, "", "unsupported: Bend executable is missing", False, supported, fixed_command=True)]
    bend_version = subprocess.check_output([str(bend), "version"], text=True).strip()
    bend_hash = sha256_file(bend)
    cpu_commands = {bench: [str(bend), str(source)] for bench, source in sources.items()}
    matched_note = "Matched fixtures: tail_call_loop and forth_interpreter. No matched Bend implementations were added for the other 14 kernels; collection, fixture I/O, and scalar ports are unmeasured."
    cpu_note = matched_note + " HVM invocation includes parsing/checking; no separate binary is produced. Both fixtures use @unsafe recursion because the checker does not prove arithmetic countdown, and bend --check-only reports those proof failures."
    cpu_size = sum(source.stat().st_size for source in sources.values())
    candidates = [Candidate("Bend/HVM CPU", f"{bend_version} HVM CPU", bend, bend_version, cpu_commands["tail_call_loop"], 0, 0.0, bend_hash, f"Combined Bend source size: {cpu_size} bytes. {cpu_note}", True, supported, fixed_command=True, commands_by_bench=cpu_commands)]

    clang = executable("clang")
    clang_version = subprocess.check_output([str(clang), "--version"], text=True).splitlines()[0]
    c_commands: dict[str, list[str]] = {}
    c_bytes = 0
    compile_s = 0.0
    c_failures = []
    for bench, source in sources.items():
        slug = re.sub(r"[^a-z0-9]+", "-", bench.lower()).strip("-")
        c_source = outdir / f"bend-{slug}.c"
        binary = outdir / f"bend-{slug}-c"
        start = time.perf_counter()
        generate = subprocess.run([str(bend), str(source), "-o", str(c_source)], cwd=ROOT, text=True, capture_output=True)
        if generate.returncode == 0 and c_source.is_file():
            compile_proc = subprocess.run([str(clang), "-O2", str(c_source), "-o", str(binary)], cwd=ROOT, text=True, capture_output=True)
        else:
            compile_proc = generate
        compile_s += time.perf_counter() - start
        if generate.returncode == 0 and compile_proc.returncode == 0 and binary.is_file():
            c_commands[bench] = [str(binary)]
            c_bytes += binary.stat().st_size
        else:
            c_failures.append(f"{bench}: {(compile_proc.stderr or generate.stderr or 'C backend output missing').strip()[-1200:]}")
    combo_hash = hashlib.sha256(f"{bend_hash}:{sha256_file(clang)}".encode()).hexdigest()
    c_note = f"Bend C backend generated each supported fixture and compiled it with {clang_version}. {matched_note}"
    if c_failures:
        c_note += " C backend build diagnostics: " + " | ".join(c_failures)
    candidates.append(Candidate("Bend/C backend", f"{bend_version} C backend + clang -O2", bend, f"{bend_version}; {clang_version}", c_commands.get("tail_call_loop", []), c_bytes, compile_s, combo_hash, c_note, bool(c_commands), set(c_commands), fixed_command=True, commands_by_bench=c_commands))
    return candidates


def parse_rss(stderr: str) -> int:
    found = TIME_RSS.search(stderr)
    return int(found.group(1)) if found else 0


def trial(candidate: Candidate, bench: str, core: int) -> dict:
    cmd = ["/usr/bin/time", "-v", "taskset", "-c", str(core), *candidate.invocation(bench)]
    start = time.perf_counter()
    proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    elapsed = time.perf_counter() - start
    match = CHECKSUM.search(proc.stdout)
    checksum = match.group(1) if match else None
    if checksum is None and candidate.lang.startswith("Bend"):
        raw = re.search(r"^(-?\d+)\s*$", proc.stdout.strip(), re.MULTILINE)
        checksum = raw.group(1) if raw else None
    return {
        "bench": bench,
        "lang": candidate.lang,
        "compiler": candidate.compiler,
        "core": core,
        "seconds": elapsed,
        "rss_kib": parse_rss(proc.stderr),
        "checksum": checksum,
        "returncode": proc.returncode,
        "stderr": proc.stderr[-2000:],
    }


def estimated_cost(candidate: Candidate, bench: str) -> int:
    base = {
        "brainfuck_mandel": 100,
        "collatz": 20,
        "game_of_life": 16,
        "langtons_ant": 10,
        "allocation_storm": 9,
        "linked_list_churn": 8,
        "branch_torture": 8,
        "integer_overflow": 8,
        "huge_dispatch": 7,
        "leibniz_pi": 6,
        "hofstadter_q": 5,
        "forth_interpreter": 4,
        "tail_call_loop": 3,
        "tak": 3,
        "ackermann": 3,
        "quine_self_print": 2,
    }[bench]
    if candidate.lang == "Python 3" and bench == "brainfuck_mandel":
        return 1000
    if candidate.lang == "Bend/HVM CPU" and bench == "tail_call_loop":
        return 40
    return base


def run_parallel(tasks: list[tuple[str, Candidate, str]], phase: str) -> list[dict]:
    """Each long-lived worker is fixed to one assigned CPU; no timed jobs overlap on a core."""
    work: queue.Queue = queue.Queue()
    for task in sorted(tasks, key=lambda t: estimated_cost(t[1], t[2]), reverse=True):
        work.put(task)
    for _ in CORES:
        work.put(None)
    results: list[dict] = []
    results_lock = __import__("threading").Lock()

    def worker(core: int) -> None:
        local = []
        while True:
            item = work.get()
            if item is None:
                break
            _, candidate, bench = item
            local.append(trial(candidate, bench, core))
        with results_lock:
            results.extend(local)

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(CORES)) as pool:
        futures = [pool.submit(worker, core) for core in CORES]
        for future in futures:
            future.result()
    return results


def group_name(candidate: Candidate) -> str:
    label = re.sub(r"[^a-z0-9]+", "-", candidate.compiler.lower()).strip("-")
    raw_lang = candidate.lang.lower()
    lang = "cpp" if raw_lang == "c++" else re.sub(r"[^a-z0-9]+", "-", raw_lang).strip("-")
    return f"{lang}-{label}"


def write_result(bench: str, candidate: Candidate, measured: list[dict], status: str, note: str = "") -> None:
    good = [item for item in measured if item["returncode"] == 0 and item["checksum"] == EXPECTED[bench]]
    checksums = [item["checksum"] for item in measured]
    checksum_ok: bool | str = len(good) == REPEATS
    if status == "unsupported":
        checksum_ok = "unsupported"
    times = [item["seconds"] for item in measured]
    rss = [item["rss_kib"] for item in measured]
    notes = [
        "Cell marked unsupported; no warmup or recorded runs." if status == "unsupported" else f"Warmups: 1 per cell; recorded runs: {REPEATS}.",
        "Timed executions used /usr/bin/time -v taskset -c <one CPU from 6-10>; workers stayed pinned to their assigned CPU.",
        "Outputs are compared with the reference checksums recorded in the suite source.",
    ]
    if candidate.notes and note.startswith(candidate.notes):
        notes.append(note)
    else:
        if candidate.notes:
            notes.append(candidate.notes)
        if note:
            notes.append(note)
    if measured and not checksum_ok:
        notes.append("Observed outputs: " + ", ".join(str(x) for x in checksums))
        failed = [item["stderr"].strip() for item in measured if item["returncode"] != 0 and item["stderr"].strip()]
        if failed:
            notes.append("Last error: " + failed[-1][-1000:])
    result = {
        "bench": bench,
        "lang": candidate.lang,
        "compiler": candidate.compiler,
        "compiler_sha256": candidate.compiler_sha256,
        "cores": "6-10 (each timed process pinned to one CPU with taskset)",
        "runs": times,
        "median_s": statistics.median(times) if times else None,
        "min_s": min(times) if times else None,
        "stddev_s": statistics.pstdev(times) if len(times) > 1 else None,
        "peak_rss_kib": max(rss) if rss else None,
        "binary_bytes": candidate.binary_bytes,
        "compile_s": candidate.compile_s,
        "checksum_ok": checksum_ok,
        "status": status,
        "notes": " ".join(notes),
    }
    # Keep one contract-shaped JSON file per benchmark within each compiler group.
    dest = RESULTS / group_name(candidate) / f"{bench}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, sort_keys=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--langs", help="comma-separated language filters: c,c++,rust,go,zig,python,node,rey,bend")
    parser.add_argument("--benches", help="comma-separated benchmark IDs")
    parser.add_argument("--runs", type=int, default=REPEATS)
    parser.add_argument("--build-dir", type=Path, default=Path(tempfile.gettempdir()) / "rey-wave14-b-build")
    args = parser.parse_args()
    if args.runs != REPEATS:
        print(f"The shared benchmark contract fixes recorded runs at {REPEATS}; refusing --runs={args.runs}.", file=sys.stderr)
        return 2
    selected = {x.strip().lower() for x in args.langs.split(",")} if args.langs else None
    benches = tuple(x.strip() for x in args.benches.split(",")) if args.benches else BENCHES
    invalid = set(benches) - set(BENCHES)
    if invalid:
        print("unknown benchmarks: " + ", ".join(sorted(invalid)), file=sys.stderr)
        return 2
    candidates = build_candidates(args.build_dir, selected)
    print(f"built {len(candidates)} candidates; compiling was not CPU-pinned", flush=True)
    cells = [(candidate, bench) for candidate in candidates for bench in benches]
    unsupported: dict[tuple[str, str, str], str] = {}
    supported_cells = []
    for candidate, bench in cells:
        if not candidate.supported:
            unsupported[(candidate.lang, candidate.compiler, bench)] = candidate.notes or "Compiler could not build this benchmark source."
        elif candidate.supported_benches is not None and bench not in candidate.supported_benches:
            unsupported[(candidate.lang, candidate.compiler, bench)] = candidate.notes or "No matched implementation was added for this language/compiler cell."
            if candidate.lang == "Bend/HVM CPU" and bench == "ackermann":
                unsupported[(candidate.lang, candidate.compiler, bench)] += " An exploratory HVM Ackermann(3,8) process had not completed after about 107 seconds and was stopped without retaining a timing; this cell has no completed measurement."
        else:
            supported_cells.append((candidate, bench))
    warmup_tasks = [("warmup", candidate, bench) for candidate, bench in supported_cells]
    warmups = run_parallel(warmup_tasks, "warmup")
    by_key: dict[tuple[str, str, str], list[dict]] = {}
    warmup_ok: set[tuple[str, str, str]] = set()
    for item in warmups:
        key = (item["lang"], item["compiler"], item["bench"])
        by_key.setdefault(key, [])
        if item["returncode"] == 0 and item["checksum"] == EXPECTED[item["bench"]]:
            warmup_ok.add(key)
        else:
            by_key[key].append(item)
    measured_tasks = []
    for candidate, bench in supported_cells:
        key = (candidate.lang, candidate.compiler, bench)
        if key in warmup_ok:
            measured_tasks.extend((f"run-{i+1}", candidate, bench) for i in range(REPEATS))
        else:
            item = next(x for x in warmups if (x["lang"], x["compiler"], x["bench"]) == key)
            print(f"warmup failed {candidate.lang}/{candidate.compiler}/{bench}: rc={item['returncode']} checksum={item['checksum']}", flush=True)
    measured = run_parallel(measured_tasks, "measured")
    for item in measured:
        key = (item["lang"], item["compiler"], item["bench"])
        by_key.setdefault(key, []).append(item)
    failures = 0
    for candidate, bench in cells:
        key = (candidate.lang, candidate.compiler, bench)
        if key in unsupported:
            write_result(bench, candidate, [], "unsupported", unsupported[key])
            continue
        trials = by_key.get(key, [])
        if key not in warmup_ok:
            status = "failed"
            note = "The warmup failed; measured samples were not started."
        elif len(trials) != REPEATS or any(x["returncode"] != 0 or x["checksum"] != EXPECTED[bench] for x in trials):
            status = "failed"
            note = "One or more measured executions failed or returned a wrong checksum."
        else:
            status = "ok"
            note = ""
        if status == "failed": failures += 1
        write_result(bench, candidate, trials, status, note)
    print(f"wrote {len(cells)} result cells to {RESULTS}; failures={failures}", flush=True)
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())

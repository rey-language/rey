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
    p.add_argument("--benches", default="fib-recursive")
    p.add_argument("--cores", default="0-5")
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--warmups", type=int, default=1)
    p.add_argument("--registry", type=Path, default=REGISTRY)
    p.add_argument("--output", type=Path, default=OUT)
    args = p.parse_args()
    if args.runs < 5 or args.warmups < 1:
        raise SystemExit("runs must be >=5 and warmups >=1")
    registry = json.loads(args.registry.read_text())
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for bench in [x for x in args.benches.split(",") if x]:
        source = HERE / "fixtures/rey" / f"{bench}.rey"
        if not source.is_file():
            print(f"{bench}: no Rey fixture", flush=True)
            continue
        oracle_file = output / "oracle" / f"{bench}.json"
        oracle = json.loads(oracle_file.read_text()).get("checksum") if oracle_file.is_file() else None
        for info in registry:
            compiler = Path(info["path"])
            if not compiler.is_file() or sha(compiler) != info["sha256"]:
                print(f"{bench} {info['name']}: compiler unavailable or hash changed", flush=True)
                continue
            binary_dir = BUILD / "bin"
            binary_dir.mkdir(parents=True, exist_ok=True)
            binary = binary_dir / f"rey-{info['name']}-{bench}"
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
                unsupported = any(x in msg for x in ("unknown option", "unrecognized option", "unsupported", "unknown type", "unknown intrinsic", "unknown command", "unexpected argument", "file not found"))
                result = {
                    "bench": bench, "lang": "rey", "compiler": f"{info['name']} ({info['version']})",
                    "compiler_sha256": info["sha256"], "cores": args.cores, "runs": [],
                    "median_s": None, "min_s": None, "stddev_s": None, "peak_rss_kib": None,
                    "binary_bytes": None, "compile_s": compile_s, "checksum_ok": False,
                    "status": "unsupported" if unsupported else "build_failed",
                    "notes": build_error,
                }
            else:
                # Some compiler generations emit a valid ELF without executable
                # mode bits. Normalize the generated artifact before timing it.
                binary.chmod(binary.stat().st_mode | 0o111)
                samples, rsses, errors = [], [], []
                for i in range(args.warmups + args.runs):
                    command = ["taskset", "-c", args.cores, "/usr/bin/time", "-v", "--", str(binary)]
                    start_run = time.perf_counter()
                    try:
                        proc = subprocess.run(command, capture_output=True, text=True, timeout=3600)
                        wall = time.perf_counter() - start_run
                        peak = elapsed(proc.stderr)
                        match = PATTERN.fullmatch(proc.stdout.strip())
                        if proc.returncode != 0 or match is None or peak is None:
                            errors.append({"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr[-2000:]})
                            continue
                        good = match.group(1) == str(oracle) if oracle is not None else True
                        if not good:
                            errors.append({"expected_checksum": oracle, "actual_checksum": match.group(1)})
                        rsses.append(peak)
                        if i >= args.warmups:
                            samples.append(wall)
                    except (OSError, subprocess.TimeoutExpired) as exc:
                        errors.append({"error": str(exc)})
                ok = len(samples) == args.runs and not errors
                result = {
                    "bench": bench, "lang": "rey", "compiler": f"{info['name']} ({info['version']})",
                    "compiler_sha256": info["sha256"], "cores": args.cores, "runs": samples,
                    "median_s": statistics.median(samples) if samples else None,
                    "min_s": min(samples) if samples else None,
                    "stddev_s": statistics.pstdev(samples) if samples else None,
                    "peak_rss_kib": max(rsses) if rsses else None,
                    "binary_bytes": binary.stat().st_size, "compile_s": compile_s,
                    "checksum_ok": ok, "status": "ok" if ok else "run_failed",
                    "checksum": oracle, "notes": f"{args.warmups} warmups; timed binary runs pinned with taskset -c {args.cores}; /usr/bin/time -v records peak RSS. Added execute mode to generated compiler output when absent.",
                }
                if errors:
                    result["errors"] = errors
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", info["name"])
            (output / f"{bench}--rey--{safe}.json").write_text(json.dumps(result, indent=2) + "\n")
            print(f"{bench} {info['name']}: {result['status']}", flush=True)


if __name__ == "__main__":
    main()

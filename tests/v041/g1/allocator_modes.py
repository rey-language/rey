"""G1 allocator validation mode checks and evidence."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
from typing import Any

import harness
import memory


ROOT = harness.ROOT
FIXTURE = ROOT / "tests/v041/g1/allocator-modes.rey"
BOUNDS_FIXTURE = ROOT / "tests/v041/g1/allocator-modes-bounds.rey"
EXPECTED = "checksum=888 processed=16"
CORRUPTION = "    __reyRawStoreI64(regionAddressAt(program, 104), 1);\n"


def _compile(
    compiler: Path,
    source: Path,
    binary: Path,
    cpu: int,
    runtime_root: Path | None = None,
) -> dict[str, Any]:
    binary.parent.mkdir(parents=True, exist_ok=True)
    binary.unlink(missing_ok=True)
    command = [
        str(compiler), "build", str(source), "-o", str(binary),
        "--target", "linux-x64", "--regions", "--managed",
    ]
    if runtime_root is not None:
        command.extend(["--runtime-root", str(runtime_root)])
    clean_env = os.environ.copy()
    clean_env.pop("REY_MEM_STATS", None)
    clean_env.pop("REY_ALLOCATOR_DEBUG", None)
    result = harness._timed(command, 2400, cpu, env=clean_env)
    ok = result["returncode"] == 0 and not result["timed_out"] and binary.is_file()
    if ok:
        binary.chmod(binary.stat().st_mode | 0o111)
    return {
        "command": harness._pinned(command, cpu),
        "elapsed_s": result["elapsed_s"],
        "returncode": result["returncode"],
        "timed_out": result["timed_out"],
        "ok": ok,
        "binary_sha256": harness.sha256_file(binary) if binary.is_file() else None,
        "stdout": result["stdout"],
        "stderr": result["stderr"],
    }


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def run_allocator_modes(compiler_value: str | Path, output_dir: str | Path, cpu: int = 0) -> dict[str, Any]:
    output = Path(output_dir).resolve()
    work = output / "allocator-modes"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    compiler = harness._compiler(compiler_value)
    evidence: dict[str, Any] = {
        "source": str(FIXTURE.relative_to(ROOT)),
        "source_sha256": harness.sha256_file(FIXTURE),
        "compiler": {"path": str(compiler), "sha256": harness.sha256_file(compiler)},
        "expected_stdout": EXPECTED,
        "passed": False,
    }

    valid_binary = work / "allocator-modes-valid"
    valid_build = _compile(compiler, FIXTURE, valid_binary, cpu)
    evidence["valid_build"] = valid_build
    if not valid_build["ok"]:
        _write_json(work / "allocator-modes.json", evidence)
        return evidence

    valid_release = memory._run(
        valid_binary, cpu, {"REY_MEM_STATS": None, "REY_ALLOCATOR_DEBUG": None},
        cwd=work / "valid-release",
    )
    valid_debug = memory._run(
        valid_binary, cpu, {"REY_MEM_STATS": None, "REY_ALLOCATOR_DEBUG": "1"},
        cwd=work / "valid-debug",
    )

    bounds_binary = work / "allocator-modes-bounds"
    bounds_build = _compile(compiler, BOUNDS_FIXTURE, bounds_binary, cpu)
    evidence["bounds_build"] = bounds_build
    if not bounds_build["ok"]:
        _write_json(work / "allocator-modes.json", evidence)
        return evidence
    bounds_release = memory._run(
        bounds_binary, cpu, {"REY_MEM_STATS": None, "REY_ALLOCATOR_DEBUG": None},
        cwd=work / "bounds-release",
    )
    bounds_debug = memory._run(
        bounds_binary, cpu, {"REY_MEM_STATS": None, "REY_ALLOCATOR_DEBUG": "1"},
        cwd=work / "bounds-debug",
    )

    runtime_root = work / "runtime-rey"
    shutil.copytree(ROOT / "runtime-rey", runtime_root)
    regions_path = runtime_root / "regions/main.rey"
    regions_source = regions_path.read_text(encoding="utf-8")
    marker = "    regionStoreZero(program, 96, 32);\n"
    if regions_source.count(marker) != 1:
        raise ValueError("runtime source has no unique program-region initialization point")
    regions_path.write_text(regions_source.replace(marker, marker + CORRUPTION, 1), encoding="utf-8")

    malformed_binary = work / "allocator-modes-malformed"
    malformed_build = _compile(compiler, FIXTURE, malformed_binary, cpu, runtime_root)
    evidence["malformed_build"] = malformed_build
    if not malformed_build["ok"]:
        _write_json(work / "allocator-modes.json", evidence)
        return evidence

    malformed_release = memory._run(
        malformed_binary, cpu, {"REY_MEM_STATS": None, "REY_ALLOCATOR_DEBUG": None},
        cwd=work / "malformed-release",
    )
    malformed_debug = memory._run(
        malformed_binary, cpu, {"REY_MEM_STATS": None, "REY_ALLOCATOR_DEBUG": "1"},
        cwd=work / "malformed-debug",
    )
    run_fields = ("returncode", "stdout", "stderr", "elapsed_s", "peak_rss_kib", "timed_out")
    evidence["runs"] = {
        "valid_release": {key: valid_release[key] for key in run_fields},
        "valid_debug": {key: valid_debug[key] for key in run_fields},
        "bounds_release": {key: bounds_release[key] for key in run_fields},
        "bounds_debug": {key: bounds_debug[key] for key in run_fields},
        "malformed_release": {key: malformed_release[key] for key in run_fields},
        "malformed_debug": {key: malformed_debug[key] for key in run_fields},
    }
    evidence["checks"] = {
        "valid_modes_same_output": (
            valid_release["returncode"] == valid_debug["returncode"] == 0
            and valid_release["stdout"].strip() == EXPECTED
            and valid_debug["stdout"].strip() == EXPECTED
        ),
        "essential_bounds_check_both_modes": (
            bounds_release["returncode"] not in (None, 0)
            and bounds_debug["returncode"] == bounds_release["returncode"]
            and bounds_debug["stdout"] == bounds_release["stdout"]
            and not bounds_release["timed_out"]
            and not bounds_debug["timed_out"]
        ),
        "release_skips_repeated_metadata_audit": (
            malformed_release["returncode"] == 0
            and malformed_release["stdout"].strip() == EXPECTED
        ),
        "debug_detects_malformed_metadata": (
            not malformed_debug["timed_out"]
            and malformed_debug["returncode"] not in (None, 0)
        ),
    }
    evidence["passed"] = all(evidence["checks"].values())
    _write_json(work / "allocator-modes.json", evidence)
    return evidence

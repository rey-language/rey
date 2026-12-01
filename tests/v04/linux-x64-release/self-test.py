#!/usr/bin/env python3
"""Exercise the Linux x64 evidence and single-binary package verifier."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import struct
import subprocess
import tarfile
from pathlib import Path


READINESS_PATH = Path(__file__).resolve().parents[3] / "scripts/v04-release-readiness.py"
PACKAGE_SCRIPT = Path(__file__).resolve().parents[3] / "scripts/v04-package-linux-x64.sh"
INSTALL_SCRIPT = Path(__file__).resolve().parents[3] / "scripts/v04-install-linux-x64.sh"


def load_readiness():
    spec = importlib.util.spec_from_file_location("rey_v04_readiness", READINESS_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def make_elf(path: Path, exit_code: int = 0, dynamic_type: int | None = None) -> None:
    entry = 0x400078
    if exit_code == 0:
        code = bytes.fromhex("31ffb83c0000000f05")
    else:
        code = bytes.fromhex("bf01000000b83c0000000f05")
    program_headers = [struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 64 + 56 + len(code), 64 + 56 + len(code), 0x1000)]
    if dynamic_type is not None:
        program_headers.append(struct.pack("<IIQQQQQQ", dynamic_type, 4, 64 + 56, 0x400078, 0x400078, 0, 0, 1))
    header = bytearray(64)
    header[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
    struct.pack_into("<HHIQQQIHHHHHH", header, 16, 2, 62, 1, entry, 64, 0, 0, 64, 56, len(program_headers), 0, 0, 0)
    path.write_bytes(bytes(header) + b"".join(program_headers) + code)
    path.chmod(0o755)


def identity(source: Path, compiler: Path, revision: str) -> dict[str, str]:
    readiness = load_readiness()
    return {
        "revision": revision,
        "source_sha256": readiness.source_tree_sha256(source),
        "compiler_sha256": readiness.sha256_file(compiler),
    }


def write_bundle(source: Path, compiler: Path, evidence: Path, revision: str,
                 exclusions: list[dict[str, object]] | None = None,
                 identity_override: dict[str, str] | None = None) -> None:
    evidence.mkdir(parents=True)
    values = identity(source, compiler, revision)
    if identity_override:
        values.update(identity_override)
    reports: dict[str, dict[str, object]] = {
        "bootstrap": {"compiler_stage": "S3"},
        "region": {"counts": {"normal": 16, "stress": 16, "direct_native": 21, "reclamation_native": 5}},
        "abi": {"checks": [
            "structural-equality", "native-captures", "native-callables",
            "indexed-compound-assignment", "native-f64", "trap-parity", "x64-differential",
        ]},
        "examples": {"counts": {"passed": 4, "total": 4}},
        "spec": {"exclusions": exclusions or [], "full_spec_claim": not bool(exclusions)},
        "x02": {
            "decision": "reject",
            "target_runtime_improvement_percent": 18.0,
            "compile_median_regression_percent": 39.0,
            "compile_rss_median_regression_percent": 34.0,
        },
    }
    artifact_hashes = {}
    raw_directory = evidence / "logs"
    raw_directory.mkdir()
    for gate, content in reports.items():
        name = gate + ".json"
        raw_name = "logs/" + gate + ".log"
        raw_path = evidence / raw_name
        raw_path.write_text(
            "gate=" + gate + "\nrevision=" + values["revision"] + "\nsource_sha256="
            + values["source_sha256"] + "\ncompiler_sha256=" + values["compiler_sha256"] + "\n"
        )
        raw_hash = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        report = {"gate": gate, "status": "pass", **values, **content,
                  "raw_evidence": {raw_name: raw_hash}}
        path = evidence / name
        path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        artifact_hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {
        "schema": "rey-v04-linux-x64-evidence-v1",
        **values,
        "compiler_stage": "S3",
        "spec_exclusions": exclusions or [],
        "artifacts": artifact_hashes,
    }
    (evidence / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def clone_bundle(original: Path, target: Path) -> None:
    shutil.copytree(original, target)


def reject_case(readiness, source: Path, compiler: Path, evidence: Path, revision: str, label: str) -> str:
    try:
        readiness.linux_x64_verify(source, compiler, evidence, revision)
    except readiness.ReadinessError as exc:
        return str(exc)
    raise AssertionError(label + " was accepted")


def run(command: list[str], *, env=None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, text=True, capture_output=True, check=False, env=env, timeout=120)
    if result.returncode != 0:
        raise AssertionError(f"command failed ({result.returncode}): {command!r}\n{result.stdout}\n{result.stderr}")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    work = args.work.resolve(strict=True)
    require_empty = not any(work.iterdir())
    if not require_empty:
        raise AssertionError("package verifier self-test work directory is not empty")
    fixture = work / "fixture"
    fixture.mkdir()
    compiler = fixture / "candidate"
    make_elf(compiler)
    revision = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], text=True,
                              capture_output=True, check=True).stdout.strip()
    evidence_root = fixture / "release-evidence"
    write_bundle(source, compiler, evidence_root, revision)

    packaged = run(["sh", str(PACKAGE_SCRIPT), "--compiler", str(compiler), "--evidence",
                    str(fixture), "--revision", revision, "--verify"])
    if "PASS package verifier" not in packaged.stdout:
        raise AssertionError("package verification did not print its pass marker")
    archive = fixture / "package/rey-v0.4.0-linux-x64.tar.gz"
    with tarfile.open(archive, "r:gz") as package:
        members = package.getmembers()
        if len(members) != 1 or members[0].name != "bin/rey" or not members[0].isfile():
            raise AssertionError("package extraction must contain exactly bin/rey")
        if members[0].mode != 0o755:
            raise AssertionError("package archive did not preserve mode 0755")
        if hashlib.sha256(package.extractfile(members[0]).read()).hexdigest() != hashlib.sha256(compiler.read_bytes()).hexdigest():
            raise AssertionError("package payload hash differs from candidate hash")
    installed = fixture / "package/installed/bin/rey"
    if not installed.is_file() or installed.stat().st_mode & 0o777 != 0o755 or not os.access(installed, os.X_OK):
        raise AssertionError("package install did not retain executable mode 0755")
    if subprocess.run([str(installed)], check=False, timeout=10).returncode != 0:
        raise AssertionError("installed test executable did not run")

    canaries = fixture / "legacy-canaries"
    canaries.mkdir()
    marker = fixture / "legacy-hook-ran"
    for name in ("clang", "clang++", "cc", "cargo", "rustc", "zig", "python", "python3"):
        canary = canaries / name
        canary.write_text("#!/bin/sh\nprintf '%s\\n' \"$0\" >> \"" + str(marker) + "\"\nexit 91\n")
        canary.chmod(0o755)
    fresh_prefix = fixture / "fresh-prefix"
    env = os.environ.copy()
    env["PATH"] = str(canaries) + ":/usr/bin:/bin"
    run(["sh", str(INSTALL_SCRIPT), "--archive", str(archive), "--sha256",
         hashlib.sha256(archive.read_bytes()).hexdigest(), "--prefix", str(fresh_prefix)], env=env)
    if marker.exists():
        raise AssertionError("v0.4 installer ran a legacy toolchain hook")
    fresh_tool = fresh_prefix / "bin/rey"
    if fresh_tool.stat().st_mode & 0o777 != 0o755 or not os.access(fresh_tool, os.X_OK):
        raise AssertionError("fresh install lost executable mode")

    readiness = load_readiness()
    cases = fixture / "negative"
    cases.mkdir()

    missing = cases / "missing"
    clone_bundle(evidence_root, missing)
    (missing / "abi.json").unlink()
    assert "missing evidence file" in reject_case(readiness, source, compiler, missing, revision, "missing evidence")

    stale = cases / "stale"
    clone_bundle(evidence_root, stale)
    with (stale / "region.json").open("a") as stream:
        stream.write(" ")
    assert "stale or changed evidence" in reject_case(readiness, source, compiler, stale, revision, "stale evidence")

    missing_raw = cases / "missing-raw"
    clone_bundle(evidence_root, missing_raw)
    (missing_raw / "logs/bootstrap.log").unlink()
    assert "raw evidence file is missing" in reject_case(readiness, source, compiler, missing_raw, revision,
                                                            "missing raw evidence")

    stale_raw = cases / "stale-raw"
    clone_bundle(evidence_root, stale_raw)
    with (stale_raw / "logs/region.log").open("a") as stream:
        stream.write("changed\n")
    assert "raw evidence hash does not match" in reject_case(readiness, source, compiler, stale_raw, revision,
                                                               "stale raw evidence")

    symlink_raw = cases / "symlink-raw"
    clone_bundle(evidence_root, symlink_raw)
    linked_log = symlink_raw / "logs/bootstrap.log"
    linked_log.unlink()
    external_log = cases / "outside.log"
    external_log.write_text("hash-bound content\n")
    linked_log.symlink_to(external_log)
    assert "raw evidence file must not be a symlink" in reject_case(
        readiness, source, compiler, symlink_raw, revision, "symlink raw evidence",
    )

    substituted = cases / "substituted"
    clone_bundle(evidence_root, substituted)
    other_compiler = fixture / "substituted-candidate"
    make_elf(other_compiler, exit_code=1)
    assert "candidate compiler hash" in reject_case(readiness, source, other_compiler, substituted, revision,
                                                       "substituted candidate")

    changed = fixture / "changed-candidate"
    shutil.copyfile(compiler, changed)
    changed.chmod(0o755)
    data = bytearray(changed.read_bytes())
    data[-1] ^= 1
    changed.write_bytes(data)
    assert "candidate compiler hash" in reject_case(readiness, source, changed, evidence_root, revision,
                                                       "changed binary hash")

    for dynamic_type, label in ((3, "PT_INTERP"), (2, "PT_DYNAMIC")):
        dynamic = fixture / ("dynamic-" + label.lower())
        make_elf(dynamic, dynamic_type=dynamic_type)
        dynamic_evidence = cases / ("dynamic-" + label.lower())
        write_bundle(source, dynamic, dynamic_evidence, revision)
        message = reject_case(readiness, source, dynamic, dynamic_evidence, revision, label)
        if "dynamic" not in message and "PT_INTERP" not in message:
            raise AssertionError(label + " was not rejected as dynamic ELF: " + message)

    exclusion = cases / "unapproved-exclusion"
    write_bundle(source, compiler, exclusion, revision,
                 [{"section": "SPEC §99", "approved": False, "owner": "", "issue": ""}])
    assert "SPEC exclusion lacks" in reject_case(readiness, source, compiler, exclusion, revision,
                                                    "unapproved SPEC exclusion")

    false_full_claim = cases / "false-full-spec-claim"
    approved = [{"section": "SPEC §99", "approved": True, "owner": "language team", "issue": "REY-999"}]
    write_bundle(source, compiler, false_full_claim, revision, approved)
    spec_path = false_full_claim / "spec.json"
    spec = json.loads(spec_path.read_text())
    spec["full_spec_claim"] = True
    spec_path.write_text(json.dumps(spec, indent=2, sort_keys=True) + "\n")
    false_manifest_path = false_full_claim / "manifest.json"
    false_manifest = json.loads(false_manifest_path.read_text())
    false_manifest["artifacts"]["spec.json"] = hashlib.sha256(spec_path.read_bytes()).hexdigest()
    false_manifest_path.write_text(json.dumps(false_manifest, indent=2, sort_keys=True) + "\n")
    assert "full SPEC claim requires zero" in reject_case(
        readiness, source, compiler, false_full_claim, revision, "full SPEC claim with exclusions",
    )

    stale_source = cases / "stale-source"
    write_bundle(source, compiler, stale_source, revision,
                 identity_override={"source_sha256": "0" * 64})
    assert "source hash does not match" in reject_case(readiness, source, compiler, stale_source, revision,
                                                          "stale source hash")

    mismatched_compiler_evidence = cases / "mismatched-compiler-evidence"
    write_bundle(source, compiler, mismatched_compiler_evidence, revision)
    abi_path = mismatched_compiler_evidence / "abi.json"
    abi = json.loads(abi_path.read_text())
    abi["compiler_sha256"] = "f" * 64
    abi_path.write_text(json.dumps(abi, indent=2, sort_keys=True) + "\n")
    manifest_path = mismatched_compiler_evidence / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["artifacts"]["abi.json"] = hashlib.sha256(abi_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    assert "different compiler hash" in reject_case(readiness, source, compiler, mismatched_compiler_evidence,
                                                       revision, "evidence compiler hash mismatch")

    workflow = source / ".github/workflows/release-v04-linux-x64.yml"
    if not workflow.is_file():
        raise AssertionError("v0.4 Linux x64 artifact workflow is missing")
    workflow_text = workflow.read_text()
    if "actions/download-artifact@v4" not in workflow_text or "sha256sum" not in workflow_text:
        raise AssertionError("v0.4 workflow does not consume and verify the artifact hash")
    if any(tool in workflow_text for tool in ("setup-python", "setup-node", "setup-zig", "rustup", "apt-get install")):
        raise AssertionError("v0.4 artifact consumer workflow installs a toolchain")

    print("PASS package verifier")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

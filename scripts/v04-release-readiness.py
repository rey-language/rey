#!/usr/bin/env python3
"""Evaluate v0.4 hard release conditions from evidence files.

This script does not build, execute, or publish. A missing or failed gate is
blocked. It writes readiness.json in the evidence directory and never turns an
aspirational target into an observation.
"""
import argparse
import hashlib
import json
import math
import os
import stat
import struct
import subprocess
import sys
from pathlib import Path


LINUX_X64_SCHEMA = "rey-v04-linux-x64-evidence-v1"
LINUX_X64_GATES = ("bootstrap", "region", "abi", "examples", "spec", "x02")


class ReadinessError(Exception):
    pass


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def source_tree_sha256(source):
    """Hash source paths, executable modes, and bytes, including dirty files."""
    root = source.resolve(strict=True)
    entries = []
    excluded = {".git", "build", "__pycache__", ".pytest_cache", ".mypy_cache"}
    for directory, names, files in os.walk(root, followlinks=False):
        names[:] = sorted(name for name in names if name not in excluded)
        for name in files:
            path = Path(directory) / name
            if path.relative_to(root).as_posix() == ".git":
                continue
            if path.is_symlink():
                kind = b"L"
                content = os.readlink(path).encode()
                mode = 0o777
            else:
                kind = b"F"
                mode = stat.S_IMODE(path.stat().st_mode)
                content = hashlib.sha256(path.read_bytes()).digest()
            entries.append((path.relative_to(root).as_posix(), mode, kind, content))
    digest = hashlib.sha256()
    for relative, mode, kind, content in sorted(entries):
        encoded = relative.encode()
        digest.update(len(encoded).to_bytes(4, "big"))
        digest.update(encoded)
        digest.update(mode.to_bytes(2, "big"))
        digest.update(kind)
        digest.update(content)
    return digest.hexdigest()


def static_linux_x64_elf(path):
    data = path.read_bytes()
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise ReadinessError("candidate is not an ELF executable")
    if data[4] != 2 or data[5] != 1 or data[6] != 1:
        raise ReadinessError("candidate must be a little-endian ELF64 image")
    e_type, machine = struct.unpack_from("<HH", data, 16)
    if e_type != 2 or machine != 62:
        raise ReadinessError("candidate must be Linux x86-64 ET_EXEC")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    shoff = struct.unpack_from("<Q", data, 40)[0]
    ehsize, phentsize, phnum, shentsize, shnum = struct.unpack_from("<HHHHH", data, 52)
    if ehsize != 64 or phentsize < 56 or phnum == 0 or phoff + phentsize * phnum > len(data):
        raise ReadinessError("candidate has a malformed ELF program-header table")
    loads = 0
    for index in range(phnum):
        offset = phoff + index * phentsize
        p_type = struct.unpack_from("<I", data, offset)[0]
        if p_type == 1:
            loads += 1
        elif p_type == 2:
            raise ReadinessError("candidate contains PT_DYNAMIC and is dynamically linked")
        elif p_type == 3:
            raise ReadinessError("candidate contains PT_INTERP and requires a dynamic loader")
    if loads == 0:
        raise ReadinessError("candidate has no loadable ELF segment")
    if shnum:
        if shentsize < 64 or shoff + shentsize * shnum > len(data):
            raise ReadinessError("candidate has a malformed ELF section-header table")
        for index in range(shnum):
            section_type = struct.unpack_from("<I", data, shoff + index * shentsize + 4)[0]
            if section_type == 6:
                raise ReadinessError("candidate contains a dynamic ELF section")
    if not os.access(path, os.X_OK):
        raise ReadinessError("candidate compiler does not have executable mode")
    return {"class": "ELF64", "machine": "x86-64", "type": "ET_EXEC", "static": True}


def linux_x64_verify(source, compiler, evidence, revision):
    source = Path(source).resolve(strict=True)
    compiler = Path(compiler).resolve(strict=True)
    evidence = Path(evidence).resolve(strict=True)
    if not compiler.is_file() or not os.access(compiler, os.X_OK):
        raise ReadinessError("candidate compiler is missing or not executable")
    if not evidence.is_dir():
        raise ReadinessError("evidence directory is missing")
    current_revision = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "HEAD"], capture_output=True, text=True, check=False,
    )
    if current_revision.returncode != 0:
        raise ReadinessError("cannot identify the source revision")
    current_revision = current_revision.stdout.strip()
    if revision != current_revision:
        raise ReadinessError("requested revision does not match the source checkout")
    manifest_path = evidence / "manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ReadinessError("missing evidence manifest.json")
    try:
        manifest = json.loads(manifest_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ReadinessError("evidence manifest is unreadable JSON") from exc
    if not isinstance(manifest, dict):
        raise ReadinessError("evidence manifest must be a JSON object")
    if manifest.get("schema") != LINUX_X64_SCHEMA:
        raise ReadinessError("unsupported Linux x64 evidence schema")
    if manifest.get("revision") != revision:
        raise ReadinessError("evidence revision is stale")
    actual_source_hash = source_tree_sha256(source)
    if manifest.get("source_sha256") != actual_source_hash:
        raise ReadinessError("source hash does not match the evidence manifest")
    actual_compiler_hash = sha256_file(compiler)
    if manifest.get("compiler_sha256") != actual_compiler_hash:
        raise ReadinessError("candidate compiler hash does not match the evidence manifest")
    if manifest.get("compiler_stage") != "S3":
        raise ReadinessError("candidate evidence does not identify the compiler as S3")
    elf = static_linux_x64_elf(compiler)

    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        raise ReadinessError("evidence manifest artifacts must be a hash map")
    missing = [gate + ".json" for gate in LINUX_X64_GATES if gate + ".json" not in artifacts]
    if missing:
        raise ReadinessError("missing required evidence files: " + ", ".join(missing))
    reports = {}
    for name, expected_hash in artifacts.items():
        if not isinstance(name, str) or Path(name).name != name or name in ("", ".", ".."):
            raise ReadinessError("evidence artifact path must be a simple filename")
        path = evidence / name
        if path.is_symlink() or not path.is_file():
            raise ReadinessError("missing evidence file " + name)
        if not isinstance(expected_hash, str) or sha256_file(path) != expected_hash:
            raise ReadinessError("stale or changed evidence file " + name)
        try:
            report = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            raise ReadinessError("evidence file is unreadable JSON: " + name) from exc
        if not isinstance(report, dict):
            raise ReadinessError("evidence file must be a JSON object: " + name)
        if report.get("revision") != revision:
            raise ReadinessError("evidence file has a stale revision: " + name)
        if report.get("source_sha256") != actual_source_hash:
            raise ReadinessError("evidence file has a stale source hash: " + name)
        if report.get("compiler_sha256") != actual_compiler_hash:
            raise ReadinessError("evidence file has a different compiler hash: " + name)
        if report.get("status") != "pass":
            raise ReadinessError("evidence gate did not pass: " + name)
        gate = Path(name).stem
        if report.get("gate") != gate:
            raise ReadinessError("evidence file names a different gate: " + name)
        raw_evidence = report.get("raw_evidence")
        if not isinstance(raw_evidence, dict) or not raw_evidence:
            raise ReadinessError("evidence report has no hash-bound raw logs: " + name)
        for relative, raw_hash in raw_evidence.items():
            if not isinstance(relative, str):
                raise ReadinessError("raw evidence path is not text: " + name)
            raw_relative = Path(relative)
            if raw_relative.is_absolute() or ".." in raw_relative.parts or relative in ("", "."):
                raise ReadinessError("raw evidence path escapes its bundle: " + name)
            raw_path = evidence / raw_relative
            if raw_path.is_symlink():
                raise ReadinessError("raw evidence file must not be a symlink: " + relative)
            try:
                raw_path.resolve(strict=True).relative_to(evidence)
            except (OSError, ValueError) as exc:
                raise ReadinessError("raw evidence file is missing or escapes its bundle: " + relative) from exc
            if not raw_path.is_file() or not isinstance(raw_hash, str) or sha256_file(raw_path) != raw_hash:
                raise ReadinessError("raw evidence hash does not match: " + relative)
        reports[name] = report

    if reports["bootstrap.json"].get("compiler_stage") != "S3":
        raise ReadinessError("bootstrap evidence does not identify a proven S3")
    region = reports["region.json"].get("counts", {})
    if region != {"normal": 16, "stress": 16, "direct_native": 21, "reclamation_native": 5}:
        raise ReadinessError("region evidence counts are incomplete or stale")
    abi_checks = reports["abi.json"].get("checks", [])
    required_abi = {
        "structural-equality", "native-captures", "native-callables",
        "indexed-compound-assignment", "native-f64", "trap-parity", "x64-differential",
    }
    if not isinstance(abi_checks, list) or any(not isinstance(item, str) for item in abi_checks) or not required_abi.issubset(set(abi_checks)):
        raise ReadinessError("ABI evidence omits one or more required native suites")
    examples = reports["examples.json"].get("counts", {})
    if not isinstance(examples, dict) or examples.get("passed") != 4 or examples.get("total") != 4:
        raise ReadinessError("example evidence does not show 4/4")
    exclusions = reports["spec.json"].get("exclusions", [])
    if not isinstance(exclusions, list):
        raise ReadinessError("SPEC exclusions must be a list")
    for item in exclusions:
        if not isinstance(item, dict) or item.get("approved") is not True or not item.get("owner") or not item.get("issue"):
            raise ReadinessError("SPEC exclusion lacks explicit owner approval and a follow-up issue")
    full_spec_claim = reports["spec.json"].get("full_spec_claim") is True
    if full_spec_claim and exclusions:
        raise ReadinessError("a full SPEC claim requires zero exclusions")
    if manifest.get("spec_exclusions") != exclusions:
        raise ReadinessError("manifest SPEC exclusions differ from the hashed SPEC report")
    x02 = reports["x02.json"]
    try:
        runtime_gain = float(x02["target_runtime_improvement_percent"])
        compile_regression = float(x02["compile_median_regression_percent"])
        rss_regression = float(x02["compile_rss_median_regression_percent"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ReadinessError("X02 report omits measured decision values") from exc
    if not all(math.isfinite(value) for value in (runtime_gain, compile_regression, rss_regression)):
        raise ReadinessError("X02 report contains a non-finite decision value")
    eligible = runtime_gain >= 15.0 and compile_regression <= 5.0 and rss_regression <= 5.0
    decision = x02.get("decision")
    if decision not in ("keep", "reject"):
        raise ReadinessError("X02 report has no keep/reject decision")
    if decision == "keep" and not eligible:
        raise ReadinessError("X02 kept the default without meeting measured thresholds")
    if decision == "reject" and eligible:
        raise ReadinessError("X02 rejected the default despite meeting measured thresholds")

    return {
        "schema": "rey-v04-linux-x64-readiness-v1",
        "status": "ready",
        "released": False,
        "published": False,
        "revision": revision,
        "source_sha256": actual_source_hash,
        "compiler_sha256": actual_compiler_hash,
        "compiler_stage": "S3",
        "elf": elf,
        "gates": {gate: "pass" for gate in LINUX_X64_GATES},
        "x02_decision": decision,
        "spec_exclusions": exclusions,
        "full_spec_claim": full_spec_claim,
        "release_decision": "reserved for Wave 13 / Q02",
    }


def linux_x64_main(arguments):
    parser = argparse.ArgumentParser(description="Validate hash-bound Rey v0.4 Linux x64 evidence.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--compiler", required=True)
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--report")
    args = parser.parse_args(arguments)
    try:
        report = linux_x64_verify(args.source, args.compiler, args.evidence, args.revision)
    except (ReadinessError, OSError, ValueError) as exc:
        print("v0.4 Linux x64 readiness blocked: " + str(exc), file=sys.stderr)
        return 2
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("PASS v0.4 Linux x64 readiness")
    print("compiler_sha256=" + report["compiler_sha256"])
    print("X02 default=" + report["x02_decision"])
    print("release decision reserved for Wave 13 / Q02")
    return 0

platforms = (
    "darwin-arm64",
    "darwin-x86_64",
    "linux-aarch64",
    "linux-x86_64",
    "windows-x86_64",
)
gates = ("build", "run", "bootstrap", "package")
forbidden = (
    "faster than every",
    "faster than all",
    "fastest language",
)


def loadEvidence(directory, platform):
    path = directory / (platform + ".json")
    if not path.is_file():
        return None, "missing " + str(path)
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        return None, str(path) + " is not JSON: " + str(error)
    if data.get("platform") != platform:
        return None, str(path) + " names a different platform"
    return data, ""


def acceptPlatform(data):
    reasons = []
    for gate in gates:
        if data.get(gate) != "pass":
            reasons.append(gate + " is not pass")
    if data.get("nativeHardware") is not True:
        reasons.append("nativeHardware is not true")
    if data.get("emulator") is not False:
        reasons.append("emulator is not false")
    return reasons


def loadFacts(directory):
    path = directory / "release-facts.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    return data


def hardConditions(facts, platformReports):
    imageWriter = facts.get("imageWriter") == "rey" and facts.get("externalLinkerForImages") is False
    driverIsNative = facts.get("driverBuiltBy") == "rey-native-bootstrap" and facts.get("seedInvokesClang") is False
    conditions = [
        {
            "id": 1,
            "name": "Rey production compiler and native image generation, with no hidden linker",
            "status": "pass" if imageWriter and driverIsNative else "blocked",
            "reason": "scalar image writers are Rey and do not invoke a linker"
            if imageWriter else "image writer facts are missing or name an external linker",
        },
        {
            "id": 2,
            "name": "Current conformance for every advertised language feature",
            "status": "pass" if facts.get("conformanceComplete") is True else "blocked",
            "reason": "this package does not carry a complete conformance record",
        },
        {
            "id": 3,
            "name": "Precise roots, cyclic reclamation, regions, promotion, and concurrency boundaries",
            "status": "pass" if facts.get("concurrencyBoundaries") == "pass" else "blocked",
            "reason": "concurrency boundaries are not evidenced by this package",
        },
        {
            "id": 4,
            "name": "Reproducible S2/S3 native bootstrap",
            "status": "pass" if facts.get("bootstrapReproduced") is True else "blocked",
            "reason": "the experimental driver is still built by the v0.3.1 seed",
        },
        {
            "id": 5,
            "name": "Five platforms pass build, run, bootstrap, and package gates on native hardware",
            "status": "pass" if platformReports and all(item["status"] == "pass" for item in platformReports) else "blocked",
            "reason": "one or more platform gates are missing or blocked",
        },
        {
            "id": 6,
            "name": "Cache invalidation, trusted isolation, and semantic optimizations",
            "status": "pass" if facts.get("cacheInvalidation") == "pass" and facts.get("trustedIsolation") == "pass" else "blocked",
            "reason": "cache invalidation and trusted isolation are not evidenced here",
        },
        {
            "id": 7,
            "name": "Measured scorecard with regressions and shortfalls resolved",
            "status": "pass" if facts.get("regressionsResolved") is True and int(facts.get("scorecardSamples") or 0) >= 9 else "blocked",
            "reason": "no nine-sample scorecard is attached; aspirational targets are not observations",
        },
    ]
    if imageWriter and not driverIsNative:
        conditions[0]["reason"] = "image writers are Rey, but the driver was built by " + str(facts.get("driverBuiltBy", "an unknown host compiler"))
    return conditions


def legacy_main():
    if len(sys.argv) != 2:
        print("usage: v04-release-readiness.py <evidence-directory>", file=sys.stderr)
        return 2
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    blocked = []
    platformReports = []
    for platform in platforms:
        data, error = loadEvidence(directory, platform)
        if error:
            blocked.append(platform + ": " + error)
            platformReports.append({"platform": platform, "status": "blocked", "reasons": [error]})
            continue
        reasons = acceptPlatform(data)
        status = "pass" if not reasons else "blocked"
        if reasons:
            blocked.append(platform + ": " + "; ".join(reasons))
        platformReports.append({
            "platform": platform,
            "status": status,
            "reasons": reasons,
            "build": data.get("build"),
            "built": data.get("built", data.get("build")),
            "structural": data.get("structural"),
            "executed": data.get("executed"),
            "run": data.get("run"),
            "bootstrap": data.get("bootstrap"),
            "package": data.get("package"),
            "nativeHardware": data.get("nativeHardware"),
            "emulator": data.get("emulator"),
            "executionKind": data.get("executionKind"),
            "returnCode": data.get("returnCode"),
            "evidence": data.get("evidence", ""),
            "note": data.get("note", ""),
        })
        print(
            platform
            + " release=" + status
            + " built=" + str(data.get("built", data.get("build")))
            + " structural=" + str(data.get("structural"))
            + " executed=" + str(data.get("executed"))
            + " kind=" + str(data.get("executionKind"))
        )
    notes = directory / "release-notes.md"
    if notes.is_file():
        text = notes.read_text().lower()
        for phrase in forbidden:
            if phrase in text:
                blocked.append("release notes contain an unsupported speed claim: " + phrase)
    else:
        blocked.append("missing release-notes.md naming provenance and limitations")
    facts = loadFacts(directory)
    conditions = hardConditions(facts, platformReports)
    for condition in conditions:
        if condition["status"] != "pass":
            blocked.append("hard condition " + str(condition["id"]) + ": " + condition["reason"])
    report = {
        "released": False,
        "published": False,
        "packageContract": "rey-package-1",
        "verdict": "pass" if not blocked else "blocked",
        "platforms": platformReports,
        "hardConditions": conditions,
        "facts": facts,
    }
    (directory / "readiness.json").write_text(json.dumps(report, indent=2) + "\n")
    if blocked:
        print("v0.4 release blocked")
        for item in blocked:
            print("- " + item)
        print("wrote " + str(directory / "readiness.json"))
        return 2
    print("v0.4 evidence files satisfy the five-platform gate and the hard conditions")
    print("this script did not publish artifacts or measure performance")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--linux-x64":
        sys.exit(linux_x64_main(sys.argv[2:]))
    sys.exit(legacy_main())

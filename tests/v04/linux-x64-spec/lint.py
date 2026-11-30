#!/usr/bin/env python3
"""Lint the SPEC manifest or run focused native Linux x64 suites."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any


COVERAGE_BEGIN = "<!-- spec-coverage-json:start -->"
COVERAGE_END = "<!-- spec-coverage-json:end -->"
EXAMPLES_BEGIN = "<!-- spec-examples-json:start -->"
EXAMPLES_END = "<!-- spec-examples-json:end -->"

# These byte strings are the frozen Wave 5 §7 stdout oracle. JSON decoding
# below produces the exact bytes, including the final LF, that the native
# examples suite compares after direct execution.
EXPECTED_EXAMPLES = {
    "examples/basic/hello.rey": "hello, rey!\n",
    "examples/basic/variables.rey": (
        "rey version 0.1.1\n"
        "pi = 3.14\n"
        "max hp = 100\n"
        "3\n"
        "3.3333333333333335\n"
    ),
    "examples/basic/functions.rey": (
        "hello, world!\n"
        "hello, rey...\n"
        "10\n"
        "10\n"
    ),
    "examples/advanced/self_cure_stub.rey": (
        "fix soon\n"
        "E001: undefined variable\n"
        "W001: unused import\n"
        "E002: type mismatch\n"
    ),
}

HEADING_RE = re.compile(r"^#{1,3}\s+(\d+(?:\.\d+)*)(?:\.)?\s+(.+?)\s*$")
FENCED_JSON_RE = re.compile(r"\A\s*```json\s*\n(.*?)\n```\s*\Z", re.DOTALL)


class ManifestError(Exception):
    pass


def extract_json_block(document: str, begin: str, end: str, label: str) -> Any:
    if document.count(begin) != 1 or document.count(end) != 1:
        raise ManifestError(f"expected one marked {label} JSON block")
    start = document.index(begin) + len(begin)
    finish = document.index(end)
    if finish <= start:
        raise ManifestError(f"invalid marked {label} JSON block")
    match = FENCED_JSON_RE.fullmatch(document[start:finish].strip())
    if not match:
        raise ManifestError(f"{label} block must contain one JSON fence")
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        raise ManifestError(f"invalid {label} JSON: {exc}") from exc


def read_spec_headings(spec_path: Path) -> dict[str, str]:
    headings: dict[str, str] = {}
    for line in spec_path.read_text(encoding="utf-8").splitlines():
        match = HEADING_RE.match(line)
        if not match:
            continue
        section_id, title = match.groups()
        if section_id in headings:
            raise ManifestError(f"duplicate numbered SPEC heading: {section_id}")
        headings[section_id] = title
    if not headings:
        raise ManifestError("SPEC.md has no numbered sections")
    return headings


def resolve_manifest_path(root: Path, value: Any, context: str) -> None:
    if not isinstance(value, str) or not value:
        raise ManifestError(f"{context}: expected a non-empty relative path")
    rel = PurePosixPath(value)
    if rel.is_absolute() or ".." in rel.parts:
        raise ManifestError(f"{context}: path must stay inside source: {value}")
    candidate = root.joinpath(*rel.parts)
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root.resolve())
    except (FileNotFoundError, ValueError, OSError) as exc:
        raise ManifestError(f"{context}: path does not resolve inside source: {value}") from exc
    if not resolved.is_file():
        raise ManifestError(f"{context}: not a file: {value}")


def validate_manifest(
    root: Path,
    headings: dict[str, str],
    families: Any,
    examples: Any,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(families, list):
        return ["coverage manifest must be a JSON array"]

    rows: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(families):
        if not isinstance(row, dict):
            errors.append(f"coverage row {index + 1} must be an object")
            continue
        section_id = row.get("id")
        if not isinstance(section_id, str) or not section_id:
            errors.append(f"coverage row {index + 1} has no section id")
            continue
        if section_id in rows:
            errors.append(f"duplicate coverage row: {section_id}")
            continue
        rows[section_id] = row

    missing = sorted(set(headings) - set(rows), key=lambda item: [int(n) for n in item.split(".")])
    extra = sorted(set(rows) - set(headings))
    if missing:
        errors.append("missing normative SPEC rows: " + ", ".join(missing))
    if extra:
        errors.append("unknown SPEC row ids: " + ", ".join(extra))

    for section_id, row in rows.items():
        expected_title = headings.get(section_id)
        if expected_title is not None and row.get("family") != expected_title:
            errors.append(
                f"{section_id}: family must match SPEC heading {expected_title!r}"
            )
        status = row.get("status")
        if status not in ("partial", "covered"):
            errors.append(f"{section_id}: status must be 'partial' or 'covered'")
        positive = row.get("positive")
        negative = row.get("negative")
        if not isinstance(positive, list) or not isinstance(negative, list):
            errors.append(f"{section_id}: positive and negative must be arrays")
            continue
        for polarity, cases in (("positive", positive), ("negative", negative)):
            for case_index, case in enumerate(cases):
                context = f"{section_id} {polarity} case {case_index + 1}"
                if not isinstance(case, dict):
                    errors.append(f"{context}: expected an object")
                    continue
                if case.get("mode") not in ("native-check", "native-run"):
                    errors.append(f"{context}: mode must be native-check or native-run")
                try:
                    resolve_manifest_path(root, case.get("path"), context)
                    if case.get("expected") is not None:
                        resolve_manifest_path(root, case["expected"], context + " expected result")
                    elif polarity == "negative":
                        raise ManifestError(f"{context}: negative case is missing its expected result")
                except ManifestError as exc:
                    errors.append(str(exc))

        gap = row.get("gap")
        if status == "covered":
            if not positive or not negative:
                errors.append(f"{section_id}: covered rows need positive and negative cases")
            if gap is not None:
                errors.append(f"{section_id}: covered row must not retain a gap")
        else:
            if not isinstance(gap, dict):
                errors.append(f"{section_id}: partial row needs a named gap and owner")
            elif not all(
                isinstance(gap.get(key), str) and gap[key].strip()
                for key in ("issue", "owner", "detail")
            ):
                errors.append(f"{section_id}: gap needs non-empty issue, owner, and detail")

    if not isinstance(examples, dict):
        errors.append("example stdout manifest must be an object")
    else:
        if set(examples) != set(EXPECTED_EXAMPLES):
            missing_examples = sorted(set(EXPECTED_EXAMPLES) - set(examples))
            extra_examples = sorted(set(examples) - set(EXPECTED_EXAMPLES))
            if missing_examples:
                errors.append("missing example stdout: " + ", ".join(missing_examples))
            if extra_examples:
                errors.append("unknown example stdout: " + ", ".join(extra_examples))
        for example_path, expected_stdout in EXPECTED_EXAMPLES.items():
            if example_path not in examples:
                continue
            resolve_manifest_path(root, example_path, "example source")
            actual_stdout = examples[example_path]
            if not isinstance(actual_stdout, str) or actual_stdout != expected_stdout:
                errors.append(f"{example_path}: stdout differs from the frozen exact output")
            elif not actual_stdout.endswith("\n"):
                errors.append(f"{example_path}: stdout must include its final LF")

    return errors


def run_lint_self_test(
    root: Path,
    headings: dict[str, str],
    families: list[dict[str, Any]],
    examples: dict[str, str],
) -> None:
    if not families:
        raise ManifestError("cannot self-test an empty coverage manifest")
    missing_row = copy.deepcopy(families)
    missing_row.pop()
    if not validate_manifest(root, headings, missing_row, examples):
        raise ManifestError("lint self-test failed to reject a removed coverage row")

    missing_expected_case = copy.deepcopy(families)
    found_negative = False
    for row in missing_expected_case:
        if row.get("negative"):
            del row["negative"][0]["expected"]
            found_negative = True
            break
    if not found_negative or not validate_manifest(
        root, headings, missing_expected_case, examples
    ):
        raise ManifestError("lint self-test failed to reject a removed negative expected result")

    missing_example_result = copy.deepcopy(examples)
    missing_example_result.pop(next(iter(missing_example_result)))
    if not validate_manifest(root, headings, families, missing_example_result):
        raise ManifestError("lint self-test failed to reject a removed example stdout result")


def write_process_output(path: Path, content: bytes) -> None:
    path.write_bytes(content)


def run_examples(root: Path, compiler: Path, output_dir: Path, expected: dict[str, str]) -> None:
    if not compiler.is_file() or not os.access(compiler, os.X_OK):
        raise ManifestError(f"compiler is not an executable file: {compiler}")

    binary_dir = output_dir / "bin"
    logs_dir = output_dir / "logs"
    binary_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    for index, (relative_source, expected_stdout) in enumerate(expected.items(), start=1):
        source = root / relative_source
        binary = binary_dir / Path(relative_source).stem
        stem = f"{index:02d}-{Path(relative_source).stem}"
        if binary.exists():
            raise ManifestError(
                f"example output already exists; use a fresh --out directory: {binary}"
            )
        command = [
            str(compiler),
            "build",
            str(source),
            "-o",
            str(binary),
            "--target",
            "linux-x64",
            "--regions",
            "--managed",
        ]
        build = subprocess.run(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        write_process_output(logs_dir / f"{stem}.build.stdout", build.stdout)
        write_process_output(logs_dir / f"{stem}.build.stderr", build.stderr)
        if build.returncode != 0:
            detail = (build.stderr or build.stdout).decode("utf-8", errors="replace")
            raise ManifestError(
                f"native build failed for {relative_source} (exit {build.returncode}):\n{detail}"
            )
        if not binary.is_file() or not os.access(binary, os.X_OK):
            raise ManifestError(f"compiler did not emit an executable image for {relative_source}")

        execution = subprocess.run([str(binary)], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        write_process_output(logs_dir / f"{stem}.run.stdout", execution.stdout)
        write_process_output(logs_dir / f"{stem}.run.stderr", execution.stderr)
        if execution.returncode != 0:
            detail = execution.stderr.decode("utf-8", errors="replace")
            raise ManifestError(
                f"native example exited {execution.returncode}: {relative_source}\n{detail}"
            )
        expected_bytes = expected_stdout.encode("utf-8")
        if execution.stdout != expected_bytes:
            raise ManifestError(
                f"native stdout differs for {relative_source}: expected {expected_bytes!r}, "
                f"got {execution.stdout!r}"
            )
        results.append(
            {
                "source": relative_source,
                "binary": str(binary.relative_to(output_dir)),
                "command": command,
                "exit_status": execution.returncode,
                "stdout_sha256": hashlib.sha256(execution.stdout).hexdigest(),
                "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
            }
        )

    report = {
        "result": f"examples {len(results)}/4",
        "compiler": str(compiler),
        "compiler_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "target": "linux-x64",
        "managed": True,
        "regions": True,
        "examples": results,
    }
    report_path = output_dir / "examples-results.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def run_equality(root: Path, compiler: Path, output_dir: Path) -> None:
    fixture = root / "tests/v04/linux-x64-spec/equality.rey"
    expected_path = root / "tests/v04/linux-x64-spec/equality.expected"
    negative = root / "tests/native-typecheck/negative/function-equality.rey"
    expected_negative = root / "tests/native-typecheck/negative/function-equality.expect_check_fail"
    if not fixture.is_file() or not expected_path.is_file():
        raise ManifestError("structural equality fixture or expected stdout is missing")
    if not negative.is_file() or not expected_negative.is_file():
        raise ManifestError("function equality rejection fixture or expectation is missing")

    logs_dir = output_dir / "logs"
    binary_dir = output_dir / "bin"
    logs_dir.mkdir(parents=True, exist_ok=True)
    binary_dir.mkdir(parents=True, exist_ok=True)
    binary = binary_dir / "equality"
    command = [
        str(compiler),
        "build",
        str(fixture),
        "-o",
        str(binary),
        "--target",
        "linux-x64",
        "--regions",
        "--managed",
    ]
    build = subprocess.run(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    write_process_output(logs_dir / "equality.build.stdout", build.stdout)
    write_process_output(logs_dir / "equality.build.stderr", build.stderr)
    if build.returncode != 0:
        detail = (build.stderr or build.stdout).decode("utf-8", errors="replace")
        raise ManifestError(f"native structural equality fixture did not build:\n{detail}")
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise ManifestError("compiler did not emit an executable structural equality fixture")

    execution = subprocess.run([str(binary)], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    write_process_output(logs_dir / "equality.run.stdout", execution.stdout)
    write_process_output(logs_dir / "equality.run.stderr", execution.stderr)
    if execution.returncode != 0:
        detail = execution.stderr.decode("utf-8", errors="replace")
        raise ManifestError(f"structural equality fixture exited {execution.returncode}:\n{detail}")
    expected_stdout = expected_path.read_bytes()
    if execution.stdout != expected_stdout:
        raise ManifestError(
            f"structural equality stdout differs: expected {expected_stdout!r}, got {execution.stdout!r}"
        )

    check = subprocess.run(
        [
            str(compiler),
            "build",
            str(negative),
            "-o",
            str(binary_dir / "function-equality"),
            "--target",
            "linux-x64",
            "--regions",
            "--managed",
        ],
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    write_process_output(logs_dir / "function-equality.build.stdout", check.stdout)
    write_process_output(logs_dir / "function-equality.build.stderr", check.stderr)
    if check.returncode == 0:
        raise ManifestError("function equality unexpectedly passed native typechecking")
    actual_diagnostic = (check.stdout + check.stderr).decode("utf-8", errors="replace")
    required_diagnostic = expected_negative.read_text(encoding="utf-8").strip()
    if required_diagnostic not in actual_diagnostic:
        raise ManifestError(
            f"function equality rejection diagnostic differs: expected {required_diagnostic!r}, "
            f"got {actual_diagnostic!r}"
        )

    report = {
        "result": "PASS structural equality",
        "compiler": str(compiler),
        "compiler_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "target": "linux-x64",
        "positive_stdout_sha256": hashlib.sha256(execution.stdout).hexdigest(),
        "positive_binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "function_equality_rejected": True,
        "function_equality_diagnostic": required_diagnostic,
    }
    (output_dir / "equality-results.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def run_indexed(root: Path, compiler: Path, output_dir: Path) -> None:
    fixtures = [
        ("indexed", 0, (root / "tests/v04/linux-x64-spec/indexed.expected").read_bytes()),
        ("indexed-bounds", 1, b"before assignment\n"),
        ("indexed-overflow", 1, b""),
        ("indexed-divide-zero", 1, b""),
        ("indexed-remainder-zero", 1, b""),
        ("indexed-divide-overflow", 1, b""),
    ]
    logs_dir = output_dir / "logs"
    binary_dir = output_dir / "bin"
    logs_dir.mkdir(parents=True, exist_ok=True)
    binary_dir.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    for name, expected_status, expected_stdout in fixtures:
        source = root / f"tests/v04/linux-x64-spec/{name}.rey"
        binary = binary_dir / name
        if not source.is_file():
            raise ManifestError(f"indexed assignment fixture is missing: {source}")
        if binary.exists():
            raise ManifestError(f"indexed output already exists; use a fresh --out directory: {binary}")
        command = [
            str(compiler), "build", str(source), "-o", str(binary),
            "--target", "linux-x64", "--regions", "--managed",
        ]
        build = subprocess.run(command, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        write_process_output(logs_dir / f"{name}.build.stdout", build.stdout)
        write_process_output(logs_dir / f"{name}.build.stderr", build.stderr)
        if build.returncode != 0:
            detail = (build.stderr or build.stdout).decode("utf-8", errors="replace")
            raise ManifestError(f"indexed assignment build failed for {name}:\n{detail}")
        if not binary.is_file() or not os.access(binary, os.X_OK):
            raise ManifestError(f"compiler did not emit an executable image for {name}")

        execution = subprocess.run([str(binary)], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        write_process_output(logs_dir / f"{name}.run.stdout", execution.stdout)
        write_process_output(logs_dir / f"{name}.run.stderr", execution.stderr)
        if execution.returncode != expected_status:
            raise ManifestError(
                f"indexed assignment fixture {name} exited {execution.returncode}, "
                f"expected {expected_status}"
            )
        if execution.stdout != expected_stdout:
            raise ManifestError(
                f"indexed assignment stdout differs for {name}: "
                f"expected {expected_stdout!r}, got {execution.stdout!r}"
            )
        results.append({
            "source": str(source.relative_to(root)),
            "binary": str(binary.relative_to(output_dir)),
            "command": command,
            "exit_status": execution.returncode,
            "stdout_sha256": hashlib.sha256(execution.stdout).hexdigest(),
            "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        })

    report = {
        "result": "PASS indexed compound assignment",
        "compiler": str(compiler),
        "compiler_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "target": "linux-x64",
        "managed": True,
        "regions": True,
        "fixtures": results,
    }
    (output_dir / "indexed-results.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lint", action="store_true", help="lint manifest and run mutation self-tests")
    parser.add_argument("--compiler", type=Path, help="native Rey compiler for executable suites")
    parser.add_argument("--suite", choices=("examples", "equality", "indexed"), help="native verification suite to run")
    parser.add_argument("--source", required=True, type=Path, help="source checkout root")
    parser.add_argument("--out", required=True, type=Path, help="external evidence directory")
    args = parser.parse_args()
    if args.lint and args.suite is not None:
        parser.error("--lint and --suite cannot be used together")
    if not args.lint and args.suite not in ("examples", "equality", "indexed"):
        parser.error("select --lint or --suite examples|equality|indexed")
    if args.suite in ("examples", "equality", "indexed") and args.compiler is None:
        parser.error(f"--suite {args.suite} requires --compiler")

    root = args.source.resolve()
    spec_path = root / "SPEC.md"
    doc_path = root / "docs/V0.4-LINUX-X64-SURFACE.md"
    if not root.is_dir() or not spec_path.is_file() or not doc_path.is_file():
        print("SPEC manifest: source must contain SPEC.md and docs/V0.4-LINUX-X64-SURFACE.md", file=sys.stderr)
        return 1

    try:
        headings = read_spec_headings(spec_path)
        document = doc_path.read_text(encoding="utf-8")
        families = extract_json_block(document, COVERAGE_BEGIN, COVERAGE_END, "coverage")
        examples = extract_json_block(document, EXAMPLES_BEGIN, EXAMPLES_END, "example stdout")
        errors = validate_manifest(root, headings, families, examples)
        if errors:
            raise ManifestError("\n".join(errors))
        run_lint_self_test(root, headings, families, examples)

        output_dir = args.out.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        if args.lint:
            manifest_bytes = doc_path.read_bytes()
            report = {
                "result": "PASS SPEC manifest",
                "spec": "SPEC.md",
                "spec_sha256": hashlib.sha256(spec_path.read_bytes()).hexdigest(),
                "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                "normative_families": len(families),
                "example_stdout_records": len(examples),
                "lint_self_tests": [
                    "removed coverage row rejected",
                    "removed negative expected result rejected",
                    "removed example stdout rejected",
                ],
            }
            report_bytes = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8")
            report_path = output_dir / (
                "manifest-lint-" + hashlib.sha256(manifest_bytes).hexdigest()[:12] + ".json"
            )
            if report_path.exists():
                if report_path.read_bytes() != report_bytes:
                    raise ManifestError(f"existing evidence differs: {report_path}")
            else:
                report_path.write_bytes(report_bytes)
        else:
            if args.suite == "examples":
                run_examples(root, args.compiler.resolve(), output_dir, examples)
            elif args.suite == "equality":
                run_equality(root, args.compiler.resolve(), output_dir)
            else:
                run_indexed(root, args.compiler.resolve(), output_dir)
    except (ManifestError, OSError, UnicodeError) as exc:
        label = "SPEC manifest" if args.lint else "native " + str(args.suite)
        print(f"{label}: {exc}", file=sys.stderr)
        return 1

    if args.lint:
        print("PASS SPEC manifest")
    elif args.suite == "examples":
        print(f"examples {len(examples)}/4")
    elif args.suite == "equality":
        print("PASS structural equality")
    else:
        print("PASS indexed compound assignment")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

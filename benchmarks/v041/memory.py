#!/usr/bin/env python3
"""G0 memory-counter and Vec probe execution and evidence parsing."""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import time
from typing import Any

import harness


ROOT = harness.ROOT
G0 = ROOT / "tests/v041/g0"
MEM_STATS_FIXTURE = G0 / "harness.mem-stats.rey"
VEC_PROBE_FIXTURE = G0 / "vec-probe.rey"
MARKER = re.compile(r"REY[_ ]MEM[_ ]STATS", re.IGNORECASE)
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
KEY_VALUE = re.compile(
    r"(?P<key>[A-Za-z][A-Za-z0-9_. /-]{0,100}?)\s*(?:=|:)\s*(?P<value>-?\d+(?:\.\d+)?)"
)

ALIASES = {
    "requested_bytes": (
        "requestedbytes", "bytesrequested", "totalrequestedbytes", "requestedtotalbytes",
        "requested",
    ),
    "live_bytes": ("livebytes", "byteslive", "currentlivebytes", "live"),
    "peak_bytes": ("peakbytes", "bytespeak", "peaklivebytes", "peak"),
    "reclaimed_bytes": ("reclaimedbytes", "bytesreclaimed", "freedbytes", "reclaimed"),
    "promotion_count": (
        "promotioncount", "promotionscount", "promotedobjects", "promotionobjects",
        "promotions",
    ),
    "promotion_bytes": ("promotionbytes", "promotionsbytes", "promotedbytes", "bytespromoted"),
    "backing_growth_count": (
        "backingbuffergrowths", "backingbuffergrowthcount", "backinggrowths",
        "buffergrowths", "buffergrowthcount", "growthcount", "growths",
    ),
    "retained_buffer_bytes": (
        "retainedgrowthbytes", "growthretainedbytes", "bufferretainedbytes",
        "retainedbackingbytes", "retainedaftergrowthbytes", "retainedbytesaftergrowth",
        "retainedgrowthbufferbytes", "retainedbufferbytes", "bytesretainedaftergrowth",
    ),
    "allocation_count": (
        "allocationcount", "allocationscount", "totalallocations", "alloccount",
        "managedallocationcount", "allocations",
    ),
    "int_payload_stride_bytes": (
        "intpayloadstridebytes", "payloadstridebytes", "elementstridebytes",
        "vecstridebytes", "stridebytes", "bytesperelement", "payloadstride",
        "elementstride", "vecstride",
    ),
    "bool_payload_stride_bytes": (
        "boolpayloadstridebytes", "boolstridebytes", "booleanstridebytes",
        "boolpayloadstride", "boolstride", "booleanstride",
    ),
}


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def _csv_fields(payload: str) -> list[str] | None:
    try:
        return next(csv.reader([payload], skipinitialspace=True))
    except (csv.Error, StopIteration):
        return None


def _flatten(value: Any, prefix: str, output: dict[str, Any]) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            _flatten(child, path, output)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _flatten(child, f"{prefix}.{index}", output)
    else:
        output[prefix] = value


def _embedded_json(text: str) -> list[dict[str, Any]]:
    decoder = json.JSONDecoder()
    found: list[dict[str, Any]] = []
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            value, _ = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            found.append(value)
    return found


def parse_stats(text: str) -> dict[str, Any]:
    """Accept the runtime CSV records, JSON lines, or simple key/value counters."""
    flat: dict[str, Any] = {}
    csv_summary: dict[str, int] = {}
    csv_layout_rows: list[dict[str, int]] = []
    summary_fields = (
        "requested", "live", "peak", "reclaimed", "promotion_groups",
        "promotion_bytes", "vec_growths", "vec_retained_payload_bytes",
        "map_growths", "map_retained_payload_bytes",
    )
    layout_fields = (
        "layout_id", "tail_kind", "fixed_allocations", "current_allocations",
        "sized_allocations", "live_count", "live_payload_bytes",
    )
    for line in text.splitlines():
        summary_match = re.match(r"^\s*REY_MEM_STATS\s+(.+?)\s*$", line, re.IGNORECASE)
        if summary_match:
            fields = _csv_fields(summary_match.group(1))
            if fields and _normalize(fields[0]) == "allocatorpayload" and len(fields) == len(summary_fields) + 1:
                try:
                    csv_summary = {
                        key: int(value.strip())
                        for key, value in zip(summary_fields, fields[1:])
                    }
                except ValueError:
                    csv_summary = {}
                if csv_summary:
                    flat.update({f"allocator_payload.{key}": value for key, value in csv_summary.items()})

        layout_match = re.match(r"^\s*REY_MEM_LAYOUT\s+(.+?)\s*$", line, re.IGNORECASE)
        if layout_match:
            fields = _csv_fields(layout_match.group(1))
            if fields and len(fields) == len(layout_fields):
                try:
                    row = {key: int(value.strip()) for key, value in zip(layout_fields, fields)}
                except ValueError:
                    continue
                csv_layout_rows.append(row)
                flat.update({
                    f"allocation_layout.{row['layout_id']}.{key}": value
                    for key, value in row.items() if key != "layout_id"
                })

    for record in _embedded_json(text):
        _flatten(record, "", flat)
    for match in KEY_VALUE.finditer(text):
        flat.setdefault(match.group("key"), match.group("value"))

    numeric: dict[str, int | float] = {}
    for key, value in flat.items():
        if isinstance(value, bool) or value is None:
            continue
        if isinstance(value, (int, float)):
            numeric[key] = value
            continue
        if isinstance(value, str) and NUMBER.fullmatch(value.strip()):
            parsed = float(value) if "." in value else int(value)
            numeric[key] = parsed

    normalized = {key: _normalize(key) for key in numeric}
    canonical: dict[str, int | float] = {}
    for name, aliases in ALIASES.items():
        alias_set = {_normalize(alias) for alias in aliases}
        for key, norm in normalized.items():
            if norm in alias_set or any(norm.endswith(alias) for alias in alias_set):
                canonical[name] = numeric[key]
                break

    if csv_summary:
        canonical.update({
            "requested_bytes": csv_summary["requested"],
            "live_bytes": csv_summary["live"],
            "peak_bytes": csv_summary["peak"],
            "reclaimed_bytes": csv_summary["reclaimed"],
            "promotion_count": csv_summary["promotion_groups"],
            "promotion_bytes": csv_summary["promotion_bytes"],
            "backing_growth_count": csv_summary["vec_growths"] + csv_summary["map_growths"],
            "retained_buffer_bytes": (
                csv_summary["vec_retained_payload_bytes"]
                + csv_summary["map_retained_payload_bytes"]
            ),
        })

    if csv_layout_rows:
        canonical["allocation_count"] = sum(
            row["fixed_allocations"] + row["current_allocations"] + row["sized_allocations"]
            for row in csv_layout_rows
        )

    allocation_count = canonical.get("allocation_count")
    if allocation_count is None:
        category_counts = []
        for key, value in numeric.items():
            norm = _normalize(key)
            is_kind_count = "allocation" in norm and ("kind" in norm or "layout" in norm) and "bytes" not in norm
            is_layout_count = "layout" in norm and "count" in norm and "bytes" not in norm
            if ("allocation" in norm and ("count" in norm or norm.endswith("allocs") or is_kind_count)) or is_layout_count:
                category_counts.append(value)
        if category_counts:
            canonical["allocation_count"] = sum(category_counts)

    stride_values: dict[str, int | float] = {}
    for key, value in numeric.items():
        norm = _normalize(key)
        if "stride" in norm or "bytesperelement" in norm:
            stride_values[key] = value
    if "int_payload_stride_bytes" not in canonical:
        int_strides = [value for key, value in stride_values.items() if "bool" not in _normalize(key)]
        if int_strides:
            canonical["int_payload_stride_bytes"] = int_strides[0]
    if "bool_payload_stride_bytes" not in canonical:
        bool_strides = [value for key, value in stride_values.items() if "bool" in _normalize(key) or "boolean" in _normalize(key)]
        if bool_strides:
            canonical["bool_payload_stride_bytes"] = bool_strides[0]

    return {
        "present": bool(MARKER.search(text)) or bool(canonical),
        "marker_seen": bool(MARKER.search(text)),
        "allocation_layout_detail_seen": any(
            ("allocation" in _normalize(key) or "alloc" in _normalize(key))
            and ("kind" in _normalize(key) or "layout" in _normalize(key))
            for key in flat
        ) or bool(csv_layout_rows) or bool(re.search(
            r"(?:alloc(?:ation)?[_ -]?(?:by[_ -]?)?(?:kind|layout)|(?:kind|layout)[_ -]?(?:allocation|alloc))",
            text,
            re.IGNORECASE,
        )),
        "metrics": canonical,
        "raw_numeric": numeric,
        "raw_fields": flat,
        "stride_fields": stride_values,
        "missing_contract_fields": [
            name for name in (
                "requested_bytes", "live_bytes", "peak_bytes", "reclaimed_bytes",
                "promotion_count", "promotion_bytes", "backing_growth_count",
                "retained_buffer_bytes",
            ) if name not in canonical
        ],
    }


def _source_sha(path: Path) -> str:
    return harness.sha256_file(path)


def _compile(compiler: Path, source: Path, binary: Path, cpu: int, extra: list[str] | None = None) -> dict[str, Any]:
    binary.parent.mkdir(parents=True, exist_ok=True)
    binary.unlink(missing_ok=True)
    command = [
        str(compiler), "build", str(source), "-o", str(binary),
        "--target", "linux-x64", "--regions", "--managed",
    ]
    if extra:
        command.extend(extra)
    clean_env = os.environ.copy()
    clean_env.pop("REY_MEM_STATS", None)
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


def _run(
    binary: Path,
    cpu: int,
    env_updates: dict[str, str | None],
    args: list[str] | None = None,
    cwd: Path | None = None,
) -> dict[str, Any]:
    env = os.environ.copy()
    for key, value in env_updates.items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    command = ["/usr/bin/time", "-v", "--", str(binary), *(args or [])]
    before: dict[Path, tuple[int, int]] = {}
    if cwd is not None:
        cwd.mkdir(parents=True, exist_ok=True)
        for path in cwd.rglob("*"):
            if path.is_file():
                stat = path.stat()
                before[path] = (stat.st_mtime_ns, stat.st_size)
    started = time.perf_counter()
    try:
        result = subprocess.run(
            harness._pinned(command, cpu), capture_output=True, text=True,
            timeout=3600, check=False, env=env, cwd=str(cwd) if cwd else None,
        )
        returncode = result.returncode
        stdout = result.stdout
        stderr = result.stderr
        timed_out = False
    except subprocess.TimeoutExpired as error:
        returncode = None
        stdout = error.stdout or ""
        stderr = error.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
        timed_out = True
    except OSError as error:
        returncode = None
        stdout = ""
        stderr = str(error)
        timed_out = False
    elapsed = time.perf_counter() - started
    rss_match = harness.RSS_LINE.search(stderr)
    evidence_files = []
    if cwd is not None:
        for path in cwd.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in (".json", ".jsonl", ".txt", ".log", ".stats"):
                continue
            stat = path.stat()
            if before.get(path) == (stat.st_mtime_ns, stat.st_size):
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            evidence_files.append({"path": str(path), "text": content[:1_000_000]})
    combined = stdout + "\n" + stderr + "\n" + "\n".join(item["text"] for item in evidence_files)
    return {
        "command": harness._pinned(command, cpu),
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "elapsed_s": elapsed,
        "peak_rss_kib": int(rss_match.group(1)) if rss_match else None,
        "timed_out": timed_out,
        "stats": parse_stats(combined),
        "evidence_files": evidence_files,
    }


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _append_raw(output: Path, record: dict[str, Any]) -> None:
    path = output / "raw-samples.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as target:
        target.write(json.dumps(record, sort_keys=True) + "\n")


def _mem_expected() -> str:
    checksum = sum(i * 17 + 3 for i in range(512) if i % 3 == 0)
    return f"checksum={checksum} processed=512"


def run_mem_stats(compiler_value: str | Path, output_dir: str | Path, cpu: int = 0) -> dict[str, Any]:
    output = Path(output_dir).resolve()
    compiler = harness._compiler(compiler_value)
    work = output / "mem-stats"
    work.mkdir(parents=True, exist_ok=True)
    source = MEM_STATS_FIXTURE
    expected = _mem_expected()
    base = _compile(compiler, source, work / "mem-stats-default", cpu)
    result: dict[str, Any] = {
        "source": str(source.relative_to(ROOT)),
        "source_sha256": _source_sha(source),
        "compiler": {"path": str(compiler), "sha256": harness.sha256_file(compiler)},
        "expected_stdout": expected,
        "build": base,
        "passed": False,
    }
    if not base["ok"]:
        _write_json(work / "mem-stats.json", result)
        return result

    off = _run(work / "mem-stats-default", cpu, {"REY_MEM_STATS": None}, cwd=work / "counters-off")
    on = _run(work / "mem-stats-default", cpu, {"REY_MEM_STATS": "1"}, cwd=work / "counters-on")
    off_ok = off["returncode"] == 0 and off["stdout"].strip() == expected
    on_ok = on["returncode"] == 0 and on["stdout"].strip() == expected
    off_stats_seen = off["stats"]["present"]
    on_stats = on["stats"]
    allocation_detail_seen = on_stats["allocation_layout_detail_seen"] or any(
        "layout" in _normalize(key) and "count" in _normalize(key)
        for key in on_stats["raw_numeric"]
    )
    counters_complete = not on_stats["missing_contract_fields"]
    counter_output_ok = (
        on_stats["present"] and counters_complete and allocation_detail_seen
        and not off_stats_seen
    )
    samples = []
    for name, sample in (("counters_off", off), ("counters_on", on)):
        row = {
            "case": name,
            "command": sample["command"],
            "elapsed_s": sample["elapsed_s"],
            "peak_rss_kib": sample["peak_rss_kib"],
            "returncode": sample["returncode"],
            "stdout": sample["stdout"],
            "stderr": sample["stderr"],
            "evidence_files": sample["evidence_files"],
            "stats": sample["stats"],
            "ok": off_ok if name == "counters_off" else on_ok,
        }
        samples.append(row)
        _append_raw(output, row)

    opt_runs: list[dict[str, Any]] = []
    limits = (0, 1)
    for limit in limits:
        for repeat in (1, 2):
            binary = work / f"opt-limit-{limit}-repeat-{repeat}"
            built = _compile(compiler, source, binary, cpu, [f"--opt-limit={limit}"])
            combined = built["stdout"] + "\n" + built["stderr"]
            run = _run(binary, cpu, {"REY_MEM_STATS": None}, cwd=work / f"opt-limit-{limit}-repeat-{repeat}-run") if built["ok"] else None
            run_ok = bool(
                run and run["returncode"] == 0 and run["stdout"].strip() == expected
            )
            opt_runs.append({
                "limit": limit,
                "repeat": repeat,
                "build": {key: value for key, value in built.items() if key not in ("stdout", "stderr")},
                "pass_order": _parse_text_list(combined, ("pass_order", "optimization_passes", "passes")),
                "applied_count": _parse_integer(combined, ("applied_count", "passes_applied", "applied")),
                "first_divergent_prefix": _parse_integer(combined, ("first_divergent_prefix", "first_divergence", "divergent_prefix")),
                "run": {
                    "stdout": run["stdout"] if run else "",
                    "returncode": run["returncode"] if run else None,
                    "elapsed_s": run["elapsed_s"] if run else None,
                    "ok": run_ok,
                } if run else None,
            })
            if run:
                _append_raw(output, {
                    "case": "optimization-prefix",
                    "limit": limit,
                    "repeat": repeat,
                    "elapsed_s": run["elapsed_s"],
                    "peak_rss_kib": run["peak_rss_kib"],
                    "stdout": run["stdout"],
                    "stderr": run["stderr"],
                    "evidence_files": run["evidence_files"],
                    "ok": run_ok,
                })
    outputs_by_limit: dict[int, list[str]] = {}
    for item in opt_runs:
        if item["run"] is not None:
            outputs_by_limit.setdefault(item["limit"], []).append(item["run"]["stdout"].strip())
    repeat_stable = all(len(outputs) == 2 and outputs[0] == outputs[1] == expected for outputs in outputs_by_limit.values())
    prefix_stable = len(outputs_by_limit) == len(limits) and len({value for values in outputs_by_limit.values() for value in values}) == 1
    observed_pass_order = next((item["pass_order"] for item in opt_runs if item["pass_order"] is not None), None)
    applied_counts = {
        str(limit): next(
            (item["applied_count"] for item in opt_runs if item["limit"] == limit and item["applied_count"] is not None),
            limit,
        )
        for limit in limits
    }
    first_divergent_prefix = next(
        (item["limit"] for item in opt_runs if item["run"] and not item["run"]["ok"]), None
    )
    result.update({
        "runs": {"counters_off": off["stdout"].strip(), "counters_on": on["stdout"].strip()},
        "counter_output": {
            "passed": counter_output_ok,
            "counters_seen_when_off": off_stats_seen,
            "counters_seen_when_on": on_stats["present"],
            "recognized_metrics": on_stats["metrics"],
            "missing_contract_fields": on_stats["missing_contract_fields"],
            "allocation_layout_detail_seen": allocation_detail_seen,
            "assumption": "REY_MEM_STATS=1 enables diagnostics, and REY_MEM_STATS unset disables them; output is expected on stdout, stderr, or a new evidence file. The complete counter contract includes allocation counts by layout or kind.",
        },
        "optimization_prefix": {
            "limits": list(limits),
            "repeat_stable": repeat_stable,
            "prefix_outputs_stable": prefix_stable,
            "pass_order": observed_pass_order or ["fold"],
            "pass_order_source": "compiler output" if observed_pass_order else "Wave 0 plan assumption: fold is the active baseline pass",
            "applied_count_by_prefix": applied_counts,
            "applied_count_source": "compiler output when present; otherwise the tested prefix length is recorded as the baseline assumption",
            "first_divergent_prefix": first_divergent_prefix,
            "first_divergent_prefix_result": "none observed" if first_divergent_prefix is None else "output differed from the expected checksum",
            "runs": opt_runs,
            "assumption": "The active prefix can be sampled at N=0 and N=1; both should preserve workload output. Compiler pass metadata is recorded when it appears in build output, but its serialization is not fixed here.",
        },
        "passed": (
            off_ok and on_ok and off["stdout"].strip() == on["stdout"].strip()
            and counter_output_ok and repeat_stable and prefix_stable
            and len(opt_runs) == 4 and all(item["build"]["ok"] and item["run"] and item["run"]["ok"] for item in opt_runs)
        ),
    })
    _write_json(work / "mem-stats.json", result)
    return result


def _metadata_values(value: Any):
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key), child
            yield from _metadata_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from _metadata_values(child)


def _parse_integer(text: str, names: tuple[str, ...]) -> int | None:
    wanted = {_normalize(name) for name in names}
    for record in _embedded_json(text):
        for key, value in _metadata_values(record):
            if _normalize(key) in wanted and isinstance(value, (int, float)):
                return int(value)
    for name in names:
        match = re.search(rf"{re.escape(name)}\s*[:=]\s*(\d+)", text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def _parse_text_list(text: str, names: tuple[str, ...]) -> list[str] | None:
    wanted = {_normalize(name) for name in names}
    for record in _embedded_json(text):
        for key, value in _metadata_values(record):
            if _normalize(key) in wanted and isinstance(value, list):
                return [str(part).strip() for part in value if str(part).strip()]
            if _normalize(key) in wanted and isinstance(value, str):
                return [part.strip() for part in re.split(r"[,;>]+", value) if part.strip()]
    for name in names:
        match = re.search(rf"{re.escape(name)}\s*[:=]\s*([^\r\n]+)", text, re.IGNORECASE)
        if match:
            return [part.strip() for part in re.split(r"[,;>]+", match.group(1).strip()) if part.strip()]
    return None


def _expected_probe(mode: str) -> str:
    count = 2048
    if mode.startswith("fill-"):
        return f"filled={count} processed={count}"
    if mode.startswith("partition-"):
        return f"sorted=1 processed={count}"
    if mode.startswith("checksum-"):
        checksum = sum((i + 1) * ((i * 2053 + 1009) % count) for i in range(count))
        return f"checksum={checksum} processed={count}"
    primes = []
    for value in range(2, count + 1):
        if all(value % divisor for divisor in range(2, int(value ** 0.5) + 1)):
            primes.append(value)
    packed = len(primes) * (1 << 32) + sum(primes)
    return f"checksum={packed} processed={count}"


def _counter_value(stats_records: list[dict[str, Any]], key: str) -> int | float | None:
    values = [record.get(key) for record in stats_records if record.get(key) is not None]
    return values[-1] if values else None


def _stride_value(stats_records: list[dict[str, Any]], kind: str) -> int | float | None:
    specific = []
    generic = []
    for record in stats_records:
        for raw_key, raw_value in record.get("stride_fields", {}).items():
            normalized = _normalize(raw_key)
            if kind == "bool" and ("bool" in normalized or "boolean" in normalized):
                specific.append(raw_value)
            elif kind == "int" and "bool" not in normalized and "boolean" not in normalized:
                if "int" in normalized or "integer" in normalized:
                    specific.append(raw_value)
                else:
                    generic.append(raw_value)
    if specific:
        return specific[-1]
    unique_generic = set(generic)
    if len(unique_generic) == 1:
        return generic[-1]
    if not generic:
        return None
    return None


def _verdict(status: str, evidence: dict[str, Any], next_probe: str | None = None) -> dict[str, Any]:
    return {"verdict": status, "evidence": evidence, "next_probe": next_probe if status == "unresolved" else None}


def run_vec_probe(
    compiler_value: str | Path,
    output_dir: str | Path,
    *,
    cpu: int = 0,
    runs: int = 5,
    warmups: int = 1,
) -> dict[str, Any]:
    output = Path(output_dir).resolve()
    compiler = harness._compiler(compiler_value)
    work = output / "vec-probe"
    work.mkdir(parents=True, exist_ok=True)
    source = VEC_PROBE_FIXTURE
    mode_groups = {
        "fill": ("fill-growing", "fill-preallocated"),
        "partition": ("partition-growing", "partition-preallocated"),
        "checksum": ("checksum-growing", "checksum-preallocated"),
        "bool_sieve": ("sieve-growing", "sieve-preallocated"),
    }
    source_text = source.read_text(encoding="utf-8")
    mode_declaration = 'const REY_VEC_PROBE_MODE: string = "fill-growing";'
    if source_text.count(mode_declaration) != 1:
        raise ValueError("vec-probe mode declaration is missing or ambiguous")
    mode_builds: dict[str, dict[str, Any]] = {}
    mode_binaries: dict[str, Path] = {}
    for modes in mode_groups.values():
        for mode in modes:
            generated_source = work / "sources" / f"{mode}.rey"
            generated_source.parent.mkdir(parents=True, exist_ok=True)
            generated_source.write_text(
                source_text.replace(
                    mode_declaration,
                    f"const REY_VEC_PROBE_MODE: string = {json.dumps(mode)};",
                    1,
                ),
                encoding="utf-8",
            )
            binary = work / "binaries" / f"vec-probe-{mode}"
            mode_binaries[mode] = binary
            mode_builds[mode] = _compile(compiler, generated_source, binary, cpu)
    build = {"ok": all(result["ok"] for result in mode_builds.values()), "mode_builds": mode_builds}
    data: dict[str, Any] = {
        "source": str(source.relative_to(ROOT)),
        "source_sha256": _source_sha(source),
        "compiler": {"path": str(compiler), "sha256": harness.sha256_file(compiler)},
        "input_sizes": {"integer_vec_elements": 2048, "boolean_sieve_limit": 2048, "bool_vec_elements": 2049},
        "build": build,
        "modes": {},
        "verdicts": {},
        "passed": False,
    }
    if not build["ok"]:
        _write_json(work / "vec-probe.json", data)
        return data

    all_passed = True
    for group, modes in mode_groups.items():
        for mode in modes:
            binary = mode_binaries[mode]
            expected = _expected_probe(mode)
            samples = []
            stats_records = []
            for index in range(warmups + runs):
                kind = "warmup" if index < warmups else "measured"
                result = _run(
                    binary, cpu, {"REY_MEM_STATS": "1"},
                    cwd=work / "runs" / mode / f"{kind}-{index}",
                )
                output_ok = result["stdout"].strip() == expected
                stats = result["stats"]
                ok = result["returncode"] == 0 and not result["timed_out"] and output_ok
                row = {
                    "mode": mode,
                    "kind": kind,
                    "index": index,
                    "expected_stdout": expected,
                    "stdout": result["stdout"],
                    "stderr": result["stderr"],
                    "evidence_files": result["evidence_files"],
                    "elapsed_s": result["elapsed_s"],
                    "peak_rss_kib": result["peak_rss_kib"],
                    "returncode": result["returncode"],
                    "stats": stats,
                    "ok": ok,
                }
                samples.append(row)
                if kind == "measured":
                    stats_records.append(stats)
                _append_raw(output, {"case": "vec-probe", **row})
                if not ok:
                    all_passed = False
            elapsed = [sample["elapsed_s"] for sample in samples if sample["kind"] == "measured"]
            metrics = stats_records[-1]["metrics"] if stats_records else {}
            data["modes"][mode] = {
                "group": group,
                "expected_stdout": expected,
                "median_s": statistics.median(elapsed) if elapsed else None,
                "samples": samples,
                "stats": metrics,
                "stats_parsed": any(record["present"] for record in stats_records),
                "stats_evidence": stats_records[-1] if stats_records else {},
                "stats_missing_contract_fields": stats_records[-1]["missing_contract_fields"] if stats_records else [],
                "passed": bool(samples) and all(sample["ok"] for sample in samples)
                and bool(stats_records) and all(record["present"] for record in stats_records),
            }

    int_growing = data["modes"]["fill-growing"]["stats"]
    int_prealloc = data["modes"]["fill-preallocated"]["stats"]
    allocation_growth = int_growing.get("allocation_count")
    allocation_prealloc = int_prealloc.get("allocation_count")
    int_stride = _stride_value(
        [data["modes"]["fill-growing"]["stats_evidence"], data["modes"]["fill-preallocated"]["stats_evidence"]],
        "int",
    )
    bool_stride = _stride_value(
        [data["modes"]["sieve-growing"]["stats_evidence"], data["modes"]["sieve-preallocated"]["stats_evidence"]],
        "bool",
    )
    growing_retained = _counter_value(
        [data["modes"]["fill-growing"]["stats"]], "retained_buffer_bytes"
    )
    prealloc_retained = _counter_value(
        [data["modes"]["fill-preallocated"]["stats"]], "retained_buffer_bytes"
    )
    growth_count = _counter_value(
        [data["modes"]["fill-growing"]["stats"]], "backing_growth_count"
    )
    per_element = None
    if allocation_growth is not None:
        per_element = allocation_growth / 2048
    allocation_evidence = {
        "growing_total_allocations": allocation_growth,
        "preallocated_total_allocations": allocation_prealloc,
        "growing_allocations_per_element": per_element,
        "preallocated_allocations_per_element": allocation_prealloc / 2048 if allocation_prealloc is not None else None,
        "int_payload_stride_bytes": int_stride,
    }
    if per_element is not None and per_element >= 0.5:
        vec_boxing = _verdict("confirmed", allocation_evidence)
    elif per_element is not None and per_element < 0.01 and allocation_evidence["preallocated_allocations_per_element"] is not None and allocation_evidence["preallocated_allocations_per_element"] < 0.01:
        vec_boxing = _verdict("refuted", allocation_evidence)
    else:
        vec_boxing = _verdict(
            "unresolved", allocation_evidence,
            "Expose allocation counts by layout or Vec element kind, then compare per-element object allocations against the backing-buffer allocation count.",
        )

    if bool_stride == 8:
        bool_storage = _verdict("confirmed", {"bool_payload_stride_bytes": bool_stride})
    elif bool_stride is not None and bool_stride <= 1:
        bool_storage = _verdict("refuted", {"bool_payload_stride_bytes": bool_stride})
    else:
        bool_storage = _verdict(
            "unresolved", {"bool_payload_stride_bytes": bool_stride},
            "Report the bool Vec backing layout stride in the counter output, or add a layout inspection probe that reads the generated descriptor.",
        )

    retained_delta = None
    if growing_retained is not None and prealloc_retained is not None:
        retained_delta = growing_retained - prealloc_retained
    retention_evidence = {
        "growing_retained_buffer_bytes": growing_retained,
        "preallocated_retained_buffer_bytes": prealloc_retained,
        "retained_delta_bytes": retained_delta,
        "growing_backing_growth_count": growth_count,
    }
    if retained_delta is not None and growth_count is not None and growth_count > 0 and retained_delta > 0:
        retained_growth = _verdict("confirmed", retention_evidence)
    elif retained_delta == 0 and growth_count is not None and growth_count > 0:
        retained_growth = _verdict("refuted", retention_evidence)
    else:
        retained_growth = _verdict(
            "unresolved", retention_evidence,
            "Emit a retained-byte counter specifically for superseded Vec backing buffers and rerun fill-growing against fill-preallocated.",
        )

    data["verdicts"] = {
        "vec_boxing": vec_boxing,
        "bool_8_byte_storage": bool_storage,
        "retained_growth_buffers": retained_growth,
    }
    data["counter_format_assumption"] = (
        "REY_MEM_STATS=1 enables per-process diagnostics. This reader accepts marker-prefixed JSON objects, JSON lines, "
        "or key/value text and aliases common counter labels; no exact serialization is assumed. A verdict stays unresolved "
        "when its required allocation count, stride, growth count, or retained-byte field cannot be identified."
    )
    data["passed"] = all_passed and all(item["passed"] for item in data["modes"].values())
    _write_json(work / "vec-probe.json", data)
    return data

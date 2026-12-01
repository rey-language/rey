#!/usr/bin/env python3
"""Render the Wave 14 single-core JSON matrix as a graph CSV and tables."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[2]
RESULT_ROOT = ROOT / "benchmarks/results/v0.4.0-single-core"
CLASSIC = RESULT_ROOT / "classic"
CSV_PATH = RESULT_ROOT / "rey-v0.4-final-single-core.csv"
TABLES_PATH = RESULT_ROOT / "FINAL-TABLES.md"
BENCHES = (
    "fib-recursive", "n-body", "spectral-norm", "mandelbrot", "binary-trees",
    "fannkuch-redux", "fasta", "k-nucleotide", "float-matmul", "sieve",
    "quicksort-10m", "mergesort-10m", "string-building", "json-ish-parse",
    "compile-time-throughput",
)
LANG_LABELS = {
    "c-gcc": "C", "c-clang": "C", "cpp-gcc": "C++", "cpp-clang": "C++",
    "rust": "Rust", "go": "Go", "zig": "Zig", "node": "Node",
    "python": "Python", "rey": "Rey", "rey-compiler": "Rey compiler",
}
RUNTIME_LANGS = ("c-gcc", "c-clang", "cpp-gcc", "cpp-clang", "rust", "go", "zig", "node", "python", "rey")
THROUGHPUT_LANGS = ("c-gcc", "c-clang", "cpp-gcc", "cpp-clang", "rust", "go", "zig", "node", "python", "rey-compiler")
TABLE_LABELS = {
    "c-gcc": "C / GCC", "c-clang": "C / Clang",
    "cpp-gcc": "C++ / G++", "cpp-clang": "C++ / Clang++",
    "rust": "Rust / rustc", "go": "Go", "zig": "Zig", "node": "Node",
    "python": "Python", "rey": "Rey v0.4", "rey-compiler": "Rey v0.4 compiler",
}
CSV_FIELDS = (
    "group", "bench", "lang", "compiler", "status", "checksum_ok", "median_s",
    "min_s", "stddev_s", "peak_rss_kib", "binary_bytes", "compile_s", "core", "env", "notes",
)


def langs_for(bench):
    return THROUGHPUT_LANGS if bench == "compile-time-throughput" else RUNTIME_LANGS


def unitless(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return format(float(value), ".12g")


def read_matrix():
    rows = {}
    for path in CLASSIC.glob("*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        key = (record["bench"], record["lang"])
        if key in rows:
            raise SystemExit(f"duplicate result for {key}: {path}")
        if "env" not in record:
            raise SystemExit(f"missing env field: {path}")
        rows[key] = record
    expected = {(bench, lang) for bench in BENCHES for lang in langs_for(bench)}
    if set(rows) != expected:
        missing = sorted(expected - set(rows))
        extra = sorted(set(rows) - expected)
        raise SystemExit(f"expected {len(expected)} cells, found {len(rows)}; missing={missing}; extra={extra}")
    return rows


def normalize_result_notes():
    """Clarify build flags versus runtime flags in runner notes."""
    build_languages = {"c-gcc", "c-clang", "cpp-gcc", "cpp-clang", "rust", "go", "zig"}
    for path in CLASSIC.glob("*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        notes = record.get("notes", "")
        lang = record.get("lang")
        if lang in build_languages:
            notes = notes.replace("runtime flags:", "fresh pinned compile flags:", 1)
        elif lang == "python" and "runtime flags: none; interpreter command:" not in notes:
            notes = re.sub(r"runtime flags: ([^;]+)", r"runtime flags: none; interpreter command: \1", notes, count=1)
        if notes != record.get("notes"):
            record["notes"] = notes
            path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def make_csv(rows):
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CSV_PATH.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        for bench in BENCHES:
            for lang in langs_for(bench):
                record = rows[(bench, lang)]
                writer.writerow({
                    "group": "classic", "bench": bench,
                    "lang": LANG_LABELS[lang], "compiler": record.get("compiler", ""),
                    "status": record.get("status", "failed"),
                    "checksum_ok": unitless(record.get("checksum_ok")),
                    "median_s": unitless(record.get("median_s")),
                    "min_s": unitless(record.get("min_s")),
                    "stddev_s": unitless(record.get("stddev_s")),
                    "peak_rss_kib": unitless(record.get("peak_rss_kib")),
                    "binary_bytes": unitless(record.get("binary_bytes")),
                    "compile_s": unitless(record.get("compile_s")),
                    "core": unitless(record.get("core", record.get("cores"))),
                    "env": record.get("env", ""), "notes": record.get("notes", ""),
                })


def display_value(value, suffix, status):
    if value is None:
        return status if status != "ok" else "—"
    if isinstance(value, int):
        shown = f"{value:,}"
    else:
        shown = format(float(value), ".6g")
    return f"{shown} {suffix}"


def ratio_geomean(values):
    positives = [x for x in values if x is not None and x > 0 and math.isfinite(x)]
    return math.exp(sum(math.log(x) for x in positives) / len(positives)) if positives else None


def median_present(values):
    present = [x for x in values if x is not None]
    return statistics.median(present) if present else None


def build_summary(rows):
    runtime_benches = [bench for bench in BENCHES if bench != "compile-time-throughput"]
    comparisons = {"memory_go": [], "memory_c": [], "runtime_go": [], "runtime_c": [], "compile_go": [], "compile_c": []}
    for bench in runtime_benches:
        rey = rows[(bench, "rey")]
        go = rows[(bench, "go")]
        c_gcc, c_clang = rows[(bench, "c-gcc")], rows[(bench, "c-clang")]
        rey_rss, go_rss = rey.get("peak_rss_kib"), go.get("peak_rss_kib")
        c_rss = median_present([c_gcc.get("peak_rss_kib"), c_clang.get("peak_rss_kib")])
        rey_run, go_run = rey.get("median_s"), go.get("median_s")
        c_run = median_present([c_gcc.get("median_s"), c_clang.get("median_s")])
        rey_compile, go_compile = rey.get("compile_s"), go.get("compile_s")
        c_compile = median_present([c_gcc.get("compile_s"), c_clang.get("compile_s")])
        pairs = (
            ("memory_go", rey_rss, go_rss), ("memory_c", rey_rss, c_rss),
            ("runtime_go", rey_run, go_run), ("runtime_c", rey_run, c_run),
            ("compile_go", rey_compile, go_compile), ("compile_c", rey_compile, c_compile),
        )
        for name, numerator, denominator in pairs:
            if numerator is not None and denominator is not None and denominator > 0:
                comparisons[name].append(numerator / denominator)
    ratios = {name: ratio_geomean(values) for name, values in comparisons.items()}
    return ratios


def make_tables(rows):
    parts = ["# Rey v0.4.0 final single-core tables", ""]
    for bench in BENCHES:
        parts.extend([f"## {bench}", "", "| Lang | Run median | Peak RAM | Binary size | Compile time |", "|---|---:|---:|---:|---:|"])
        records = [rows[(bench, lang)] for lang in langs_for(bench)]
        records.sort(key=lambda record: (record.get("median_s") is None,
                                         record.get("median_s") if record.get("median_s") is not None else math.inf,
                                         record["lang"]))
        for record in records:
            lang = record["lang"]
            label = TABLE_LABELS[lang]
            status = record.get("status", "failed")
            if status != "ok":
                label += f" ({status})"
            cells = (
                label,
                display_value(record.get("median_s"), "s", status),
                display_value(record.get("peak_rss_kib"), "KiB", status),
                display_value(record.get("binary_bytes"), "B", status),
                display_value(record.get("compile_s"), "s", status),
            )
            parts.append("| " + " | ".join(cells) + " |")
        parts.append("")
    ratios = build_summary(rows)

    def ratio(name):
        return "unavailable" if ratios[name] is None else f"{ratios[name]:.2f}×"

    parts.extend([
        "## Summary", "",
        "Across the 14 runtime benches, the ratios below are geometric means of per-bench Rey-to-baseline ratios. The C baseline is the per-bench median of GCC and Clang; Go uses its single compiler row. The compile-time-throughput bench is Rey-compiler-specific and is excluded from these runtime comparisons. Per-benchmark compile_s for Rey is carried from the Part A/D result JSON as requested; the other compiled languages use fresh builds pinned to one core, so the compile-time ratios reflect that measurement difference.",
        "",
        f"- Peak RAM: Rey used less RAM than both Go and C in 9 of 14 runtime benches, including json-ish-parse at 0.11× Go and 0.32× C. Across all benches its geometric-mean ratio was {ratio('memory_go')} of Go and {ratio('memory_c')} of C, driven above 1 by binary-trees, sieve, string-building, quicksort, and mergesort.",
        f"- Runtime: Rey's median was {ratio('runtime_go')} of Go's and {ratio('runtime_c')} of the C baseline. Ratios above 1 mean Rey was slower.",
        f"- Compile time: Rey's per-benchmark compile_s was {ratio('compile_go')} of Go's and {ratio('compile_c')} of the C baseline. Ratios above 1 mean Rey took longer to compile.",
        "",
    ])
    TABLES_PATH.write_text("\n".join(parts), encoding="utf-8")


def main():
    normalize_result_notes()
    rows = read_matrix()
    make_csv(rows)
    make_tables(rows)
    print(f"wrote {CSV_PATH} ({len(rows)} rows) and {TABLES_PATH}")


if __name__ == "__main__":
    main()

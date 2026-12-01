#!/usr/bin/env python3
"""Regenerate Wave 14 result tables and optional charts from contract JSON."""
from __future__ import annotations

import csv
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "benchmarks/results/v0.4.0"


def fmt(value):
    return f"{float(value):.6f}" if isinstance(value, (int, float)) else "n/a"


def read_group(group: Path):
    records=[]
    for path in sorted(group.glob("*.json")):
        try:
            row=json.loads(path.read_text(encoding="utf-8"))
        except (OSError,json.JSONDecodeError):
            continue
        if isinstance(row,dict) and "bench" in row and "lang" in row:
            records.append((path,row))
    return records


def render_group(group: Path):
    records=read_group(group)
    if not records:return None
    title=group.name.replace("-"," ").title()
    lines=[f"# {title} benchmark results","", "| Benchmark | Language | Compiler | Status | Median (s) | Min (s) | σ (s) | Peak RSS (KiB) | Binary (bytes) | Compile (s) | Checksum |","|---|---|---|---|---:|---:|---:|---:|---:|---:|---|"]
    csvpath=group/"results.csv"
    fields=["bench","lang","compiler","compiler_sha256","cores","status","runs","median_s","min_s","stddev_s","peak_rss_kib","binary_bytes","compile_s","checksum_ok","checksum","notes"]
    with csvpath.open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for path,row in sorted(records,key=lambda item:(str(item[1].get("bench")),str(item[1].get("lang")),str(item[1].get("compiler")))):
            vals={k:row.get(k) for k in fields};writer.writerow(vals)
            clean=lambda x:str(x if x is not None else "n/a").replace("|","\\|").replace("\n"," ")
            lines.append("| {bench} | {lang} | {compiler} | {status} | {median} | {minimum} | {sd} | {rss} | {binary} | {compile} | {checksum} |".format(
                bench=clean(row.get("bench")),lang=clean(row.get("lang")),compiler=clean(row.get("compiler")),status=clean(row.get("status","unknown")),
                median=fmt(row.get("median_s")),minimum=fmt(row.get("min_s")),sd=fmt(row.get("stddev_s")),rss=clean(row.get("peak_rss_kib")),
                binary=clean(row.get("binary_bytes")),compile=fmt(row.get("compile_s")),checksum=clean(row.get("checksum_ok"))))
    table=group/"TABLE.md";table.write_text("\n".join(lines)+"\n",encoding="utf-8")
    return records


def chart_group(group: Path, records):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    benches=sorted({str(row.get("bench")) for _,row in records})
    langs=sorted({str(row.get("lang")) for _,row in records})
    if not benches or not langs:return False
    width=.8/max(1,len(langs));x=list(range(len(benches)))
    fig,ax=plt.subplots(figsize=(max(12,len(benches)*.9),6))
    for j,lang in enumerate(langs):
        vals=[]
        for bench in benches:
            candidates=[row.get("median_s") for _,row in records if row.get("bench")==bench and row.get("lang")==lang and row.get("status")=="ok"]
            vals.append(min((float(v) for v in candidates if isinstance(v,(float,int))),default=0.0))
        ax.bar([i+(j-(len(langs)-1)/2)*width for i in x],vals,width,label=lang)
    ax.set_xticks(x,benches,rotation=40,ha="right");ax.set_ylabel("Median seconds");ax.set_title(f"{group.name}: fastest successful compiler per language")
    ax.legend(ncol=min(5,len(langs)),fontsize=8);fig.tight_layout();fig.savefig(group/"median_by_benchmark.png",dpi=150);plt.close(fig)
    return True


def main():
    groups=[]
    for group in sorted(p for p in RESULTS.iterdir() if p.is_dir()):
        records=render_group(group)
        if records:
            groups.append((group,records))
            chart_group(group,records)
    lines=["# Rey v0.4.0 benchmark tables","","Generated from JSON records under this directory.",""]
    for group,records in groups:
        lines.append(f"- [{group.name}](./{group.name}/TABLE.md) — {len(records)} recorded compiler/workload cells.")
    (RESULTS/"TABLES.md").write_text("\n".join(lines)+"\n",encoding="utf-8")


if __name__=="__main__":main()

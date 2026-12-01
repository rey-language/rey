#!/usr/bin/env python3
"""Measure the recursive Fibonacci fixture on Bend CPU and generated-C backends."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "benchmarks/results/v0.4.0/classic"
BUILD = ROOT / "build/v04/classic"
SOURCE = HERE / "fixtures/bend/fib-recursive.bend"
BEND = Path("/home/ubuntu/rey/bench-bend/bend-home/bin/bend")
PATTERN = re.compile(r"checksum=(-?\d+) processed=(\d+)")


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()


def rss(stderr):
    m=re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)",stderr)
    return int(m.group(1)) if m else None


def execute(label, version, compiler_hash, binary, launch, cores, runs, warmups, compile_s, binary_bytes, backend_hash=None):
    expected="checksum=9227465 processed=35"
    times=[]; rsses=[]; errors=[]
    for i in range(warmups+runs):
        command=["taskset","-c",cores,"/usr/bin/time","-v","--",*launch]
        start=time.perf_counter()
        try:
            proc=subprocess.run(command,capture_output=True,text=True,timeout=3600)
        except (OSError,subprocess.TimeoutExpired) as exc:
            errors.append({"error":str(exc)});continue
        wall=time.perf_counter()-start
        peak=rss(proc.stderr)
        if proc.returncode!=0 or proc.stdout.strip()!=expected or peak is None:
            errors.append({"returncode":proc.returncode,"stdout":proc.stdout,"stderr":proc.stderr[-2000:]});continue
        rsses.append(peak)
        if i>=warmups:times.append(wall)
    ok=len(times)==runs and not errors
    record={"bench":"fib-recursive","lang":"bend","compiler":version,"compiler_sha256":compiler_hash,"cores":cores,"runs":times,"median_s":statistics.median(times) if times else None,"min_s":min(times) if times else None,"stddev_s":statistics.pstdev(times) if times else None,"peak_rss_kib":max(rsses) if rsses else None,"binary_bytes":binary_bytes,"compile_s":compile_s,"checksum_ok":ok,"status":"ok" if ok else "run_failed","checksum":expected,"backend_compiler_sha256":backend_hash,"notes":f"{label}; {warmups} warmups; taskset -c {cores}; /usr/bin/time -v RSS."}
    if errors:record["errors"]=errors
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/f"fib-recursive--{label}.json").write_text(json.dumps(record,indent=2)+"\n")
    print(f"{label}: {record['status']} median={record['median_s']}",flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cores",default="0-5");p.add_argument("--runs",type=int,default=5);p.add_argument("--warmups",type=int,default=1)
    args=p.parse_args()
    if args.runs<5 or args.warmups<1:raise SystemExit("runs must be >=5 and warmups >=1")
    if not BEND.is_file():raise SystemExit(f"Bend executable missing: {BEND}")
    BUILD.mkdir(parents=True,exist_ok=True)
    version=subprocess.run([str(BEND),"version"],capture_output=True,text=True,check=True).stdout.strip()
    bend_hash=sha(BEND)
    native=BUILD/"bend-fib-cpu"
    start=time.perf_counter();built=subprocess.run([str(BEND),str(SOURCE),"-o",str(native)],capture_output=True,text=True);native_compile=time.perf_counter()-start
    if built.returncode==0 and native.is_file():
        execute("bend-cpu",version,bend_hash,native,[str(native),"+RTS","--threads","1","--gpu","off"],args.cores,args.runs,args.warmups,native_compile,native.stat().st_size)
    else:
        print(f"bend-cpu build failed: {built.stderr[-2000:]}",flush=True)
    generated=BUILD/"bend-fib.c"
    start=time.perf_counter();emitted=subprocess.run([str(BEND),str(SOURCE),"-o",str(generated)],capture_output=True,text=True);emit_s=time.perf_counter()-start
    # Bend's emitted C uses Clang's musttail attribute, so prefer Clang when
    # both compilers are installed; GCC commonly rejects that generated code.
    cc=shutil.which("clang") or shutil.which("gcc")
    if emitted.returncode!=0 or not generated.is_file() or not cc:
        print(f"bend-c-backend unavailable: {emitted.stderr[-2000:]}",flush=True);return
    cc_path=Path(cc).resolve();binary=BUILD/"bend-fib-c"
    start=time.perf_counter();compiled=subprocess.run([cc,"-O2",str(generated),"-lm","-o",str(binary)],capture_output=True,text=True);compile_s=emit_s+time.perf_counter()-start
    if compiled.returncode!=0 or not binary.is_file():
        print(f"bend-c compile failed: {compiled.stderr[-2000:]}",flush=True);return
    execute("bend-c-backend",f"{version}; {cc_path}",bend_hash,binary,[str(binary)],args.cores,args.runs,args.warmups,compile_s,binary.stat().st_size,sha(cc_path))


if __name__=="__main__":main()

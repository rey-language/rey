#!/usr/bin/env python3
import os
import re
import subprocess
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 4:
        raise SystemExit("usage: verify.py TARGET ARM64_IMAGE ABI_IMAGE")
    target, image_arg, abi_image_arg = sys.argv[1:]
    if target not in ("darwin-arm64", "linux-arm64"):
        raise SystemExit("unsupported target: " + target)
    objdump = os.environ.get("LLVM_OBJDUMP", "llvm-objdump")
    def disassemble(path):
        command = [objdump, "-d"]
        if target == "linux-arm64":
            # The minimal ELF writer has no section table; its sole executable
            # PT_LOAD starts with the ELF/program headers before code at 0x401000.
            command.extend(["--start-address=0x401000"])
        command.append(path)
        result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise SystemExit(target + " image disassembly failed: " + result.stderr.strip())
        assembly = result.stdout.lower()
        if "<unknown>" in assembly:
            raise SystemExit(target + " image contains undecodable instructions: " + path)
        return assembly

    assembly = disassemble(image_arg)
    abi_assembly = disassemble(abi_image_arg)
    requirements = {
        "double loads": r"\bldr\s+d[0-7]\b",
        "double stores": r"\bstr\s+d[0-7]\b",
        "FP register moves": r"\bfmov\b",
        "double add": r"\bfadd\b",
        "double subtract": r"\bfsub\b",
        "double multiply": r"\bfmul\b",
        "double divide": r"\bfdiv\b",
        "double square root": r"\bfsqrt\b",
        "IEEE comparison": r"\bfcmp\b",
        "signed integer to double conversion": r"\bscvtf\b",
        "double to signed integer conversion": r"\bfcvtzs\b",
        "AAPCS64 direct calls": r"\bbl\b",
    }
    missing = [name for name, pattern in requirements.items() if not re.search(pattern, assembly)]
    missing.extend(f"AAPCS64 FP argument register d{register}" for register in range(8) if f"d{register}" not in assembly)
    if re.search(r"\bd(?:[89]|1[0-5])\b", assembly):
        missing.append("callee-saved d8-d15 register preservation (unexpected register use)")
    if "d0" not in abi_assembly or not re.search(r"\b(ldr|str)\s+d0\b", abi_assembly):
        missing.append("scalar f64 argument/return in d0")
    if missing:
        raise SystemExit(target + " f64 assembly is missing: " + ", ".join(missing))
    print("PASS " + target + " f64 assembly: scalar operations, conversions, calls, and FP register ABI")


if __name__ == "__main__":
    main()

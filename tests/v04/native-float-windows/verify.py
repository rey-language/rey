#!/usr/bin/env python3
import os
import re
import subprocess
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: verify.py WINDOWS_IMAGE ABI_IMAGE")
    image, abi_image = map(Path, sys.argv[1:])
    objdump = os.environ.get("LLVM_OBJDUMP", "llvm-objdump")
    def disassemble(path):
        result = subprocess.run([objdump, "-d", str(path)], capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise SystemExit("Windows image disassembly failed: " + result.stderr.strip())
        assembly = result.stdout.lower()
        if "<unknown>" in assembly:
            raise SystemExit("Windows image contains undecodable instructions: " + str(path))
        return assembly

    assembly = disassemble(image)
    abi_assembly = disassemble(abi_image)
    imports = subprocess.run([objdump, "-p", str(image)], capture_output=True, text=True, timeout=60)
    if imports.returncode:
        raise SystemExit("Windows image import inspection failed: " + imports.stderr.strip())
    import_text = imports.stdout.lower()
    requirements = {
        "scalar double load/store": r"\bmovsd\b",
        "binary double arithmetic": r"\b(addsd|subsd|mulsd|divsd)\b",
        "double square root": r"\bsqrtsd\b",
        "signed integer to double conversion": r"\bcvtsi2sdq?\b",
        "checked double to signed integer conversion": r"\bcvttsd2siq?\b",
        "IEEE double comparison": r"\b(ucomisd|comisd)\b",
        "XMM argument registers": r"xmm[0-3]",
        "Windows shadow-space stack adjustment": r"subq?\s+\$?(0x28|40).*%?rsp|sub\s+rsp,\s*(0x28|40)",
    }
    missing = [name for name, pattern in requirements.items() if not re.search(pattern, assembly)]
    missing.extend(f"XMM{register} argument slot" for register in range(4) if f"xmm{register}" not in assembly)
    missing.extend(f"XMM{register} positional float slot" for register in range(4) if f"xmm{register}" not in abi_assembly)
    if re.search(r"\bxmm(?:[6-9]|1[0-5])\b", assembly):
        missing.append("callee-saved XMM register preservation (unexpected XMM6-XMM15 use)")
    if re.search(r"\bsyscall\b", assembly):
        missing.append("unsupported direct syscall in Windows image")
    if "virtualalloc" not in import_text:
        missing.append("VirtualAlloc import for the managed global slab")
    if "xmm0" not in abi_assembly or not re.search(r"\bmovsd\b.*xmm0|xmm0.*\bmovsd\b", abi_assembly):
        missing.append("scalar f64 argument/return in XMM0")
    if missing:
        raise SystemExit("Windows f64 assembly is missing: " + ", ".join(missing))
    print("PASS win-x64 f64 assembly: movsd, arithmetic, conversions, comparisons, XMM ABI, shadow space")


if __name__ == "__main__":
    main()

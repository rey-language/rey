#!/usr/bin/env python3
"""Classic benchmark reference implementations with stable checksums."""
import json
import math
import sys


def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


def nbody(steps):
    # Three equal-mass bodies in a symmetric orbit; fixed time step.
    p = [[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
    v = [[0.0, -0.15, 0.0], [0.0, 0.15, 0.0], [0.0, 0.0, 0.0]]
    masses = [1.0, 1.0, 1.0]
    for _ in range(steps):
        for i in range(3):
            for j in range(i + 1, 3):
                dx = p[j][0] - p[i][0]
                dy = p[j][1] - p[i][1]
                dz = p[j][2] - p[i][2]
                d2 = dx * dx + dy * dy + dz * dz
                scale = 0.001 / (d2 * math.sqrt(d2))
                for k, d in enumerate((dx, dy, dz)):
                    v[i][k] += d * scale * masses[j]
                    v[j][k] -= d * scale * masses[i]
        for i in range(3):
            for k in range(3):
                p[i][k] += v[i][k]
    energy = 0.0
    for i in range(3):
        energy += 0.5 * masses[i] * sum(x * x for x in v[i])
        for j in range(i + 1, 3):
            dx = p[j][0] - p[i][0]
            dy = p[j][1] - p[i][1]
            dz = p[j][2] - p[i][2]
            energy -= masses[i] * masses[j] / math.sqrt(dx * dx + dy * dy + dz * dz)
    return round(energy * 1_000_000_000)


def spectral_norm(n):
    def a(i, j):
        ij = i + j
        return 1.0 / (ij * (ij + 1) // 2 + i + 1)

    u = [1.0] * n
    for _ in range(10):
        v = [sum(a(i, j) * u[j] for j in range(n)) for i in range(n)]
        u = [sum(a(j, i) * v[j] for j in range(n)) for i in range(n)]
    vv = sum(x * x for x in v)
    uu = sum(x * x for x in u)
    return round(math.sqrt(vv / uu) * 1_000_000_000_000)


def mandelbrot(n):
    inside = 0
    for y in range(n):
        ci = (2.0 * y / n) - 1.0
        for x in range(n):
            cr = (2.5 * x / n) - 2.0
            zr = zi = 0.0
            it = 0
            while zr * zr + zi * zi <= 4.0 and it < 50:
                zr, zi = zr * zr - zi * zi + cr, 2.0 * zr * zi + ci
                it += 1
            inside += it == 50
    return inside


def binary_trees(depth):
    def make(d):
        if d == 0:
            return None
        return (make(d - 1), make(d - 1))

    def check(t):
        return 1 if t is None else 1 + check(t[0]) + check(t[1])

    total = 0
    for d in range(4, depth + 1, 2):
        iterations = 1 << (depth - d + 4)
        total += iterations * check(make(d))
    return total


def fannkuch(n):
    count = [0] * n
    perm = list(range(n))
    max_flips = 0
    checksum = 0
    sign = 1
    r = n
    while True:
        while r != 1:
            count[r - 1] = r
            r -= 1
        if perm[0] != 0:
            work = perm[:]
            flips = 0
            while work[0] != 0:
                k = work[0]
                work[: k + 1] = reversed(work[: k + 1])
                flips += 1
            max_flips = max(max_flips, flips)
            checksum += sign * flips
        while True:
            if r == n:
                return checksum, max_flips
            first = perm[0]
            for i in range(r):
                perm[i] = perm[i + 1]
            perm[r] = first
            count[r] -= 1
            if count[r] > 0:
                break
            r += 1
        sign = -sign


def fasta(n):
    alphabet = b"ACGT"
    state = 1
    h = 1469598103934665603
    for _ in range(n):
        state = (state * 48271) % 2147483647
        h = ((h ^ alphabet[state & 3]) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def knucleotide(n):
    table = {}
    code = 0
    mask = (1 << 10) - 1
    state = 1
    for i in range(n):
        state = (state * 48271) % 2147483647
        code = ((code << 2) | (state & 3)) & mask
        if i >= 4:
            table[code] = table.get(code, 0) + 1
    return sum((k + 1) * v for k, v in table.items())


def matmul(n):
    a = [[((i * 17 + k * 13) % 101) / 101.0 for k in range(n)] for i in range(n)]
    b = [[((k * 7 + j * 19) % 103) / 103.0 for j in range(n)] for k in range(n)]
    total = 0.0
    for i in range(n):
        for j in range(n):
            s = 0.0
            for k in range(n):
                s += a[i][k] * b[k][j]
            total += s * (1 + (i * n + j) % 17)
    return round(total * 1_000_000)


def sieve(n):
    prime = bytearray(b"\x01") * (n + 1)
    prime[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(n) + 1):
        if prime[p]:
            prime[p * p : n + 1 : p] = b"\x00" * (((n - p * p) // p) + 1)
    count = 0
    total = 0
    for i, yes in enumerate(prime):
        if yes:
            count += 1
            total += i
    return (count << 32) | total


def make_values(n):
    state = 1
    out = []
    for _ in range(n):
        state = (state * 48271) % 2147483647
        out.append(state)
    return out


def quicksort(n):
    a = make_values(n)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        while lo < hi:
            pivot = a[(lo + hi) // 2]
            i, j = lo, hi
            while i <= j:
                while a[i] < pivot:
                    i += 1
                while a[j] > pivot:
                    j -= 1
                if i <= j:
                    a[i], a[j] = a[j], a[i]
                    i += 1
                    j -= 1
            if j - lo < hi - i:
                if i < hi:
                    stack.append((i, hi))
                hi = j
            else:
                if lo < j:
                    stack.append((lo, j))
                lo = i
    return ((sum(a) << 32) | (a[-1] ^ a[0])) & 0xFFFFFFFFFFFFFFFF


def mergesort(n):
    a = make_values(n)
    tmp = [0] * n
    width = 1
    while width < n:
        for lo in range(0, n, width * 2):
            mid = min(lo + width, n)
            hi = min(lo + width * 2, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                if a[i] <= a[j]:
                    tmp[k] = a[i]; i += 1
                else:
                    tmp[k] = a[j]; j += 1
                k += 1
            while i < mid:
                tmp[k] = a[i]; i += 1; k += 1
            while j < hi:
                tmp[k] = a[j]; j += 1; k += 1
        a, tmp = tmp, a
        width *= 2
    return ((sum(a) << 32) | (a[-1] ^ a[0])) & 0xFFFFFFFFFFFFFFFF


def string_build(n):
    pieces = []
    for i in range(n):
        pieces.append(chr(32 + (i * 17 + 11) % 95))
    h = 1469598103934665603
    for ch in "".join(pieces).encode():
        h = ((h ^ ch) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def json_parse(n):
    text = '{"id":12345,"score":678,"active":true,"name":"rey"}'
    total = 0
    for _ in range(n):
        row = json.loads(text)
        total += row["id"] + row["score"] + row["active"] + len(row["name"])
    return total


BENCHES = {
    "fib-recursive": (35, lambda n: fib(n)),
    "n-body": (1000, lambda n: nbody(n)),
    "spectral-norm": (100, lambda n: spectral_norm(n)),
    "mandelbrot": (250, lambda n: mandelbrot(n)),
    "binary-trees": (15, lambda n: binary_trees(n)),
    "fannkuch-redux": (8, lambda n: (lambda x: (x[0] ^ (x[1] << 32)) & 0xFFFFFFFFFFFFFFFF)(fannkuch(n))),
    "fasta": (200_000, lambda n: fasta(n)),
    "k-nucleotide": (200_000, lambda n: knucleotide(n)),
    "float-matmul": (96, lambda n: matmul(n)),
    "sieve": (2_000_000, lambda n: sieve(n)),
    "quicksort-10m": (10_000_000, lambda n: quicksort(n)),
    "mergesort-10m": (10_000_000, lambda n: mergesort(n)),
    "string-building": (500_000, lambda n: string_build(n)),
    "json-ish-parse": (100_000, lambda n: json_parse(n)),
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in BENCHES:
        raise SystemExit("usage: driver.py BENCH")
    name = sys.argv[1]
    size, fn = BENCHES[name]
    result = fn(size)
    if isinstance(result, tuple):
        result = result[0] ^ (result[1] << 32)
    print(f"checksum={result} processed={size}")


if __name__ == "__main__":
    main()

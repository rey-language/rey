#!/usr/bin/env python3
import sys
from pathlib import Path

MASK = (1 << 64) - 1
MASK32 = (1 << 32) - 1
FNV_OFFSET = 2166136261
FNV_PRIME = 16777619

def fnv(data):
    h = FNV_OFFSET
    for b in data:
        h = ((h ^ b) * FNV_PRIME) & MASK32
    return h

def ack(m, n):
    if m == 0: return n + 1
    if n == 0: return ack(m - 1, 1)
    return ack(m - 1, ack(m, n - 1))

def collatz(_):
    best_n = best_len = 0
    for start in range(1, 20001):
        n, length = start, 1
        while n != 1:
            n = n // 2 if n % 2 == 0 else 3 * n + 1
            length += 1
        if length > best_len:
            best_n, best_len = start, length
    return best_n * 1000 + best_len

def tak(x, y, z):
    if y >= x: return z
    return tak(tak(x-1,y,z), tak(y-1,z,x), tak(z-1,x,y))

def hofq(_):
    n = 20000
    q = [0] * (n + 1)
    q[1] = q[2] = 1
    for i in range(3, n + 1):
        q[i] = q[i - q[i-1]] + q[i - q[i-2]]
    return q[n] * 1000000 + sum(q[n-99:n+1])

def brainfuck(path):
    source = Path(path).read_bytes()
    raw = bytearray(c for c in source if c in b'><+-.,[]')
    code = []
    i = 0
    while i < len(raw):
        c = raw[i]
        if c in b"><+-":
            j = i + 1
            while j < len(raw) and raw[j] == c: j += 1
            code.append((c, j-i))
            i = j
        else:
            code.append((c, 1))
            i += 1
    jumps = [0] * len(code)
    stack = []
    for i, (c, _) in enumerate(code):
        if c == ord('['): stack.append(i)
        elif c == ord(']'):
            j = stack.pop(); jumps[i] = j; jumps[j] = i
    affine = {}
    for start, (c, _) in enumerate(code):
        if c != ord('['): continue
        end = jumps[start]
        pos = delta0 = 0
        deltas = {}
        valid = True
        for op, count in code[start+1:end]:
            if op == ord('>'): pos += count
            elif op == ord('<'): pos -= count
            elif op == ord('+'): deltas[pos] = deltas.get(pos, 0) + count
            elif op == ord('-'): deltas[pos] = deltas.get(pos, 0) - count
            else: valid = False; break
        delta0 = deltas.get(0, 0)
        if valid and pos == 0 and delta0 in (-1, 1):
            affine[start] = (end, delta0, [(offset, change) for offset, change in deltas.items() if offset != 0])
    tape = bytearray(30000)
    ptr = ip = 0
    out = bytearray()
    while ip < len(code):
        c, count = code[ip]
        if c == 62: ptr = (ptr + count) % len(tape)
        elif c == 60: ptr = (ptr - count) % len(tape)
        elif c == 43: tape[ptr] = (tape[ptr] + count) & 255
        elif c == 45: tape[ptr] = (tape[ptr] - count) & 255
        elif c == 46: out.append(tape[ptr])
        elif c == 44: tape[ptr] = 0
        elif c == 91:
            if tape[ptr] == 0: ip = jumps[ip]
            elif ip in affine:
                end, delta0, changes = affine[ip]
                iterations = tape[ptr] if delta0 == -1 else (-tape[ptr]) & 255
                for offset, change in changes:
                    at = (ptr + offset) % len(tape)
                    tape[at] = (tape[at] + iterations * change) & 255
                tape[ptr] = 0
                ip = end
        elif c == 93 and tape[ptr] != 0: ip = jumps[ip]
        ip += 1
    return fnv(out) ^ len(out), out, bytes(raw)

def life(_):
    w = h = 64
    seed = 0xC0FFEE
    a = bytearray(w*h)
    for i in range(len(a)):
        seed = (seed * 1103515245 + 12345) % 2147483648
        a[i] = (seed // 65536) % 2
    b = bytearray(w*h)
    for _ in range(64):
        for y in range(h):
            ym, yp = (y-1) % h, (y+1) % h
            for x in range(w):
                xm, xp = (x-1) % w, (x+1) % w
                i = y*w+x
                n = (a[ym*w+xm] + a[ym*w+x] + a[ym*w+xp] + a[y*w+xm] + a[y*w+xp] + a[yp*w+xm] + a[yp*w+x] + a[yp*w+xp])
                b[i] = 1 if n == 3 or (a[i] and n == 2) else 0
        a, b = b, a
    return sum((i+1)*v for i,v in enumerate(a))

def ant(_):
    w = h = 256
    cells = bytearray(w*h)
    x = y = w // 2
    direction = 0
    for _ in range(50000):
        i = y*w+x
        if cells[i] == 0:
            direction = (direction + 1) & 3
            cells[i] = 1
        else:
            direction = (direction + 3) & 3
            cells[i] = 0
        if direction == 0: y = (y-1) % h
        elif direction == 1: x = (x+1) % w
        elif direction == 2: y = (y+1) % h
        else: x = (x-1) % w
    return sum(cells)*100000 + y*w+x

def leibniz(_):
    s = 0.0
    for i in range(500000):
        s += (1.0 if i % 2 == 0 else -1.0) / (2*i+1)
    return int(4.0*s*1_000_000_000.0)

def forth(_):
    code = ("3 4 + DUP * DROP").split()
    stack = []
    checksum = 0
    for _ in range(20000):
        for op in code:
            if op.isdigit(): stack.append(int(op))
            elif op == "+": stack.append(stack.pop() + stack.pop())
            elif op == "*": stack.append(stack.pop() * stack.pop())
            elif op == "DUP": stack.append(stack[-1])
            elif op == "DROP": checksum += stack.pop()
    return checksum

def alloc(_):
    checksum = 0
    for base in range(0, 2000000, 10000):
        xs = [{"a": i, "b": i + 21930} for i in range(base, base+10000)]
        checksum += sum(x["a"] + x["b"] for x in xs)
        xs.clear()
    return checksum

def linked(_):
    head = None
    for i in range(100000): head = (i, head)
    checksum = 0
    while head is not None:
        v, head = head
        checksum += v * 131
    return checksum

def branch(_):
    x = 0x12345678
    total = 0
    for i in range(500000):
        x = (x * 1103515245 + 12345) % 2147483648
        if (x // 65536) % 2: total += i
        else: total -= i
    return total & 0x7FFFFFFF

def overflow(_):
    x = 4294967281
    for _ in range(1000000): x = (x * 1664525 + 1013904223) % 4294967296
    return x % 2147483648

def dispatch(_):
    table = {i: i * 17 + 3 for i in range(1024)}
    x = 0x9E3779B9
    total = 0
    for _ in range(200000):
        x = (x * 1664525 + 1013904223) % 4294967296
        total += table[(x // 4194304) % 1024]
    return total

def tail(n, acc=0):
    if n == 0: return acc
    return tail(n-1, acc+1)

def ackbench(_):
    return sum(ack(3, 8) for _ in range(100))

def takbench(_):
    return sum(tak(12, 6, 0) for _ in range(100))

def quine(_):
    out = brainfuck(Path(_) / "quine505.b")[1]
    source = brainfuck(Path(_) / "quine505.b")[2]
    return (fnv(out) ^ len(out)) if out == source else MASK

OPS = {
    "ackermann": ackbench,
    "collatz": collatz,
    "tak": takbench,
    "hofstadter_q": hofq,
    "brainfuck_mandel": lambda p: brainfuck(Path(p) / "mandel.b")[0],
    "game_of_life": life,
    "langtons_ant": ant,
    "leibniz_pi": leibniz,
    "forth_interpreter": forth,
    "allocation_storm": alloc,
    "linked_list_churn": linked,
    "branch_torture": branch,
    "integer_overflow": overflow,
    "quine_self_print": quine,
    "huge_dispatch": dispatch,
    "tail_call_loop": lambda p: tail(6000),
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in OPS:
        raise SystemExit("usage: quirky.py BENCH [FIXTURE_DIR]")
    name = sys.argv[1]
    fixture = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).resolve().parent.parent / "fixtures")
    sys.setrecursionlimit(10000)
    result = OPS[name](fixture)
    print(f"checksum={result}")

if __name__ == "__main__": main()

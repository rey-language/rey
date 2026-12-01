const std = @import("std");
const c = std.c;

fn alloc(comptime T: type, n: usize) []T {
    const p = c.malloc(n * @sizeOf(T)) orelse @panic("malloc failed");
    return @as([*]T, @ptrCast(@alignCast(p)))[0..n];
}
fn dealloc(p: anytype) void { c.free(p.ptr); }
fn rnd(x: f64) u64 { return @intFromFloat(@floor(x + 0.5)); }

fn fib(n: i32) u64 { return if (n < 2) @intCast(n) else fib(n - 1) + fib(n - 2); }

fn nbody(steps: i32) u64 {
    var p = [3][3]f64{ .{ -1, 0, 0 }, .{ 1, 0, 0 }, .{ 0, 0, 0 } };
    var v = [3][3]f64{ .{ 0, -0.15, 0 }, .{ 0, 0.15, 0 }, .{ 0, 0, 0 } };
    const m = [3]f64{ 1, 1, 1 };
    for (0..@intCast(steps)) |_| {
        for (0..3) |i| for (i + 1..3) |j| {
            var d: [3]f64 = undefined;
            var d2: f64 = 0;
            for (0..3) |k| { d[k] = p[j][k] - p[i][k]; d2 += d[k] * d[k]; }
            const scale = 0.001 / (d2 * @sqrt(d2));
            for (0..3) |k| { v[i][k] += d[k] * scale * m[j]; v[j][k] -= d[k] * scale * m[i]; }
        };
        for (0..3) |i| for (0..3) |k| { p[i][k] += v[i][k]; };
    }
    var e: f64 = 0;
    for (0..3) |i| {
        for (0..3) |k| e += 0.5 * m[i] * v[i][k] * v[i][k];
        for (i + 1..3) |j| {
            var d2: f64 = 0;
            for (0..3) |k| { const d = p[j][k] - p[i][k]; d2 += d * d; }
            e -= m[i] * m[j] / @sqrt(d2);
        }
    }
    return rnd(e * 1_000_000_000.0);
}

fn spectral(n: usize) u64 {
    const u = alloc(f64, n); defer dealloc(u);
    const v = alloc(f64, n); defer dealloc(v);
    for (u) |*x| x.* = 1;
    for (0..10) |_| {
        for (0..n) |i| {
            var s: f64 = 0;
            for (0..n) |j| { const q = i + j; s += (1.0 / @as(f64, @floatFromInt(q * (q + 1) / 2 + i + 1))) * u[j]; }
            v[i] = s;
        }
        for (0..n) |i| {
            var s: f64 = 0;
            for (0..n) |j| { const q = j + i; s += (1.0 / @as(f64, @floatFromInt(q * (q + 1) / 2 + j + 1))) * v[j]; }
            u[i] = s;
        }
    }
    var vv: f64 = 0; var uu: f64 = 0;
    for (0..n) |i| { vv += v[i] * v[i]; uu += u[i] * u[i]; }
    return rnd(@sqrt(vv / uu) * 1_000_000_000_000.0);
}

fn mandelbrot(n: usize) u64 {
    var inside: u64 = 0;
    for (0..n) |y| {
        const ci = 2.0 * @as(f64, @floatFromInt(y)) / @as(f64, @floatFromInt(n)) - 1.0;
        for (0..n) |x| {
            const cr = 2.5 * @as(f64, @floatFromInt(x)) / @as(f64, @floatFromInt(n)) - 2.0;
            var zr: f64 = 0; var zi: f64 = 0; var it: usize = 0;
            while (zr * zr + zi * zi <= 4.0 and it < 50) : (it += 1) { const nr = zr * zr - zi * zi + cr; zi = 2 * zr * zi + ci; zr = nr; }
            if (it == 50) inside += 1;
        }
    }
    return inside;
}

const Tree = struct { left: ?*Tree, right: ?*Tree };
fn treeMake(d: i32) ?*Tree {
    if (d == 0) return null;
    const t = alloc(Tree, 1); t[0] = .{ .left = treeMake(d - 1), .right = treeMake(d - 1) }; return &t[0];
}
fn treeCheck(t: ?*Tree) u64 { if (t) |x| return 1 + treeCheck(x.left) + treeCheck(x.right); return 1; }
fn treeFree(t: ?*Tree) void { if (t) |x| { treeFree(x.left); treeFree(x.right); c.free(x); } }
fn binaryTrees(depth: i32) u64 {
    var total: u64 = 0; var d: i32 = 4;
    while (d <= depth) : (d += 2) {
        const reps: u64 = @as(u64, 1) << @intCast(depth - d + 4);
        for (0..reps) |_| { const t = treeMake(d); total += treeCheck(t); treeFree(t); }
    }
    return total;
}

fn reverse(a: []i32, n: usize) void { var i: usize = 0; var j = n - 1; while (i < j) : ({ i += 1; j -= 1; }) { const t = a[i]; a[i] = a[j]; a[j] = t; } }
fn fannkuch(n: usize) u64 {
    const p = alloc(i32, n); defer dealloc(p);
    const q = alloc(i32, n); defer dealloc(q);
    const cnt = alloc(i32, n); defer dealloc(cnt);
    @memset(cnt, 0);
    for (0..n) |i| p[i] = @intCast(i);
    var sign: i64 = 1; var maxf: u64 = 0; var r = n; var sum: i64 = 0;
    while (true) {
        while (r != 1) { cnt[r - 1] = @intCast(r); r -= 1; }
        if (p[0] != 0) {
            @memcpy(q, p);
            var f: u64 = 0;
            while (q[0] != 0) { const k: usize = @intCast(q[0]); reverse(q, k + 1); f += 1; }
            if (f > maxf) maxf = f;
            sum += sign * @as(i64, @intCast(f));
        }
        while (true) {
            if (r == n) return (maxf << 32) ^ @as(u64, @bitCast(sum));
            const first = p[0]; for (0..r) |i| p[i] = p[i + 1]; p[r] = first;
            cnt[r] -= 1; if (cnt[r] > 0) break; r += 1;
        }
        sign = -sign;
    }
}

fn fasta(n: usize) u64 {
    const alphabet = "ACGT"; var state: u64 = 1; var h: u64 = 1469598103934665603;
    for (0..n) |_| { state = (state * 48271) % 2147483647; h = (h ^ alphabet[@intCast(state & 3)]) *% 1099511628211; }
    return h;
}
fn knucleotide(n: usize) u64 {
    const keys = alloc(u32, 4096); defer dealloc(keys); @memset(keys, 0);
    const vals = alloc(u32, 4096); defer dealloc(vals); @memset(vals, 0);
    const used = alloc(u8, 4096); defer dealloc(used); @memset(used, 0);
    var code: u32 = 0; var state: u64 = 1; var sum: u64 = 0;
    for (0..n) |i| {
        state = (state * 48271) % 2147483647; code = ((code << 2) | @as(u32, @intCast(state & 3))) & 1023;
        if (i >= 4) { var slot: usize = @intCast((code *% 2654435761) & 4095); while (used[slot] != 0 and keys[slot] != code) slot = (slot + 1) & 4095; used[slot] = 1; keys[slot] = code; vals[slot] += 1; }
    }
    for (0..4096) |i| if (used[i] != 0) { sum += (@as(u64, keys[i]) + 1) * vals[i]; };
    return sum;
}

fn matmul(n: usize) u64 {
    const a = alloc(f64, n * n); defer dealloc(a); const b = alloc(f64, n * n); defer dealloc(b);
    for (0..n) |i| for (0..n) |k| { a[i*n+k] = @as(f64, @floatFromInt((i*17+k*13)%101)) / 101.0; };
    for (0..n) |k| for (0..n) |j| { b[k*n+j] = @as(f64, @floatFromInt((k*7+j*19)%103)) / 103.0; };
    var total: f64 = 0;
    for (0..n) |i| for (0..n) |j| { var s: f64 = 0; for (0..n) |k| s += a[i*n+k] * b[k*n+j]; total += s * @as(f64, @floatFromInt(1 + (i*n+j)%17)); };
    return rnd(total * 1_000_000.0);
}
fn sieve(n: usize) u64 {
    const p = alloc(u8, n + 1); defer dealloc(p); @memset(p, 1); p[0] = 0; p[1] = 0;
    var i: usize = 2; while (i * i <= n) : (i += 1) if (p[i] != 0) { var j = i * i; while (j <= n) : (j += i) p[j] = 0; };
    var count: u64 = 0; var sum: u64 = 0; for (2..n+1) |x| if (p[x] != 0) { count += 1; sum += x; };
    return (count << 32) | sum;
}
fn makeValues(n: usize) []i32 {
    const a = alloc(i32, n); var state: u64 = 1;
    for (0..n) |i| { state = (state * 48271) % 2147483647; a[i] = @intCast(state); }
    return a;
}
fn sortChecksum(a: []i32) u64 {
    var sum: u64 = 0;
    for (a, 0..) |x, i| { if (i > 0 and a[i-1] > x) @panic("sort verification failed"); sum += @intCast(x); }
    return (sum << 32) ^ (@as(u64, @intCast(a[0])) ^ @as(u64, @intCast(a[a.len-1])));
}
fn quicksort(n: usize) u64 {
    const a = makeValues(n); defer dealloc(a);
    const Range = struct { lo: isize, hi: isize };
    const stack = alloc(Range, 64); defer dealloc(stack); var top: usize = 1; stack[0] = .{ .lo = 0, .hi = @intCast(n-1) };
    while (top > 0) {
        top -= 1; var lo = stack[top].lo; var hi = stack[top].hi;
        while (lo < hi) {
            const pivot = a[@intCast(@divTrunc(lo + hi, 2))]; var i = lo; var j = hi;
            while (i <= j) { while (a[@intCast(i)] < pivot) i += 1; while (a[@intCast(j)] > pivot) j -= 1; if (i <= j) { const t = a[@intCast(i)]; a[@intCast(i)] = a[@intCast(j)]; a[@intCast(j)] = t; i += 1; j -= 1; } }
            if (j - lo < hi - i) { if (i < hi) { stack[top] = .{ .lo = i, .hi = hi }; top += 1; } hi = j; }
            else { if (lo < j) { stack[top] = .{ .lo = lo, .hi = j }; top += 1; } lo = i; }
        }
    }
    return sortChecksum(a);
}
fn mergesort(n: usize) u64 {
    var a = makeValues(n); defer dealloc(a); var tmp = alloc(i32, n); defer dealloc(tmp);
    var w: usize = 1;
    while (w < n) : (w *= 2) {
        var lo: usize = 0;
        while (lo < n) : (lo += 2*w) {
            const mid = @min(lo+w, n); const hi = @min(lo+2*w, n); var i = lo; var j = mid; var k = lo;
            while (i < mid and j < hi) { if (a[i] <= a[j]) { tmp[k] = a[i]; i += 1; } else { tmp[k] = a[j]; j += 1; } k += 1; }
            while (i < mid) { tmp[k] = a[i]; i += 1; k += 1; }
            while (j < hi) { tmp[k] = a[j]; j += 1; k += 1; }
        }
        const t = a; a = tmp; tmp = t;
    }
    return sortChecksum(a);
}
fn stringBuild(n: usize) u64 {
    const s = alloc(u8, n); defer dealloc(s); var h: u64 = 1469598103934665603;
    for (0..n) |i| s[i] = @intCast(32 + (i*17+11)%95);
    for (s) |x| h = (h ^ x) *% 1099511628211;
    return h;
}
fn jsonNumber(text: []const u8, needle: []const u8) u64 {
    const start = std.mem.indexOf(u8, text, needle).? + needle.len;
    var value: u64 = 0;
    var i = start;
    while (i < text.len and std.ascii.isDigit(text[i])) : (i += 1) value = value * 10 + (text[i] - '0');
    return value;
}
fn jsonParse(n: usize) u64 {
    const text = "{\"id\":12345,\"score\":678,\"active\":true,\"name\":\"rey\"}";
    var total: u64 = 0;
    for (0..n) |_| total += jsonNumber(text, "\"id\":") + jsonNumber(text, "\"score\":") + 1 + 3;
    return total;
}

pub fn main(init: std.process.Init.Minimal) void {
    var args = std.process.Args.Iterator.init(init.args);
    _ = args.next();
    const b = args.next() orelse return;
    var value: u64 = 0;
    var processed: c_int = 0;
    if (std.mem.eql(u8, b, "fib-recursive")) { value = fib(35); processed = 35; }
    else if (std.mem.eql(u8, b, "n-body")) { value = nbody(1000); processed = 1000; }
    else if (std.mem.eql(u8, b, "spectral-norm")) { value = spectral(100); processed = 100; }
    else if (std.mem.eql(u8, b, "mandelbrot")) { value = mandelbrot(250); processed = 250; }
    else if (std.mem.eql(u8, b, "binary-trees")) { value = binaryTrees(15); processed = 15; }
    else if (std.mem.eql(u8, b, "fannkuch-redux")) { value = fannkuch(8); processed = 8; }
    else if (std.mem.eql(u8, b, "fasta")) { value = fasta(200000); processed = 200000; }
    else if (std.mem.eql(u8, b, "k-nucleotide")) { value = knucleotide(200000); processed = 200000; }
    else if (std.mem.eql(u8, b, "float-matmul")) { value = matmul(96); processed = 96; }
    else if (std.mem.eql(u8, b, "sieve")) { value = sieve(2000000); processed = 2000000; }
    else if (std.mem.eql(u8, b, "quicksort-10m")) { value = quicksort(10000000); processed = 10000000; }
    else if (std.mem.eql(u8, b, "mergesort-10m")) { value = mergesort(10000000); processed = 10000000; }
    else if (std.mem.eql(u8, b, "string-building")) { value = stringBuild(500000); processed = 500000; }
    else if (std.mem.eql(u8, b, "json-ish-parse")) { value = jsonParse(100000); processed = 100000; }
    else return;
    _ = c.printf("checksum=%llu processed=%d\n", @as(c_ulonglong, @intCast(value)), processed);
}

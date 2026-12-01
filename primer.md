# Rey v0.4.0 primer

This is the current contributor and user handoff for the v0.4.0 release. The Linux x86-64 package, syntax reference, release notes, benchmark report, and validation scope are linked below.

## Release at a glance

- Rey's compiler is written in Rey and emits Linux x86-64 ELF executables directly. Compiling a Rey program does not invoke LLVM, Clang, or an external linker.
- Managed allocation uses compiler-inferred regions and promotion. Region end releases storage that remains owned by that region; ordinary source has no manual region or pointer syntax.
- Linux x86-64 is the released package target. Other targets have source implementation work, but v0.4.0 does not ship qualified binaries for them.
- The binary in `release/v0.4.0/rey` is the existing Wave 14 S2 image, SHA-256 `35b411330c4c92b7cca7fbb0fc20ca995e8d1837dc76d33aeee5748f2577e122`. The adjacent tarball packages that same executable.

## Read next

- [README](README.md) — install and build a program.
- [SPEC.md](SPEC.md) — language-level contract.
- [syntax.md](syntax.md) — syntax, API, and compact grammar.
- [Architecture](ARCHITECTURE.md) — compiler stages and runtime.
- [Linux x86-64 surface](docs/V0.4-LINUX-X64-SURFACE.md) — implemented anchors and gaps.
- [Release notes](releases/v0.4.0.md) — highlights, benchmark summary, limits, checksums, and v0.4.1 plans.
- [Benchmarks](benchmarks/results/v0.4.0/README.md) — single-core method and full data.

## Build a program

```sh
rey build examples/basic/hello.rey -o /tmp/hello --target linux-x64 --regions --managed
/tmp/hello
```

A source file uses `.rey`. Simple statements end with semicolons; blocks do not. `main` is optional, but if present it has no parameters and returns `void`.

```rey
func twice(value: int): int {
    return value * 2;
}

const addOne = (value: int) => value + 1;

struct Point {
    pub x: int,
    pub y: int,
}

enum State { Idle, Ready(string) }

func main(): void {
    var point = Point { x: twice(2), y: 3 };
    match State::Ready("go") {
        State::Ready(message) => println("{message}: {point.x}"),
        _ => println("idle"),
    }
}
```

The language includes variables and constants, typed functions and expression lambdas, structs and methods, enums, `match`, `if`, `while`, `loop`, `for`, vectors, dictionaries, tuples, interpolation, imports, `Option`, and `Result`. Exact limits and every syntax form are in `syntax.md`.

## Backend and memory model

The Linux x86-64 compiler lowers checked source through typed IR, links managed runtime hooks, performs region and lifetime analysis, emits x86-64 instructions, and writes an ELF image. The runtime source is embedded in the compiler. No system linker is needed for a Rey build.

Compiler analysis assigns values to program, invocation, and iteration lifetimes where it can prove their use. It promotes values that outlive a shorter region. Uncertain escapes are retained conservatively, which can increase memory use. The release path is not a tracing collector or reference-counted heap.

## Performance and current limits

The 14 single-core classic benchmarks show a runtime geometric-mean ratio of 43.27x Go and 67.70x C, with higher ratios meaning Rey took longer. Rey uses less peak memory than both Go and C in 9 of 14 cases. The median recorded Rey compile time is 62.85 seconds per program.

Memory grows sharply on `binary-trees`, `sieve`, `quicksort-10m`, `mergesort-10m`, and `string-building`. Sorting and large-array workloads are also slow. The detailed method, tables, and raw measurements are in `benchmarks/results/v0.4.0/`.

## v0.4.1 priorities

The next release is planned to reduce compiler time, free regions more promptly in long loops and recursion, improve sorting and large arrays, improve strings and parsing, and reduce dispatch costs. These are goals, not v0.4.0 capabilities.

## Historical engineering records

Older v0.3, LLVM, C-runtime, and bootstrap documents in `docs/` are retained as historical records. Use `docs/README.md` to distinguish current release documentation from archived implementation notes.

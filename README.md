<p align="center">
  <picture>
    <source srcset="assets/rey-logo.svg" type="image/svg+xml">
    <img src="assets/rey-logo.png" width="112" alt="Rey logo" />
  </picture>
</p>

<h1 align="center">Rey</h1>

<p align="center">A statically typed language with concise syntax and a self-hosted native compiler.</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <a href="releases/v0.4.0.md"><img alt="Release v0.4.0" src="https://img.shields.io/badge/release-v0.4.0-blue"></a>
  <img alt="Linux x86-64 package" src="https://img.shields.io/badge/platform-Linux%20x86--64-informational">
</p>

Rey v0.4.0 ships a compiler written in Rey for Linux x86-64. The compiler emits native ELF executables directly and uses compiler-inferred regions for managed values; building a Rey program does not invoke LLVM, Clang, or an external linker.

## Install and run

Download the [Linux x86-64 archive](release/v0.4.0/rey-v0.4.0-linux-x64.tar.gz) and its [SHA-256 checksum](release/v0.4.0/rey-v0.4.0-linux-x64.tar.gz.sha256) from the v0.4.0 tag:

```sh
curl -fL -o rey-v0.4.0-linux-x64.tar.gz https://raw.githubusercontent.com/rey-language/rey/v0.4.0/release/v0.4.0/rey-v0.4.0-linux-x64.tar.gz
curl -fL -o rey-v0.4.0-linux-x64.tar.gz.sha256 https://raw.githubusercontent.com/rey-language/rey/v0.4.0/release/v0.4.0/rey-v0.4.0-linux-x64.tar.gz.sha256
sha256sum -c rey-v0.4.0-linux-x64.tar.gz.sha256
tar -xzf rey-v0.4.0-linux-x64.tar.gz
cd rey-v0.4.0-linux-x64
sha256sum -c SHA256SUMS
mkdir -p "$HOME/.local/bin"
install -m 0755 rey "$HOME/.local/bin/rey"
```

Create `hello.rey`:

```rey
func main(): void {
    println("Hello, Rey!");
}
```

Build and run it:

```sh
rey build hello.rey -o hello --target linux-x64 --regions --managed
./hello
```

The released package covers Linux x86-64. Other target names and source work in the repository do not imply downloadable or fully qualified packages for those platforms.

## Language at a glance

Typed functions, vectors, loops, and interpolation:

```rey
func sum(values: Vec<int>): int {
    var total = 0;
    for value in values {
        total += value;
    }
    return total;
}

func main(): void {
    var numbers: Vec<int> = [2, 4, 6];
    println("sum = {sum(numbers)}");
}
```

Enums and pattern matching:

```rey
enum State {
    Ready,
    Waiting,
}

func status(state: State): string {
    match state {
        State::Ready => { return "ready"; },
        State::Waiting => { return "waiting"; },
    }
}
```

Structs use named fields and typed field access:

```rey
struct Point {
    pub x: int,
    pub y: int,
}

func main(): void {
    var point = Point { x: 3, y: 4 };
    println(point.x + point.y);
}
```

See [`SPEC.md`](SPEC.md) and [`syntax.md`](syntax.md) for the full language contract, syntax forms, APIs, and grammar.

## What is in v0.4.0

- **Direct native code generation.** The Linux x86-64 backend encodes machine instructions and writes ELF executables directly, without LLVM IR, Clang, or an external linker.
- **Region-based memory management.** The compiler infers allocation lifetimes and promotes references that escape shorter regions. Region end reclaims storage it still owns; the managed path does not use tracing collection or reference counting.
- **Typed language features.** The language includes functions and lambdas, structs, enums and matching, vectors, maps, tuples, imports, interpolation, `Option`, and `Result`.
- **A self-hosted compiler.** The release reuses the existing Wave 14 S2 compiler image; it was not rebuilt for packaging.

## Benchmarks

The single-core report covers 14 classic benchmarks against C, C++, Rust, Go, Zig, Node.js, and Python. Rey wins peak RAM against both C and Go in 9 of 14 workloads. Its runtime geometric mean is 43.27x Go and 67.70x the C baseline; median compile time is 62.85 seconds per program. Allocation-heavy cases use substantially more memory. See the [benchmark method and summary](benchmarks/results/v0.4.0/README.md) and [detailed tables](benchmarks/results/v0.4.0/FINAL-TABLES.md).

## Project status and documentation

- [v0.4.0 release notes](releases/v0.4.0.md) — language changes, installation, backend and memory model, benchmark results, checksums, limitations, and v0.4.1 plans.
- [Release readiness](docs/V0.4-RELEASE-READINESS.md) — shipped artifact, validation scope, and platform status.
- [Linux x86-64 coverage ledger](docs/V0.4-LINUX-X64-SURFACE.md) — current native coverage and named gaps.
- [Compiler architecture](ARCHITECTURE.md) and [contributor guide](CONTRIBUTING.md).
- [Changelog](CHANGELOG.md) and [roadmap](ROADMAP.md).

## Focused native example check

With a Linux x86-64 compiler available as `./rey`, compile and run the tracked examples with exact output checks:

```sh
sh tests/v04/linux-x64-spec/run.sh --compiler ./rey --source . --out /tmp/rey-examples --suite examples
```

Historical v0.3 and pre-release engineering records are indexed in [`docs/README.md`](docs/README.md).

## License

Rey is released under the [MIT License](LICENSE).

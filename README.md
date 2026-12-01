# Rey v0.4.0

<picture>
  <source srcset="assets/rey-logo.svg" type="image/svg+xml">
  <img src="assets/rey-logo.png" alt="Rey logo" width="128">
</picture>

PNG fallback: [assets/rey-logo.png](assets/rey-logo.png).

Rey is a statically typed compiled language. Version 0.4.0 ships a self-hosted compiler for Linux x86-64. The compiler is written in Rey and emits native ELF executables directly; building a Rey program does not require LLVM, Clang, or a system linker.

The release includes one qualified platform package: Linux x86-64. Other target names and implementation work in the repository do not imply downloadable or fully qualified packages for those platforms.

## Install

Download the [archive](release/v0.4.0/rey-v0.4.0-linux-x64.tar.gz) and its [checksum](release/v0.4.0/rey-v0.4.0-linux-x64.tar.gz.sha256) from the v0.4.0 tag:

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

Add `$HOME/.local/bin` to `PATH` if it is not already there.

## Build and run

```sh
cat > hello.rey <<'EOF_REY'
func main(): void {
    println("hello, rey!");
}
EOF_REY

rey build hello.rey -o hello --target linux-x64 --regions --managed
./hello
```

The compiler writes an executable image. Run that file directly; the CLI does not provide a source interpreter `run` command. `--regions` and `--managed` enable the managed Linux x86-64 path used by this release.

## Language

Rey includes typed variables and constants, functions and lambdas, structs and methods, enums, pattern matching, vectors, string-keyed maps, tuples, `Option` and `Result`, modules and imports, interpolation, and structured control flow.

```rey
const greeting = "Hello";

func twice(value: int): int {
    return value * 2;
}

struct Point {
    pub x: int,
    pub y: int,
}

enum Reply { Empty, Text(string) }

var point = Point { x: twice(2), y: 3 };
match Reply::Text("ready") {
    Reply::Text(message) => println("{greeting}, {message}: {point.x}"),
    _ => println("empty"),
}
```

See the [language specification](SPEC.md) and the [syntax and API reference](syntax.md) for lexical rules, types, declarations, statements, expressions, operators, patterns, imports, built-ins, and standard library exports.

## Runtime memory

Managed allocations use compiler-inferred regions. The compiler places values according to their lifetimes and promotes references that must outlive a shorter region. Ending a region releases storage it still owns. Rey v0.4.0 does not use tracing garbage collection or reference counting on this path, and it does not expose manual pointer or region controls in ordinary source code.

## Benchmarks

The single-core Wave 14 report covers 14 classic workloads and includes raw samples and checksum records. Rey is slower overall in this comparison: its runtime geometric mean is 43.27x Go and 67.70x the C baseline. It uses less peak RAM than both Go and C in 9 of 14 workloads, while allocation-heavy cases remain a significant limitation. See the [benchmark method and summary](benchmarks/results/v0.4.0/README.md) and [full tables](benchmarks/results/v0.4.0/FINAL-TABLES.md).

## Repository and docs

- [`syntax.md`](syntax.md) — complete syntax and API reference.
- [`ARCHITECTURE.md`](ARCHITECTURE.md) — native compiler pipeline and runtime.
- [`docs/V0.4-LINUX-X64-SURFACE.md`](docs/V0.4-LINUX-X64-SURFACE.md) — release target coverage and named gaps.
- [`docs/V0.4-RELEASE-READINESS.md`](docs/V0.4-RELEASE-READINESS.md) — current package and platform status.
- [`releases/v0.4.0.md`](releases/v0.4.0.md) — release notes, benchmark results, checksums, limitations, and v0.4.1 work.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — source layout and contribution workflow.

Historical v0.3 documents remain in `docs/` for provenance. They describe older compiler and runtime paths and are not the current v0.4 backend specification.

## Focused native example check

With a Linux x86-64 compiler available as `./rey`, compile and run the tracked examples with exact output checks:

```sh
sh tests/v04/linux-x64-spec/run.sh --compiler ./rey --source . --out /tmp/rey-examples --suite examples
```

See the [release status](docs/V0.4-RELEASE-READINESS.md) for current validation scope.

## License

MIT. See [`LICENSE`](LICENSE).

<p align="center">
  <img src="assets/rey-logo.png" width="112" alt="Rey logo" />
</p>

<h1 align="center">Rey</h1>

<p align="center">A statically typed language with concise syntax and a compiler written in Rey.</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <a href="https://github.com/rey-language/rey/releases"><img alt="Latest published release: v0.3.1" src="https://img.shields.io/badge/release-v0.3.1-blue"></a>
  <img alt="Current source milestone: v0.4.0, unreleased" src="https://img.shields.io/badge/source-v0.4.0%20development-orange">
</p>

Rey combines familiar blocks and typed declarations with a self-hosting compiler project. The v0.4 compiler includes a direct native backend and compiler-inferred regions for managed values. Its Linux x86-64 backend currently covers a smaller scalar subset; v0.4 packaging and release gates are still in progress.

## Install and run

The latest published toolchain is v0.3.1. Its installer sets up the published compiler and standard library:

```sh
curl -fsSL https://raw.githubusercontent.com/rey-language/rey/master/install.sh | bash
```

The v0.3.1 compiler uses the legacy LLVM/Clang build path. The v0.4 native backend does not use an LLVM or Clang bridge, but v0.4 does not yet have official installable binaries. See the [v0.4 release readiness](docs/V0.4-RELEASE-READINESS.md) notes for current limits.

Create `hello.rey`:

```rey
func main(): void {
    println("Hello, Rey!");
}
```

Run it with the installed compiler:

```sh
rey run hello.rey
```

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

Enums and exhaustive pattern matching:

```rey
enum State {
    Ready,
    Waiting,
}

func main(): void {
    var state = State::Ready;
    match state {
        State::Ready => { println("ready"); },
        State::Waiting => { println("waiting"); },
    }
}
```

Structs use named fields and typed methods:

```rey
pub struct Point {
    pub x: int,
    pub y: int,
}

func manhattan(point: Point): int {
    return point.x + point.y;
}
```

## What is in v0.4

- **Direct native code generation.** Rey emits native images without routing the production backend through LLVM IR, Clang, or an external linker. Linux x86-64 has a verified scalar subset; platform and language coverage are still being completed.
- **Region-based automatic memory management.** The compiler places managed allocations according to inferred lifetimes and promotes values that escape a shorter-lived region. The production managed path does not use tracing collection or reference counting.
- **Typed language features.** Type-checked functions, structs, enums, modules, lambdas with immutable captures, vectors, maps, `Option`, and `Result`.
- **A Rey implementation.** The compiler frontend, typed IR, memory analyses, and native emitters are implemented in Rey. The complete self-host and release gates remain open.

## Project status

The current source milestone is v0.4.0; it is not a published release. The v0.4 release checklist still tracks bootstrap reproducibility, platform-native runs, package installation, full coverage, and benchmark evidence. See the [roadmap](ROADMAP.md) and [release readiness](docs/V0.4-RELEASE-READINESS.md) for details.

## Documentation

- [Language syntax](syntax.md)
- [Versioned language specification baseline](SPEC.md)
- [Compiler architecture](ARCHITECTURE.md)
- [v0.4 execution plan](docs/V0.4-EXECUTION-PLAN.md)
- [Benchmarks and measurement limits](benchmarks/v04/README.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and the relevant v0.4 contracts before changing compiler or runtime behavior. Keep syntax changes aligned with `syntax.md`, document intentional specification changes, and add coverage to the existing conformance or v0.4 fixtures.

## License

Rey is released under the [MIT License](LICENSE).

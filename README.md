<p align="center">
  <img src="assets/logo.png" width="128" height="128" alt="Rey Programming Language Logo" />
</p>

# Rey Programming Language

Rey is a statically typed compiled language. The v0.4 native compiler and runtime are written in Rey; the native CLI emits Linux x64 executables directly. The language and platform coverage are still being qualified. See the [Linux x64 native surface](docs/V0.4-LINUX-X64-SURFACE.md) for current coverage and named gaps.

## Status

| Component | Current state |
|-----------|---------------|
| Native CLI | `rey build SOURCE -o OUTPUT --target linux-x64 --regions --managed` emits a Linux x64 executable. |
| Type checking | Checked source and native lowering are active; coverage is tracked in the native surface ledger. |
| Runtime | Managed values use the Rey runtime; runtime sources are embedded in the native compiler. |
| Other targets | The CLI recognizes Linux ARM64, macOS ARM64/x64, and Windows x64 targets; this guide's execution checks cover Linux x64. |
| Release | v0.4 is development work; a distributable release has not been qualified. |

## Quick Start: Linux x64 Native CLI

Use a ready-to-run Linux x64 `rey` compiler binary. Build a source file, then run the emitted executable directly:

```sh
./rey build examples/basic/hello.rey -o /tmp/hello --target linux-x64 --regions --managed
/tmp/hello
```

The output is a native executable. The CLI has a `build` command; it does not interpret the source with a `run` subcommand.

The same build form applies to the tracked examples:

| Source | Behavior |
|--------|----------|
| `examples/basic/hello.rey` | Prints `hello, rey!`. |
| `examples/basic/variables.rey` | Prints typed values, integer division, and a formatted float. |
| `examples/basic/functions.rey` | Exercises default arguments, variadic arguments, and a capture-free lambda. |
| `examples/advanced/self_cure_stub.rey` | Exercises an enum match, a struct constructor and method, and iteration over struct values. |

To build and directly execute all four with exact stdout checks, use a fresh output directory:

```sh
sh tests/v04/linux-x64-spec/run.sh --compiler ./rey --source . --out /tmp/rey-examples --suite examples
```

The build command requires `SOURCE`, `-o OUTPUT`, and `--target`. For managed Linux x64 programs, pass both `--regions` and `--managed` as above. `--help` lists the other development options.

---

## Language Features

### Variables and constants

```rey
var x = 42;
var name: string = "Rey";
const PI: float = 3.14159;
```

### Functions and lambdas

```rey
func add(a: int, b: int): int {
    return a + b;
}

var double = (x: int) => x * 2;
```

### Control flow

```rey
if x > 0 { println("positive"); } else { println("non-positive"); }

while i < 10 { i = i + 1; }

loop { if done { break; } }

for item in [1, 2, 3] { println(item.toString()); }
```

### Structs

```rey
struct Point {
    pub x: int,
    pub y: int,
}

var p = Point { x: 3, y: 4 };
```

### Enums and match

```rey
enum Color { Red, Green, Blue }

match color {
    Color::Red   => println("red"),
    Color::Green => println("green"),
    _           => println("other"),
}
```

### Collections

```rey
var v = Vec.new();
v.push("a");
v.push("b");
println(v.join(", "));   // a, b

var m = HashMap.new();
m.set("count", 42);
println(m.get("count").toString());
```

### Result and Option

```rey
var r = readFile("data.txt");
if r.isOk() {
    println(r.unwrap());
} else {
    println("error: " + r.unwrapOr("unknown"));
}
```

### Imports

```rey
import lexer;
import parser;

var tokens = lexer.tokenize(source, "file.rey");
var ast    = parser.parse(tokens, "file.rey");
```

---

## Repository Layout

```text
rey/
├── rey-compiler/native-main.rey  # Native CLI entry point
├── rey-compiler/src/             # Frontend, checked IR, managed lowering, native backends
├── runtime-rey/                  # Rey managed runtime and embedded source modules
├── examples/                     # Tracked language examples
├── tests/v04/linux-x64-spec/     # Native SPEC manifest and example runner
├── docs/                         # Native contracts and coverage records
└── SPEC.md                       # Normative language behavior
```

---

## Testing

Lint the Linux x64 coverage ledger and its mutation checks:

```sh
sh tests/v04/linux-x64-spec/run.sh --lint --source . --out /tmp/rey-spec-lint
```

Compile and directly execute the four tracked examples with a native compiler:

```sh
sh tests/v04/linux-x64-spec/run.sh --compiler ./rey --source . --out /tmp/rey-examples --suite examples
```

---

## Docs

- [`ARCHITECTURE.md`](ARCHITECTURE.md) — native compiler pipeline and runtime
- [`docs/V0.4-LINUX-X64-SURFACE.md`](docs/V0.4-LINUX-X64-SURFACE.md) — native coverage and exact example outputs
- [`docs/V0.4-NATIVE-CONTRACT.md`](docs/V0.4-NATIVE-CONTRACT.md) — native target and executable contract
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — style guide and how to extend the language
- [`ROADMAP.md`](ROADMAP.md) — current v0.4 development slices and known limits

---

## License

MIT — see [`LICENSE`](LICENSE).

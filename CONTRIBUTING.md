# Contributing to Rey

Rey v0.4.0 is a self-hosted compiler and runtime written in Rey. Its released build path targets Linux x86-64 and emits ELF executables directly. The v0.3 Rust interpreter, LLVM emitter, and C runtime are retained as historical and compatibility material; they are not the current v0.4 native build path.

## Get started

Use the released compiler to build and execute a tracked example:

```sh
rey build examples/basic/hello.rey -o /tmp/rey-hello --target linux-x64 --regions --managed
/tmp/rey-hello
```

Read [`README.md`](README.md) for installation and [`syntax.md`](syntax.md) for the source language reference.

## Source layout

- `rey-compiler/native-main.rey` — native compiler command line.
- `rey-compiler/src/frontend/` — module loading, lexer, parser, and checked source graph.
- `rey-compiler/src/typecheck/` — type checking, call resolution, and capture analysis.
- `rey-compiler/src/ir/` — typed IR, source lowering, region analysis, runtime linking, and verification.
- `rey-compiler/src/native/x64/` and `rey-compiler/src/native/image/x64/` — x86-64 encoding and ELF writing.
- `runtime-rey/` — Rey runtime source embedded in the compiler.
- `std/src/` — Rey standard library.
- `tests/v04/` — native backend, runtime, region, and compiler acceptance fixtures.
- `benchmarks/classic/` — benchmark programs and runners.

## Change workflow

1. Make a focused change in the module that owns the behavior.
2. Add or update a fixture when changing language or runtime behavior.
3. Run the narrowest relevant existing test command. For a Linux x86-64 source example, use:

   ```sh
   sh tests/v04/linux-x64-spec/run.sh --compiler "$REY" --source . --out /tmp/rey-examples --suite examples
   ```
4. Record which compiler and target ran the fixture. Cross-target image generation is not a native hardware execution result.
5. Keep commits focused and use clear messages.

The direct native compiler does not need Clang, LLVM, or an external linker to build a Rey program. Avoid adding those tools to the v0.4 build path. Historical files under `docs/` are indexed in [`docs/README.md`](docs/README.md).

## Style

- Use `camelCase` for variables and functions and `PascalCase` for struct and enum names.
- Keep comments focused on constraints or decisions that are not clear from the code.
- Keep source examples consistent with `syntax.md` and include exact expected output for executable fixtures.

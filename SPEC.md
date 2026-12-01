# Rey Language Specification — v0.4.0

**Status:** current source language specification for Rey v0.4.0.
**Authority:** this file defines the release language contract. [`syntax.md`](syntax.md) is the detailed syntax and API reference; it includes the current lexer, parser, typechecker, built-in methods, standard library exports, and compact grammar.
**Implementation scope:** the v0.4.0 compiler release is Linux x86-64. The native coverage ledger in [`docs/V0.4-LINUX-X64-SURFACE.md`](docs/V0.4-LINUX-X64-SURFACE.md) records the implemented examples and named gaps. A parser or typechecker accepting a form does not by itself promise that every target can emit it.

This document retains the numbered language families used by the native coverage ledger. Older v0.4.0 charter and bootstrap records in `docs/` are historical evidence, not current release instructions.

## 1. Vocabulary and source files

A program consists of an entry `.rey` source file and the modules it imports. A module is one source file; a directory module uses `main.rey`. Top-level statements are allowed. Source is UTF-8, and diagnostics report one-based line and column positions. A declaration introduces a name, a statement performs an action, an expression produces a value, and an lvalue is a mutable variable, field, or indexed element.

## 2. Lexical structure

### 2.1 Whitespace, comments, identifiers

Whitespace separates tokens. `//` starts a line comment. `/* ... */` starts a non-nesting block comment that ends at the first `*/`. Identifiers start with an ASCII letter or `_`, continue with ASCII letters, digits, or `_`, and are case-sensitive. The current keyword set is listed in [`syntax.md`](syntax.md#identifiers-and-keywords). `pub` marks supported declarations as importable; `export` is reserved for a migration diagnostic.

### 2.2 Numeric literals

Decimal, hexadecimal, and binary integers are supported. Decimal floats use digits before the decimal point. Underscores may separate valid digits. A leading minus is a unary operator. Integers use signed 64-bit range; floats use IEEE-754 binary64. The complete spelling and range rules are in [`syntax.md`](syntax.md#number-literals).

### 2.3 Strings, escapes, interpolation

Double-quoted strings support the documented escapes and `{expression}` interpolation. `{{` and `}}` encode literal braces in ordinary string text. Triple-quoted strings support multiline text and interpolation. Rey strings preserve bytes; indexing and the documented string operations are byte-oriented, not grapheme-aware.

### 2.4 Character literals

A character literal uses single quotes and represents one decoded byte, for example `'A'`, `'\n'`, or `'\x41'`. Empty and multi-byte character literals are invalid.

### 2.5 Punctuation and terminators

Simple statements end with `;`. Blocks and control-flow statements do not need a trailing semicolon. The lexer token inventory is in [`syntax.md`](syntax.md#punctuation-and-operators).

## 3. Types and values

### 3.1 Type set

Primitive types are `int`, `float`, `bool`, `string`, `char`, `void`, and `any`. Rey also has user-declared structs and enums, vectors, string-keyed maps, tuples, function types, nullable types, unions, `Option<T>`, and `Result<T, E>`. Generic declarations and generic functions are not part of this release language.

### 3.2 Inference and compatibility

Annotated bindings, fields, parameters, and return types are checked against their declarations. An unannotated local takes its initializer's type; reassignment does not change it. Unannotated named function parameters default to `any`. Numeric conversion is explicit. Detailed compatibility and conversion rules are in [`syntax.md`](syntax.md#type-inference-and-conversions).

### 3.3 Nullable, union, and `instanceof`

`T?` is shorthand for `T | null`. Union types use `|`. Supported `instanceof` checks and null comparisons narrow values where the checker can establish the type. The right operand of `instanceof` is a type identifier.

### 3.4 Structs, enums, Option, Result

Structs have named fields and methods. Enums support unit, positional-payload, and named-payload variants; one enum uses one payload style. `Option` and `Result` provide their built-in variants and methods. Constructors, visibility, field access, and examples are in [`syntax.md`](syntax.md#declarations-and-visibility).

## 4. Declarations

### 4.1 Variables and constants

`var name[: Type] = expression;` declares a mutable binding. `const name[: Type] = expression;` declares an immutable binding. Both require an initializer. `const` does not deep-freeze a referenced aggregate.

### 4.2 Functions and variadics

A function is declared as `func name(parameters) [: ReturnType] { statements }`; `pub` may precede supported top-level declarations. Parameters may have types and trailing defaults. One final parameter may be variadic using `name: ...Type`; its body sees a vector. `main`, when present in the entry module, takes no parameters and returns `void`.

### 4.3 Lambdas and capture

Lambdas use expression bodies, for example `(value: int) => value + 1`. Parameter types are explicit. Immutable `const` captures are supported on the managed path; mutable `var` captures are rejected. Block-bodied lambdas are not part of the current grammar.

### 4.4 Structs, methods, frozen `create` rule

A struct declares fields as `name: Type` and methods with `func`. A method receives its instance through the language's implicit receiver and may access its fields. Struct literals name each initialized field. The special `Type.create(...)` form is limited to supported public factories.

### 4.5 Enums

Enum variants may be unit variants, positional payloads, or named payloads. Constructors use `Type::Variant` and `Type::Variant(arguments)`; built-in `Option` and `Result` constructors are also available.

## 5. Statements and control flow

### 5.1 Blocks and conditionals

Blocks use `{ ... }`. `if condition { ... } else { ... }` accepts an optional `else if` chain. Conditions are boolean expressions.

### 5.2 Loops and control transfer

Rey supports `while condition { ... }`, `loop { ... }`, and `for item in collection { ... }` (also `for (item in collection) { ... }`). `break;` exits the innermost loop and `continue;` begins its next iteration. Loop labels are not supported.

### 5.3 Match statement and patterns

`match value { pattern => body, ... }` is a statement. Patterns include `_`, bindings, literals, integer ranges, enum variants and payloads, and struct fields. Match arms do not have guards; a match expression is not part of the current grammar. Exhaustiveness checking applies to supported enums, booleans, nullable values, `Option`, and `Result`.

## 6. Expressions and operators

### 6.1 Forms

Expressions include literals, names, calls, field and tuple access, indexing, vector, dictionary and tuple literals, struct literals, enum constructors, lambdas, string interpolation, assignment, and updates. Calls do not support named arguments. The full grammar and precedence table are in [`syntax.md`](syntax.md#expressions-and-operators).

### 6.2 Precedence and associativity

Postfix access and calls bind most tightly, followed by prefix operators, multiplicative and additive operators, comparisons, equality, `&&`, `||`, and right-associative assignments. All supported operators and examples are listed in [`syntax.md`](syntax.md#precedence-tightest-to-loosest).

### 6.3 Operator semantics

Integer arithmetic is checked; overflow and invalid division fail rather than wrap. `&&` and `||` short-circuit. String concatenation with `+` requires strings. Aggregate equality follows the documented rules: vectors, maps, and structs use reference identity, while tuples and enum payloads compare their supported values.

## 7. Modules and imports

Imports end in `;`. The language supports namespace paths, selected public names, dotted source-module imports, and quoted relative file paths. Resolution searches the importing module and configured project and standard-library roots. Import cycles are errors. Only supported public declarations cross a module boundary. Full forms and resolution order are in [`syntax.md`](syntax.md#modules-and-imports).

### 7.1 Spellings and behavior

Examples include `import std::string;`, `import app::config::{load, Config};`, `import helpers.parse;`, and `import "relative/path/file.rey";`.

### 7.2 Resolution order and file/folder priority

Resolution checks the importing module's directory, project source roots, and configured standard-library root. A directory module is represented by `main.rey`; single-file `.rey` modules are also supported. Exact precedence is documented in [`syntax.md`](syntax.md#modules-and-imports).

### 7.3 Visibility and removed keyword

Use `pub` for supported importable declarations. `export` is not an alternate visibility modifier and produces a migration error.

## 8. Program execution shape

The release command is `rey build SOURCE -o OUTPUT --target linux-x64 --regions --managed`. It emits a Linux x86-64 executable that runs directly. The command does not interpret source files. Install steps and examples are in [`README.md`](README.md#install).

## 9. Built-in API inventory

The detailed global built-ins, receiver methods, constructors, and standard-library exports are catalogued in [`syntax.md`](syntax.md#global-built-ins). The catalog describes the source API; native release coverage remains limited to the implemented surface recorded in [`docs/V0.4-LINUX-X64-SURFACE.md`](docs/V0.4-LINUX-X64-SURFACE.md).

### 9.1 Strings and conversions

Strings are byte-oriented. Conversion functions and methods are explicit; no implicit numeric conversion is promised.

### 9.2 Vec and HashMap

`Vec<T>` is a mutable sequence. `HashMap<string, V>` is a string-keyed map. Supported methods are listed in [`syntax.md`](syntax.md#built-in-methods-and-constructors).

### 9.3 Option and Result

`Option<T>` uses `Some` and `None`; `Result<T, E>` uses `Ok` and `Err`. Both provide the listed unwrap and fallback methods.

### 9.4 Free functions

Global I/O, conversion, numeric, process, and environment names are inventoried in [`syntax.md`](syntax.md#global-built-ins). Target-specific support is not inferred from the inventory alone.

## 10. Errors, Results, diagnostics

Compile-time errors include lexical, parse, name-resolution, and type-check failures. Runtime failures include checked arithmetic, bounds, and explicit assertion or runtime errors. `Result<T, E>` represents recoverable application errors. Native diagnostics and result status are covered by the source surface and focused tests.

## 11. Semantics notes

Strings preserve bytes and are not Unicode grapheme sequences. `char` is one byte. Integers are signed and checked. Captured immutable scalar values use the semantics documented by the typechecker and managed backend. Allocation placement is compiler-controlled; ordinary source does not expose raw pointers or region scopes.

## 12. Non-goals

This release does not define user-facing pointer arithmetic, `malloc`/`free`, ownership annotations, generic declarations, generic functions, bitwise operators, match expressions, labels, truthiness, implicit numeric coercion, or block-bodied lambdas. It does not promise full native implementation of every catalogued standard-library export or every target recognized by the development CLI.

## 13. EBNF grammar

The compact grammar in [`syntax.md`](syntax.md#compact-grammar) describes the parser surface. The syntax reference also explains lexical bodies and semantic restrictions that EBNF cannot express.

## 14. Conformance status and open items

Rey v0.4.0 is released for Linux x86-64 with the examples and native surface recorded in the coverage ledger. The release does not claim complete language or library conformance. The remaining v0.4.1 priorities are compiler time, region reclamation in long loops and recursion, sorting and large arrays, strings and parsing, and dispatch performance.

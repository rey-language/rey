# Functions — Rey v0.4.0

A function uses `func`, optional parameter types, an optional return type, and a block body.

```rey
pub func greet(name: string, punctuation: string = "!"): string {
    return "Hello, {name}{punctuation}";
}

func sum(first: int, rest: ...int): int {
    var total = first;
    for value in rest { total += value; }
    return total;
}
```

Default parameters must be trailing. A variadic parameter is last and has a vector type in the function body. Lambdas have expression bodies and explicit parameter types:

```rey
const double = (value: int) => value * 2;
```

Immutable `const` captures are supported by the managed path; mutable `var` captures are rejected. See [`syntax.md`](../syntax.md#functions-parameters-and-lambdas) for the complete rules.

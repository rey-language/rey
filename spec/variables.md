# Variables and types — Rey v0.4.0

`var` declares a mutable binding and `const` declares an immutable binding. Both require an initializer. An annotation is optional; an unannotated binding takes the initializer's type.

```rey
var count: int = 0;
count = count + 1;

const title: string = "Rey";
var ratio = 10.0 / 3.0;
```

Reassignment must be compatible with the type chosen or declared at the binding. Numeric conversions are explicit. `const` does not deep-freeze a referenced vector, map, or struct. See [`syntax.md`](../syntax.md#variables-and-constants) for the full type set and lexical rules.

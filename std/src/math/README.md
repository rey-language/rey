# std::math

Math utilities for Rey. Public constants are exposed as functions because `pub const` is not supported.

## Number helpers

- `clamp(value, minVal, maxVal)` bounds an integer value; `clampFloat` handles binary64 values.
- `sign(n)` and `signFloat(n)` return `-1`, `0`, or `1` for integer and binary64 inputs.
- `floor(n)`, `ceil(n)`, and `round(n)` accept integers and return them unchanged. `floorFloat` and `ceilFloat` retain a float result.
- `abs(n)`, `max(a, b)`, and `min(a, b)` provide common comparisons.
- `absFloat`, `minFloat`, and `maxFloat` make the binary64 intent explicit where type inference needs it.
- `pi()`, `e()`, and `tau()` return the corresponding mathematical constants.

## Trigonometry and conversions

- `sin(x)`, `cos(x)`, and `tan(x)` use radians; sine and cosine use Taylor series approximations.
- `toRadians(deg)` and `degToRad(deg)` convert degrees to radians.
- `toDegrees(rad)` and `radToDeg(rad)` convert radians to degrees.
- `trunc(x)` returns an `int` rounded toward zero.
- `fract(x)` returns `x - floorFloat(x)`, the fractional part in `[0, 1)`.

## Statistics

- `sum(nums: ...int)` and `mean(nums: ...int)` operate on variadic integer arguments. `mean` returns an integer and returns `0` for no arguments.
- `median(nums: Vec<int>): float` returns the middle value or midpoint of the two middle values. Empty input returns `0.0`.
- `variance(nums: Vec<int>): float` computes population variance. Empty input returns `0.0`.
- `stdDev(nums: Vec<int>): float` computes population standard deviation. Empty input returns `0.0`.
- `sumFloat`, `meanFloat`, `varianceFloat`, and `stdDevFloat` provide the same population statistics for `Vec<float>`; empty inputs return `0.0`.

## Other utilities

- `gcd(a: int, b: int): int` returns the greatest common divisor.
- `lcm(a: int, b: int): int` returns the least common multiple, or `0` if either input is `0`.
- `factorial(n: int): int` computes factorial for non-negative integers and asserts for negative input.
- `exp`, `log`, `sqrt`, `pow`, and `tanh` are implemented in Rey. `exp` uses ln(2) range reduction and an 18-term Taylor polynomial; `log` normalizes by powers of two and sums the atanh series through denominator 79; `sqrt` scales into `[1, 4]` and performs eight Newton steps. Tests target roughly 1e-12 relative error for `exp`/`log` over normal finite ranges and about 1 ulp for `sqrt`; exact correct rounding is not guaranteed.
- `log(0)` returns negative infinity, negative `log` inputs and negative `sqrt` inputs return NaN, `sqrt(±0)` preserves the zero sign, and finite overflow/underflow follows binary64 behavior. `pow` supports integer exponents for negative bases and returns NaN for negative bases with fractional exponents. These helpers use ordinary binary64 operations and inherit their overflow and gradual-underflow behavior.
- `random(): float` uses a deterministic Park–Miller generator. Call `seedRandom(seed)` for repeatable sequences; the default seed is 1.
- `lerp(a: float, b: float, t: float)` interpolates between `a` and `b`.
- `hypot(a: float, b: float)` computes the hypotenuse from two components.

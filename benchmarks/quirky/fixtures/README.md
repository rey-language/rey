# Brainfuck fixtures

`mandel.b` is the 11,669-byte Mandelbrot program by Erik Bosman, distributed
as `mandelbrot.b` in the Brainfuck example archive. It is renamed here to the
benchmark's `mandel.b` path. `quine505.b` is Erik Bosman's 530-byte quine from
the same archive. The interpreter filters non-instruction text, uses 8-bit
wrapping cells on a 30,000-cell circular tape, precomputes bracket jumps, and
checks the quine output against the filtered source.

Source archive: https://esoteric.sange.fi/brainfuck/bf-source/prog/

SHA-256:

- `mandel.b`: `f0f048e90855450fb06f2bea21f914f0d24e6b6c15fd050c68176ff794c6229e`
- `quine505.b`: `0bbbbe7ea6aa62f315a505af781625b0160258c73faf8affbb63cd0cb708ad90`

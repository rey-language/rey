# Float numeric proof

`float-ml.rey` is a deterministic Linux x64 precursor to a larger ML example. It uses
only Rey and `std::math`: dot product, matrix-vector multiplication, max-subtracted
softmax, cross-entropy, and one SGD update on a fixed 2→2→2 ReLU network. All inputs,
weights, target and learning rate are constants in the source. The exact expected stdout
is in `float-ml.expected` and is exercised by the Wave 13 float-managed runner.

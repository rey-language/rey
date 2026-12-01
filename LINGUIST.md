# Rey — GitHub Linguist submission prep

This repository contains Rey, a statically typed compiled language. The compiler and direct native backends are written in Rey; the Rust interpreter remains a reference and bootstrap tool.

This directory prepares a future contribution to [GitHub Linguist](https://github.com/github-linguist/linguist) so GitHub can recognize `.rey` files and apply syntax highlighting.

## Repository metadata

- `.gitattributes` marks `*.rey` as `linguist-language=Rey`.
- `languages/Rey.yaml` contains the language definition.
- `languages/samples/Rey.rey` is a current-syntax sample for highlighting.

See [the syntax guide](syntax.md) for implemented syntax and [the specification baseline](SPEC.md) for the versioned v0.3 language contract.

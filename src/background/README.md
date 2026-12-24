# Background & Motivating Examples

This part makes the document self-contained for readers who know kernels and Rust but not
formal verification.

* [A Formal-Verification Primer for Kernel Developers](verification-primer.md) introduces the concepts the
  design relies on — soundness, contracts, invariants, verification conditions, refinement
  types, inference, effects, ghost state, trusted code — in a kernel developer's terms.
* [Panics in Rust and in Asterinas](panics-in-rust.md) defines the property precisely:
  what a panic is, where panics come from, what Asterinas does when one occurs, and how
  many potential panic sites the kernel contains.
* [Motivating Examples](motivating-examples.md) walks through real code from the core
  kernel and asks, for each panic site, *why it does not fire*. The answers fall into nine
  classes, which organise the rest of the design.
* [The Tool Landscape](tool-landscape.md) surveys existing verification tools for Rust
  against the requirements of this problem, reports hands-on experiments with the two
  strongest candidates, and explains the choice of Flux.

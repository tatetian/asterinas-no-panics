# Refinement-layer probes

The probes under `../flux-census/soundness-probes/` test whether a panic *path* is noticed.
These test the other half: whether an obligation the verifier reports as *proved* can be
wrong. Each file is a small program whose `bad()` panics when compiled by `rustc` with
release settings and run; `run.py` checks it with Flux (`94a2273`) in refinement-only mode
and in no-panic mode (`bad()` itself is excluded from checking with `cfg(not(flux))`), then
compiles and runs it. Results: `results.md`, `results.json`, per-probe logs in `logs/`.

A probe is a gap when Flux reports no error and the program panics.
The probes were written after an external review proposed the counterexamples
(`p01`, `p02`–`p04`, `p05`); those up to `p15` cover constructs the review listed as
untested. A second review led to `p16`–`p28`: annotations that Flux believes without checking them, closures that are not
passed to a function, and trait objects. Twelve of the 28 are accepted. `asm-dependency/` is a separate program that calls a
function from inline assembly, which the verifier does not see.

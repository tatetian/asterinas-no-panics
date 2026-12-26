Run `python3 probes/generate.py` then `python3 probes/run.py` from the repository
root. The runner checks a standalone crate with both contract crates loaded,
whole-crate `no-panic = true`, lazy overflow checking, and no file filters.
It requires the positive crate to pass and an E0999 diagnostic in every named
negative function. Rust errors and Flux crashes do not count as rejections.
The temporary `active.rs` is restored to the positive source afterward.

`cases.json` names the declaration tested by each pair. The 70 pairs cover
encoded argument bounds, discriminants, allocation sizes, atomic orderings,
callback effects, iterator restrictions, conversion effects, and VM cursor/byte
ranges. Eight additional positive functions in `precision.rs` check result laws,
including range and enumerate element bounds. The pairs include caller-defined panicking array indexers and VM providers.
`no_false` is a plain `panic!()` with every contract crate loaded;
`false_after_valid_calls` asserts false after valid contract calls. Both must fail.

Ledger-only conditions (may sleep, initialization, unmapped slots, generic Drop,
allocator behavior, etc.) cannot be tested as Flux preconditions: they are not
represented by Flux indices. The suite does not claim to check them.

Run `python3 probes/limitations/run.py` to regenerate the independent small
limitations examples and logs. These recorded outcomes are separate from the
positive/negative regression gate. `retain_capture.rs` reproduces the kernel's infer.rs:961 error with a
borrowed Thread captured by a BTreeMap::retain closure. `drop_effect.rs` is
expected to be accepted: it documents missing generic destructor-effect checking,
not a panic-freedom claim. Every other limitations example is expected to fail.

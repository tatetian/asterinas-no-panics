# Task: verify the 20 kernel panic patterns with Verus

Context: research prototype for *formally proving that the Asterinas kernel never panics*.
We are comparing verification tools on a common benchmark. Read
`/root/no-panic-tools/briefs/patterns.md` (the 20 patterns P01–P20) and the plain-Rust models in
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/models/` (each has `mod good`, which
should be provable panic-free, and `mod bad`, whose functions can panic and must be rejected).

Tool: **Verus** (SMT-based deductive verifier for Rust), release `0.2026.12.20`, installed at
`/root/no-panic-tools/verus/verus-x86-linux/verus` (needs toolchain `1.100.1`, already installed;
run e.g. `/root/no-panic-tools/verus/verus-x86-linux/verus --crate-type=lib file.rs`).
For documentation and examples, shallow-clone the Verus repository at the matching tag into
`/root/no-panic-tools/verus-src` (`git clone --depth 1 --branch release/0.2026.12.20.7c69201
https://github.com/verus-lang/verus`), and read `source/docs/guide/src`, `examples/`,
`source/rust_verify_test/tests`, `source/vstd`. Note Verus has two surface syntaxes: code inside the
`verus! { }` macro, and attribute-based specs on ordinary Rust (`#[verus_verify]`, `#[verus_spec(...)]`
from `verus_builtin_macros` / `vstd::prelude`) — we are especially interested in how far the
**attribute-based syntax on unmodified Rust** gets, since the kernel must remain idiomatic Rust
that builds with plain `rustc`.

Semantics we need: Verus should prove that executable code cannot panic. Find out and document
precisely how Verus treats: `panic!`/`unreachable!`/`assert!` in exec code, `Option::unwrap`,
indexing, division by zero, **integer overflow** (the kernel is built in release mode where `+ - *`
wrap silently and do not panic — is there a way to tell Verus to model wrapping instead of demanding
a no-overflow proof for every `+`?), calls to unspecified external functions, `dyn Trait`,
closures/iterators, interior mutability (`Mutex`, `RefCell`, atomics), `Arc`/`Weak`, `dyn Any`.

## What to do

For each pattern PNN create
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/verus/pNN_*.rs` starting from the model and:

1. Make `mod good` **verify** (panic-free) changing the Rust code as little as possible. Prefer:
   (a) attribute-based specs on unmodified code; (b) `verus!{}` with the exec code kept textually as
   close to the original as possible; (c) small idiomatic refactors; (d) `external_body` /
   `assume_specification` / `assume` as a clearly marked last resort with an English statement of
   what is assumed.
2. Keep `mod bad` and confirm Verus **rejects every `bad` function**. If Verus accepts a function
   that can panic at run time in a release build (e.g. because of wrapping arithmetic it does not
   model), report it prominently.
3. Record per pattern: verdict (`verified-as-is` / `verified-annotated` / `verified-rewritten`
   (needed `verus!` dialect or ghost code) / `needs-trusted` / `not-expressible`), number of
   spec/proof lines, lines of Rust changed, whether the file still compiles with plain `rustc`,
   Verus features used, every limitation / unsupported Rust feature hit, verification time.
4. Think harder about ambient-context patterns (P08, P09, P10, P20) and structure patterns (P06, P07):
   Verus has rich ghost state (tracked/ghost tokens, `InvariantPredicate` locks, `PointsTo`
   permissions); show the most natural Verus encoding and say how intrusive it is for kernel code.

Also write `verus/run_all.sh` (one summary line per file incl. time) and `verus/RESULTS.md` with the
table, a section "How Verus handles panics and overflow" (answers to the semantics questions above,
with evidence), and a frank section "Fitness for verifying 140 KLoC of existing idiomatic kernel
Rust for panic-freedom": annotation burden, required rewrites, unsupported features, proof
stability/time, what would have to change.

## Constraints

* Only write under `/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/verus/` and
  `/root/no-panic-tools/verus-src`.
* Disk: the clone must be shallow; total new disk use < 600 MB. Do not install system packages.
* Honesty over success: a precise account of what does NOT work is as valuable as what does.
* Final message: the results table plus the fitness assessment in ≤ 25 lines.

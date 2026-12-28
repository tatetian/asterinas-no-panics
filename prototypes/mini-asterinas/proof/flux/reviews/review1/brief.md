# Review: two changes to the Flux verifier and a set of new library contracts

You are a senior researcher in program verification (refinement types, liquid types, parametricity).
Do a critical, independent soundness review. Read only; change no file outside
`review1/`. Write your report to
`review1/report.md`.

## Context

Flux (source in `/root/no-panic-tools/flux-src`, a git checkout; our changes are the working-tree
diff, also saved as `flux3.patch`) is a refinement type checker for
Rust. We use it to show that a small kernel never panics. A wrong "accepted" is the failure we
care about: a program that the changed Flux accepts although it can panic (index out of bounds,
`unwrap` of `None`, ...).

## Part 1: the rule `refine_through_impls` (file `crates/flux-refineck/src/checker.rs`)

Stock Flux gives a type argument no refinements when the type parameter has a trait bound
(`collect_params_in_clauses`), because the callee can call trait methods chosen by the plain type.
Our rule keeps the refinements of the *inner* type arguments when the implementation behind the
bound is itself parametric in them. Read `instantiate_args_for_fun_call`, `param_bounds`,
`refine_through_impls`, `adapt_generic_arg`, `clause_is_ignored`, the new `HoleKind::ClosedPred`
(`crates/flux-middle/src/rty/expr.rs`, `refining.rs`, `crates/flux-infer/src/infer.rs`).

Questions:
1. Is the rule sound? Give the argument, or a concrete Rust program (safe code, no `unsafe`,
   stable or nightly features that a kernel would use) that the rule lets Flux accept although it
   panics. Think about: several bounds on one parameter; supertraits; associated types and
   projection clauses; blanket impls; impls for references, tuples, arrays; impls where one impl
   parameter occurs twice or under another type constructor; const generics; `dyn Trait`;
   closures and function items as type arguments; trait methods with default bodies that an
   impl overrides; specialization inside the standard library; `'static` bounds and `Any`;
   interior mutability; zero-sized types; impls that the standard library writes with `unsafe`.
2. Which clauses does `clause_is_ignored` skip, and is skipping `Copy`, `Destruct`, `Hash`, `Eq`,
   the `Fn*` traits there still right once inner refinements are kept through *other* bounds?
3. Is the treatment of the top-level index right (the type that stands for the parameter keeps
   no refinement of its own)?
4. `HoleKind::ClosedPred`: the unknown of a nested hole may only mention the innermost binder.
   Any soundness or scoping problem?

## Part 2: `where` clauses of the enclosing impl (same file, in `check_call`)

Stock Flux looked only at the callee's own clauses. We now also instantiate and check the clauses
of the enclosing impl (not of an enclosing trait). The probe
`probe/pp_use.rs` shows what stock Flux accepts wrongly.
Questions: is the fix complete? Are there other places where a type parameter gets an unknown
with no lower bound (trait-level clauses, associated type bounds, `impl Trait` arguments, calls
through function pointers, calls of closures, struct constructors
(`instantiate_args_for_constructor`), casts)? For each, say whether you can show a wrongly
accepted program; if you can write one, put it in your report as a short test case.

## Part 3: new contracts

`/root/no-panic-tools/mini-flux/specs/stage5.py` generates the contracts added in this round (the
generated crates are `/root/no-panic-tools/mini-flux/specs/flux-core/src/lib.rs`,
`flux-alloc/src/lib.rs`). The Rust library source is at
`$(rustc +nightly-2026-11-23 --print sysroot)/lib/rustlib/src/rust/library`. For each contract of
stage5 check it against the library source: is the signature true for every call (given the
stated condition), is "does not panic" true? Pay special attention to:
- `usize::next_multiple_of`; `Vec::len` / `String::len` at most 2^48;
- range indexing of a `Vec` returning a slice of the range's length;
- `str::len` = `str_len`, `str::as_bytes`; `String` indexed by its text: `Deref`, `From<&str>`,
  `push_str` (concatenation), `Clone`; `Pattern::occurs` for `char` and `str::rsplit_once`;
- `Iterator::map` / `Map` with the index `left`, `Map::remaining`, `collect` with
  `FromIterator::collected`, and `Vec: FromIterator` (is the length exact for every iterator
  whose `finite()` is true in these specs? list those iterators and check each);
- `Option::filter`, `TakeWhile::next`, `From::from_ok`, `Into::into`, `Result::from_residual`,
  `BTreeMap::last_entry`, `btree_map::IntoIter::next`, `RangeMut::next`.

## Output

`report.md` with: a verdict per question (SOUND / UNSOUND / UNCLEAR), the reasoning in a few
sentences each, and for every UNSOUND or UNCLEAR item a minimal Rust example. Order findings by
severity. Be concrete; do not pad. You may run Flux on small files to confirm a suspicion:
`S=/root/.flux-patched3/sysroot SPECS=empty_specs.rs probe/run.sh f.rs`
(files live in `probe/`; write new ones only under
`review1/` and copy them into the probe directory's `out/`
is not needed: instead run
`FLUX_SYSROOT=/root/.flux-patched3/sysroot /root/.flux-patched3/sysroot/bin/flux --edition=2024 --crate-type=lib --cfg flux -Fno-panic -Fcheck-overflow=lazy -Fcatch-bugs --out-dir review1/out <file.rs>`
with `#![feature(allocator_api)]` and `use flux_rs::attrs::*;` at the top of the file if needed).

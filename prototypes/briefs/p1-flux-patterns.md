# Task: verify the 20 kernel panic patterns with Flux (no-panic mode)

Context: research prototype for *formally proving that the Asterinas kernel never panics*.
Read `/root/no-panic-tools/briefs/patterns.md` (the 20 patterns P01–P20) and the plain-Rust models in
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/models/` (each has `mod good`, which
should be provable panic-free, and `mod bad`, whose functions can panic and must be rejected).

Tool: **Flux** (refinement types for Rust). Installed as `flux` (single-file driver, used like
`rustc`) and `cargo flux`. Sources, book, tests and spec libraries of the *same version* are in
`/root/no-panic-tools/flux-src` — study `book/src/tutorial/*.md`, `book/src/guide/specifications.md`,
`tests/tests/pos/**` and `tests/tests/neg/**` (grep for `no_panic`, `no_panic_if`, `extern_spec`,
`refined_by`, `invariant`, `opaque`, `trusted`, `assoc`, `reft`, `detached`), and `lib/flux-core`,
`lib/flux-alloc` (existing specs for `core`/`alloc`).

Mode we care about: whole-crate no-panic with wrapping-sound arithmetic:

```bash
flux --edition 2021 --crate-type=lib -Fno-panic -Fcheck-overflow=lazy file.rs
```

(with `extern crate flux_core; extern crate flux_alloc;` at the top to load the std specs).
In this mode every function must be proved unable to reach a panic. Observed behaviour: calls to
callees without a `#[flux::no_panic]`/`#[flux::no_panic_if(..)]` contract whose inferred effect is
"might panic" are errors unless the path is infeasible; compiler asserts (index bounds, division by
zero) must be proved by refinement typing; `lazy` overflow mode makes `a + b` unknown when it may wrap.

## What to do

For each pattern PNN, create `/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/flux/pNN_*.rs`
starting from the model (`std` is fine in these standalone files; use small local stand-ins +
`#[flux::trusted]`/`extern_spec` where the std function has no usable spec) and:

1. Make `mod good` **verify** with the *fewest, most idiomatic* annotations, changing the Rust code
   as little as possible. Allowed, in order of preference:
   (a) no change (Flux proves it as is);
   (b) Flux annotations only (signatures, struct field refinements / invariants, `no_panic_if`,
       trait-level specs, extern specs for library functions);
   (c) small *semantics-preserving, idiomatic* refactors (bind a deref once, hoist a guard, use a
       typed handle instead of a downcast, `&Arc<Self>` receiver instead of `Weak::upgrade().unwrap()`,
       pass a context object, replace `Option` lifecycle state with an enum / typestate);
   (d) a clearly marked `#[flux::trusted]` assumption with an English statement of exactly what is
       assumed — last resort; explain why (a)–(c) fail.
   Never "fix" a site by silently swallowing the failure (e.g. `unwrap_or_default()`), unless
   returning an error is what the real kernel code should do — say so explicitly.
2. Keep `mod bad` and confirm that Flux **rejects every `bad` function** (with your annotations in
   place). If Flux accepts a function that can panic, that is a soundness finding: report it
   prominently with a minimal reproducer.
3. Record per pattern: verdict (`verified-as-is` / `verified-annotated` / `verified-refactored` /
   `needs-trusted` / `not-expressible`), number of annotation lines, lines of Rust changed, the Flux
   features used, every Flux limitation / crash / missing library spec you hit, and what *extension
   to Flux* would remove the need for refactoring or trusting. Be concrete: e.g. "needs a ghost,
   thread-local 'preempt count' effect threaded through calls", "needs dynamic-type index on
   `dyn Any`", "needs `Drop` glue in the no-panic call graph".
4. For the patterns about ambient context (P08 init-once, P09 task context, P10 RefCell borrow,
   P20 sleep-in-atomic) and structure (P06 downcast, P07 Weak) think harder: try at least two
   encodings (e.g. an explicit zero-sized *witness/token* argument whose type carries the fact;
   refined indices on the handle type; typestate) and report which is least intrusive. Note that
   the real kernel passes a `ctx: &Context` object to all syscall handlers
   (`kernel/core/src/context.rs`).

Also write `flux/run_all.sh` that checks every file and prints one line per file:
`pNN  good: <#errors in good>  bad: <#bad fns rejected>/<#bad fns>  time: <s>`, and
`flux/RESULTS.md` with the table from step 3 plus a section "What Flux needs for the kernel"
(prioritised list of missing library specs and tool extensions) and a section "Soundness findings".

## Constraints

* Only write under `/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/flux/`.
* No network needed; do not install anything. Disk use < 300 MB (delete build outputs).
* Honesty over success: a precise account of what does NOT work is as valuable as what does.
* Final message: the results table and the prioritised extension list.

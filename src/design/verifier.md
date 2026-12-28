# The Verifier: Flux in No-Panic Mode

This chapter describes the verification engine: how Flux decides that a function cannot
panic, how it is configured for the kernel, why it scales, and which extensions this design
requires of it.

## How Flux decides "cannot panic"

Flux runs as a `rustc` plugin after borrow checking, on MIR.
In no-panic mode it combines two analyses.

### Analysis 1: panic-effect inference

Flux builds a call graph. Its nodes are the functions of the crate as they are written and, for everything that they call,
*monomorphic function instances*, that is, functions with concrete types filled in — including instances of `core`, `alloc`, and other dependencies when
their MIR is available — and computes the greatest set of functions that provably never
panic:

```text
WillNotPanic(f)  ⇔  f's MIR is available
                 ∧  f contains no Assert terminator and no call to a panic entry point
                 ∧  every call in f resolves to a callee g with WillNotPanic(g)
```

Everything else is `MightPanic`, with a reason
(`Transitive`, `UnresolvedCall`, `DynamicDispatch`, `NoMIRAvailable`, …).
This analysis is purely syntactic about control flow: a bounds check counts as a possible
panic even if it can never fail. It needs no annotations and no solver.
Its role is to answer cheaply for the large population of functions that have no panic site
anywhere beneath them, such as accessors and conversions.

A generic function of the checked crate is analysed once, as written. So if it calls a trait method on a type parameter, the answer comes from the
contract on the trait and not from the types with which the function is used.

### Analysis 2: refinement type checking

Each function body is then checked against its refined signature.
For panic freedom, three rules matter:

* **Compiler-inserted checks.** An `Assert(cond)` terminator requires `cond` to be provable
  from the refinements in scope. This covers bounds checks and division by zero.
* **Calls.** In a function that must not panic, each call must target a callee that is
  either marked `no_panic`, or satisfies its `no_panic_if(φ)` condition at this site,
  or was inferred `WillNotPanic`.
  Simultaneously the callee's refined precondition must hold — which is how
  `Option::unwrap`'s contract `fn(Option<T>[true]) -> T` turns into a proof obligation.
* **Infeasible paths.** A panic call under a path condition that is unsatisfiable generates
  a trivially valid constraint. This is how `unreachable!()` after an exhaustive case
  analysis, and the failure branch of a provable `assert!`, are discharged.

The constraints are Horn clauses over refinement predicates with unknowns for the types of
locals and loop heads; `liquid-fixpoint` solves for the unknowns and Z3 discharges the
resulting quantifier-free verification conditions.

### The whole-crate switch

With `no-panic = true` in the crate's Flux metadata, *every* function of the crate is
required not to panic. Functions do not need individual `#[no_panic]` attributes, and local
traits need no effect annotations: an implementation of a local trait is itself a function
of the crate and therefore checked.

The switch is not only a check. It is also a *default promise*. Every item of the crate that has no body for the verifier to
check is assumed not to panic: a trusted function, a function that a filter leaves out, and a specification for a library function. For this reason,
specifications belong in separate crates that do not set the switch ([Hardening](hardening.md#refinement-layer-probes)).

## Configuration for Asterinas

```toml
# kernel/core/Cargo.toml (and each verified crate)
[package.metadata.flux]
enabled        = true
no-panic       = true
check-overflow = "lazy"
```

**`check-overflow = "lazy"`.**
Release builds wrap on overflow. A verifier that models `usize` as a mathematical integer
without checking overflow would accept this function, which is wrong for release builds:

```rust
fn f(v: &[u8], a: usize) -> u8 {
    let i = a + 1;                         // wraps to 0 when a == usize::MAX
    if i < v.len() { v[i - 1] } else { 0 } // i - 1 wraps to usize::MAX
}
```

We confirmed that Flux's default mode accepts it. The alternatives:

| Mode | Behaviour | Verdict for our purpose |
|---|---|---|
| `none` (default) | unbounded integers; the only obligation is that unsigned subtraction does not go below zero | **unsound** for release builds |
| `strict` | every operation must be proved not to overflow | sound; proves a stronger property than needed and multiplies obligations |
| `lazy` | the result of an operation is known only if it provably does not overflow; otherwise it is an arbitrary value of the type | **sound; conservative where arithmetic may wrap** |

Lazy mode asks nothing of arithmetic whose result does not feed a panic condition, and it
makes the verifier flag the cases where wrap-around could lead to a panic. It flags more
than those: after an operation that may wrap, the result is unknown even where the
wrapped value would have been harmless (a masked index, for example), which is what
extension E8 addresses.
Three probes ([Hardening](hardening.md)) confirm that lazy mode rejects what the default mode accepts, for `+`, `*` and negation. Four more, for unsigned `-`, `<<` and
two casts, are rejected in every mode. Two more are for signed `MIN / -1` and `MIN % -1`, which panic in
release builds as well. Signed subtraction, right shifts, shift amounts at or above the bit width, casts
between signed types, and functions such as `abs`, `pow`, and `next_power_of_two` at
their boundaries have no probe yet.
As a side benefit, the errors lazy mode reports on index arithmetic are precisely the
places where a release kernel and a debug kernel behave differently.

**Target and `cfg`.**
The kernel must be checked for its real target (`x86_64-unknown-none`, with `build-std`),
with the same features, `cfg` flags, and profile settings as the build that ships.
The experiments in this book fall short of that in two respects, which matter when reading
their numbers: `cargo flux` derives its profile from `dev`, so the verifier saw the kernel
with `debug_assertions` *enabled* (more assertions than the release image contains, and
potentially different `cfg`-dependent code); and Flux is tied to a compiler nightly one
week newer than the kernel's. A production setup needs a profile that mirrors `release`
and a Flux build for the kernel's pinned tool chain; the verification manifest
([Rollout](rollout.md#the-verification-manifest)) records both so that a mismatch fails
the gate. [Reproducing the experiments](../appendix/reproduce.md) lists the exact
invocation used.

**Solver limits.**
A timeout for each solver query (we used 20 s; a function can need several) turns pathological functions into ordinary
`open` obligations rather than hanging the run.

## Why this scales

*Scalability* was the criterion that excluded most other tools
([Tool landscape](../background/tool-landscape.md)). It follows from four properties:

1. **Modularity of the refinement check.** A function is checked against the
   *signatures* of its callees, never their bodies. The work is one check per function,
   and for refinements a change re-verifies only the functions whose own text or callee
   signatures changed. Crates are checked separately along the dependency graph, like
   compilation.
   The two *inferred effects* are the exception. Whether a function may panic, and what
   context it needs, are computed from bodies over the call tree: a new `assert!` in a
   leaf changes the effect of every transitive caller. The design restores modularity
   for them by declaring effects at crate and module boundaries
   ([Ghost Context](ghost-context.md#declared-effects-at-boundaries)).
2. **A quantifier-free logic.** Refinements are quantifier-free formulas over
   arithmetic, uninterpreted functions, and bit-vectors. There are no
   quantifier-instantiation heuristics to diverge, which removes the main source of
   unpredictable solver behaviour. The logic is not decidable in general (refinements may
   multiply variables), and quantifier-free does not mean cheap: individual functions can
   still be expensive (the measurements below include one that takes close to a minute and
   a handful that hit the time limit), and the cost of a function grows with its size and
   branching. Properties that would need quantifiers ("every element is a POSIX thread") are
   expressed through *types* (`Vec<Thread[Posix]>`) instead.
3. **Inference.** Refinements of locals, loop invariants, and closure signatures are
   solved for, by choosing among conjunctions of candidate predicates (*qualifiers*) built
   from a fixed set of templates. Inference is complete only relative to that set: where
   a loop needs an invariant of a shape no template produces, a qualifier has to be
   written by hand. The first crate we verified needed one.
   The annotation burden is otherwise confined to signatures and type definitions.
4. **A cheap first pass.** Effect inference removes the functions that need no reasoning.

A caveat on the measurements that follow. The complete run of 6.5 minutes loads no
contracts, and a third of the bodies fail early in it, which is cheap. With a partial
contract library the same crate takes 7.5 to 10.5 minutes. What a fully annotated kernel
costs is not known; the per-body solver time of the two finished subsystems is the
better basis for an estimate, and it has not been extracted.

Measured on the core kernel:

{{#include ../appendix/generated/flux-perf.md}}

## Required extensions

Flux's no-panic mode is recent and was designed for crates far smaller than a kernel.
The prototypes produced a concrete list of what must be added.
Items are ordered by how directly the theorem depends on them.
[Flux: Known Issues and Wish List](../appendix/flux-issues.md) collects the current evidence, upstream matches and version comparisons behind these extensions.

| # | Extension | Why | Size |
|---|---|---|---|
| **E1** | **Soundness rules**: for effects, R-ClosureBody, R-Drop, R-FnPtr, R-Unsize, R-Asm, R-NoAsync, R-Intrinsic, R-Other, designation of additional fatal sinks, reporting of excluded items; for refinements, R-Vacuous, R-Erase, R-Excl, R-Param, R-Model, R-Fabricate, R-Index; for the build, R-Annot and R-Same. A generated probe suite is part of the deliverable | Without them the theorem does not hold ([Hardening](hardening.md)) | medium; call-graph construction, call checking, an analysis of library MIR for parametricity, and a MIR hash in the driver |
| **E2** | **Contract-library infrastructure**: specification crates usable for `no_std` / `build-std` targets; a table for intrinsics; effect annotations on trait methods of external traits | Today's bundled specifications are built only for the host's `std`; on the kernel target every `Option::unwrap` is reported as an unknown call ([Contracts](contracts.md)) | medium; mostly packaging — prototyped as path-dependency crates |
| **E3** | **Ghost context**: declared context components, inferred `needs`/`forbids` summaries on the call graph, hypotheses surfaced to the refinement checker | 22% of sites (class J6) ([Ghost Context](ghost-context.md)) | medium–large; the inference is prototyped outside Flux |
| **E4** | **Guards as places**: let `*guard`, for designated guard types, be a place of reference kind, with the fold forced where the guard is moved, passed, or dropped | Without it each `*guard` is an unrelated value and lock-protected invariants need a manual rebinding | medium; adds typing rules |
| **E5** | **Dynamic-type indices**: a built-in index on `dyn Any` values that records the concrete type at the unsizing coercion and is consulted by `downcast*` | Removes the trusted annotations otherwise needed per handle type (class J7) | medium |
| **E6** | **Robustness**: internal errors on unsupported constructs must become per-function `open` obligations, never abort the run; and the constructs the kernel uses everywhere must be supported | We hit internal errors on closures in trait signatures, calls through `&dyn Fn`, and one crash that stopped the whole crate. 423 of the 950 exclusion records are one construct, the coercion of `Arc<T>` to `Arc<dyn Trait>`, which every inode and file handle passes through ([Flux trial](../appendix/flux-trial.md)) | ongoing; a precondition for the file-system layer, ranked with E1 |
| **E7** | **Ledger output**: machine-readable record per sink terminator with outcome and dependencies | Ledger, ratchet, audit cross-check, agents ([Ledger](ledger.md)) | small |
| **E8** | **Arithmetic precision**: facts about `&`, `>>`, `%`, `min`, `trailing_zeros`, alignment arithmetic under wrapping semantics | Kernel code indexes with masked and shifted values; lazy mode is conservative about them | small; library of primitive-operation properties. Flux assumes a property and does not check it, so each one needs a proof by a bit-vector solver at every integer width, or a record in the trust ledger |

E2, E6, and E7 are engineering, and so is most of E1.
E3–E5 are the research contributions of this design; each is specified in its own chapter.
E3 and E5 add information to Flux's type system (hypotheses, an index) without changing
its rules. E4 does change them: it adds a kind of place and the points at which a fold is
forced.

### What happens without each extension

The design degrades gracefully, which matters for an incremental rollout:

* Without **E3**, context facts are stated as trusted contracts on the few accessor
  functions that read once-initialised globals (`fn table() -> &'static T` marked
  `no_panic`), with the context analysis run as a separate lint — the configuration our
  prototype uses.
* Without **E4**, dereferences are bound once (`let t = &*guard;`).
* Without **E5**, each handle type carries two trusted signatures
  ([Catalog](catalog.md#j7-structure)).
* Without **E7**, the ledger is reconstructed from diagnostics and from the binary.

Only E1 has no workaround, and without the unsizing part of E6 whole subsystems cannot be
checked at all. The sizes in the table are estimates from reading Flux's
source, not from implementing the extensions; E1 in particular touches drop elaboration
and function-pointer types, each of which crosses the boundary between
language and library.

## Diagnostics

For agents and humans alike, the usefulness of the tool depends on what it says when a
proof fails. Today's messages name the failing condition and location:

```text
error[E0999]: assertion might fail: possible out-of-bounds access
  --> kernel/core/src/process/signal/sig_disposition.rs:30:9
error[E0999]: call to core::option::Option::<T>::unwrap may panic: MightPanic(Transitive)
error[E0999]: type invariant may not hold (when place is folded)
```

Two additions would shorten the proof loop considerably:

* the **unproved condition in source terms** (`idx < 64`, with `idx = num.sig_num - 1`),
  which is the `condition` field of the ledger record, and
* for effect failures, the **call chain** to the panic site, which effect inference has
  and currently discards.

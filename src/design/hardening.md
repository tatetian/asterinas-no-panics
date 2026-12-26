# Soundness Hardening

Choosing an existing verifier means inheriting its soundness.
Before building on Flux's no-panic mode we probed it with small programs that *do* panic at
run time and checked whether it rejects them.
This chapter reports the gaps we found and specifies the rules a hardened verifier must
implement. The probes themselves are kept as regression suites
(`prototypes/flux-census/soundness-probes/` and `prototypes/refinement-probes/`) and are
meant to run on every upgrade of the tool.

A verifier for panic freedom can be wrong in two ways. It can fail to *notice* a path to
a panic: a call it does not follow, a terminator it does not model. Or it can notice the
path and report the obligation as *proved* when the proof used a fact that is not true.
The first is a property of the effect layer, the second of the refinement layer. The
first suite of probes tests the first, the second suite the second, and the rules below
are grouped the same way.

## Effect-layer probes

Each probe is a 10–20 line program containing a function that can panic through one specific
mechanism, plus a driver that actually triggers the panic.
A probe **passes** if Flux (`-Fno-panic -Fcheck-overflow=lazy`) rejects the function.
A probe **fails** if Flux accepts the program *and* the compiled program panics.
The suite covers every sink mechanism of the [taxonomy](../background/panics-in-rust.md)
(S1–S6) and the arithmetic model.

### Results

26 probes, Flux commit `94a2273` (2026-12-17):

| Mechanism | Probes | Outcome |
|---|---|---|
| Compiler-inserted checks (bounds, division) | several | rejected ✔ |
| Explicit `panic!` / `assert!` on feasible paths | several | rejected ✔ |
| Conditional library contracts (`unwrap`, range slicing) | several | rejected ✔ |
| Overloaded operators (`Index`, `Duration + Duration`, `Duration - Duration`) | 3 | rejected ✔ |
| Closures passed to higher-order functions (`Option::map`, iterator `map`, external callee) | 5 | rejected ✔ |
| Trait-object call into another crate | 1 | rejected ✔ (conservatively) |
| `Drop` implementation in the *same* crate that panics | 1 | rejected ✔ |
| Panics in `const` / `static` initialisers | 2 | rejected by `rustc` at compile time ✔ |
| **Wrapping arithmetic** in lazy mode: `+`, `-`, `*`, `<<`, unary `-`, truncating `as`, `usize as isize` | 7 | rejected ✔ |
| **`Drop` implementation of a type from *another* crate that panics** | 1 | **accepted ✘** |
| **Call through a function pointer** (unknown, or initialised to an external panicking function) | 2 | **accepted ✘** |
| **`async` bodies** containing `panic!`, or awaiting an external panicking future | 2 | **accepted ✘** |

Five accepted programs panic at run time, through three mechanisms.
The arithmetic model, which is the property most specific to our release-build assumption,
held in every probe.

#### Gap 1: drop glue

Flux's call graph is built from `Call` and `Assert` terminators.
A value going out of scope is a `Drop` terminator, which is neither.
A `Drop::drop` implementation in the crate being checked is still verified, because it is
a function like any other. But the *implicit call* to a destructor defined elsewhere is
invisible:

```rust
pub fn consume(b: other_crate::Bomb) { }     // accepted; Bomb::drop panics
```

This matters for the kernel: guards, handles, and reference-counted objects of OSTD and of
library crates are dropped everywhere, and the binary audit shows that at least one
destructor in the image (`DynamicStorage::drop` in OSTD) reaches a panic on every path.

#### Gap 2: function pointers

The no-panic check at a call site is applied only when the callee is statically known.
A call through an `fn` pointer has no known callee and is accepted;
coercing a function to a pointer does not check its effect either.
Within a single crate checked in whole-crate mode this is harmless, since every local
function is itself required not to panic.
It is unsound as soon as a pointer to a function with a *conditional* contract, or to a
function of another crate, is involved.

#### Gap 3: coroutines

A `panic!` inside an `async` block is accepted, although a bounds check in the same block is
rejected. This gap does not need to be closed. Asterinas does not use `async` Rust and its
maintainers do not intend to, so the design forbids coroutines instead of verifying them
(rule R-NoAsync below). The result is recorded for other users of the tool.

## Refinement-layer probes

The second suite asks a different question: can an obligation be reported as proved when
it is false? Each of its 15 probes is a program that panics when compiled with release
settings and run. Flux was run in refinement-only mode and in no-panic mode; the function
that triggers the panic at run time is excluded from checking, so a rejection is a
rejection of the code under test.

| Probe | What it attacks | Flux |
|---|---|---|
| Generic helper that calls `T::default()` to overwrite a refined field | invariant of a field, through generic code | rejected ✔ |
| `core::mem::take` on a refined field, no contract | the same, through library code | rejected ✔ |
| **`core::mem::take` with the contract `no_panic` + `assume_parametric(T)`** | the parametricity annotation | **accepted ✘** |
| Hand-written `Clone` that does not preserve an invariant, behind a generic helper | invariant across `clone` | rejected ✔ |
| Derived `Default` on a struct with a refined field | fabrication of a value | rejected ✔ |
| `static` initialiser that violates a field refinement | fabrication of a value | rejected ✔ |
| `mem::swap` on a refined field | strong update through a library call | rejected ✔ |
| Owned local updated to break its invariant, then dropped; its destructor relies on the invariant | fold before drop | rejected ✔ ("type invariant may not hold") |
| Function with a refined parameter coerced to an unrefined `fn` pointer | subtyping at a coercion | rejected ✔ |
| Implementation stricter than its trait, called through `dyn` | subtyping at an implementation | rejected ✔ |
| Function with a refined parameter boxed as `dyn Fn` | subtyping at an unsizing coercion | tool crash |
| Closure created under a path condition that a `Cell` later falsifies | stability of path facts | rejected ✔ |
| Signed `MIN / -1` and `MIN % -1` | arithmetic that panics in release builds | rejected ✔ (2 probes) |
| **Constant redefined under `#[cfg(flux)]`, shadowing a glob import** | the build the verifier sees | **accepted ✘** |

Two programs are accepted and panic.

The first is the important one. Without a contract, Flux treats `mem::take` conservatively
and the probe is rejected. With the three-line contract

```rust
#[extern_spec(core::mem)]
#[flux::no_panic]
#[flux::assume_parametric(T)]
fn take<T: Default>(dest: &mut T) -> T;
```

the program below is accepted, and it divides by zero:

```rust
pub struct Cfg { #[flux::field(usize{v: v > 0})] pub block_size: usize }

pub fn div(cfg: &mut Cfg, bytes: usize) -> usize {
    let _old = core::mem::take(&mut cfg.block_size);   // the field now holds 0
    bytes / cfg.block_size                              // "proved"
}
```

`assume_parametric(T)` tells the verifier that the function treats `T` opaquely, so that a
refinement on the type argument survives the call: what goes in as `usize{v: v > 0}`
stays `usize{v: v > 0}`. That is true of a function that only moves the values it is
given. It is false of `take`, which obtains a new `T` from `T::default()`.
The attribute is not exotic. The specification crates of the round-3 experiments use it 37
times, on exactly the functions the proofs lean on: the `lock` methods, the guards'
`deref` and `deref_mut`, `Arc::clone`, `BTreeMap::get`, `insert` and `entry`, the linked
list. Without it the verifier lost the refinements of everything stored behind a lock or
in a container. Each use is a trusted statement about a library function, and none was
recorded as such in the experiments' ledgers. Rule R-Param below says when the attribute
is admissible.

The second accepted program is not a defect of Flux. The verifier sees the crate with
`--cfg flux` set, and an item under `#[cfg(flux)]` can change what the other items mean:

```rust
use consts::*;                    // MAX_RT_SIG_NUM = 96
#[cfg(flux)]
const MAX_RT_SIG_NUM: u8 = 64;    // an explicit item shadows the glob import
```

The verifier checks a program in which the constant is 64. The compiler builds one in
which it is 96, and the build is identical to a build without the extra item, because the
item does not exist there. A gate that compares binaries with and without annotations
cannot see the difference. Condition C4 of the theorem and rule R-Same below close this.

The tool crash is the unsizing coercion that also accounts for most of the bodies
excluded in the whole-kernel run ([Flux trial](../appendix/flux-trial.md)): it cannot be
used to prove anything, and it cannot be used at all.

## The hardened rule set: effects

The following rules define when a function instance `f` is accepted as panic-free.
They are stated over MIR and are independent of Flux's current implementation;
the last column records the status of each rule in the version we tested.

| Rule | Terminator / construct | Requirement | Status |
|---|---|---|---|
| R-Assert | `Assert(cond, ..)` | `cond` is proved under the path condition | implemented |
| R-Call | `Call` with statically resolved callee `g` | path infeasible, **or** `g` has contract `no_panic_if(φ)` and `φ` is proved, **or** `g` is inferred `WillNotPanic` | implemented, with a defect in the inference: under `panic = "abort"` it ignored `Assert` terminators in the bodies of callees. Found and fixed during the ring-buffer case study ([G.14](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored)) |
| R-Generic | `Call` to a trait method on a type parameter | resolved per monomorphic instance; otherwise the trait method's declared contract | implemented |
| R-Dyn | `Call` through `dyn Trait` | the trait method's declared contract; every implementation is checked against it | implemented for traits of verified crates; conservative for external traits |
| R-Closure | `Call` of `Fn*::call*` on a closure or generic `F` | effect-polymorphic contract (`no_panic_if(F::no_panic())`) or resolved instance | implemented |
| **R-Drop** | `Drop(place)` and implicit drops on assignment | typed as a call `drop_in_place(&mut place)`: the place is folded at its declared type, and the drop glue of that type — recursively, the `Drop::drop` of the type and of its fields — is `WillNotPanic`; for generic or `dyn` types, the contract declared on the bound or on the trait | **missing** as an effect rule; the fold is already checked |
| **R-Unsize** | coercion of a value to `dyn Trait` or `dyn Fn*`, of a function or closure to `fn` | the source is checked against the interface it is coerced to: its signature, its panic effect, its context summary, and its drop glue | **partial**: signatures are checked for `fn` pointers and trait implementations; the coercion to a boxed closure crashes the tool; effects and drop glue are not checked |
| **R-FnPtr** | `Call` through an `fn` pointer; coercion of a function or closure to an `fn` pointer | the pointer *type* carries the panic effect; a coercion is allowed only from a function that is unconditionally `WillNotPanic` (or satisfies the contract attached to the pointer type) | **missing** |
| **R-NoAsync** | any `async` function or block, or other coroutine, in a checked crate | rejected: Asterinas does not use `async` Rust, so the design forbids it instead of verifying it. A call that resumes a coroutine defined in another crate counts as a possible panic | **missing** (a small check: the compiler marks coroutine bodies) |
| R-TailCall | `TailCall` | as R-Call | not exercised (unstable feature) |
| R-Extern | call to a function without MIR (`extern`, intrinsic) | must have a contract in the trust ledger; default is "may panic" | implemented (default is pessimistic) |
| **R-Intrinsic** | the table that classifies compiler intrinsics | each entry is a trust-ledger record with the same evidence as any library contract; intrinsics that are sinks (`abort`, `breakpoint`, the `assert_*_valid` family) are listed as sinks | **missing** (the table is extension E2) |
| R-Sink | definition of fatal sinks | `panic_fmt`, `panic_nounwind_fmt`, `intrinsics::abort`, designated OSTD exits | first two implicit (no MIR); the others need designation |
| R-Coverage | items excluded from checking (`ignore`, `trusted`, files outside `include`) | each appears in the trust ledger; calls *into* them are treated by their contract, not assumed safe | **needs tooling** |

### Notes on the missing rules

**R-Drop** has two halves. A destructor is a function that assumes the invariant of its
type, so a value must satisfy that invariant when it is dropped; the probe above shows
that Flux already checks this. What is missing is the effect: the destructor's own
ability to panic. The contract for the destructor of a `dyn Trait` value is declared on
the trait, next to the contracts of its methods, and every concrete type is checked
against it where it is coerced (R-Unsize).
Adding the effect is a small change with a large blast radius:
adding drop terminators to the call graph makes every scope exit a potential obligation.
In practice almost all destructors are trivially panic-free (they release memory, decrement
counts, unlock), and effect inference will discharge them — provided the destructors of
OSTD's guard types have contracts. The few that can panic (a destructor asserting an
invariant) are exactly the ones worth knowing about, because a panic during unwinding is an
abort.

**R-FnPtr** follows the treatment of closures.
The simplest sound policy, sufficient for the kernel, is: function pointers are
unconditionally panic-free, so only unconditionally panic-free functions may be coerced to
them. Kernel code uses function pointers mainly for callbacks registered with OSTD and for
tables of handlers, where an unconditional contract is what one wants anyway.

**R-Unsize** is where the four arguments for indirect calls
([Indirect Calls](dispatch.md)) discharge their second half. A call through a trait
object is checked against the trait's contract; the coercion is where a concrete type is
checked to *meet* that contract. It is also the construct on which the tool fails most
often today: 423 of the 950 bodies excluded in the whole-kernel run are an `Arc<T>`
becoming an `Arc<dyn Trait>`. Until that is fixed the method cannot be applied to the
file-system layer at all, which makes this rule a precondition of the project and not a
refinement of it.

**R-Coverage** is a process rule as much as a tool rule.
The verifier's own exclusion mechanisms are legitimate — we needed them to get through the
core kernel ([Flux trial](../appendix/flux-trial.md)) — but an excluded function is an
unverified function. The ledger tooling must list each one, and the binary audit will
confirm it, since the panic sites inside excluded functions have no discharged obligation
to map to.

## Rules for the refinement layer

The rule by which the verifier assumes a type's invariant is: every value of the type
satisfies it, because every place where a value is created or written is checked. That
argument has four side conditions. The verifier checks none of them by itself. Each
becomes a rule, with a category in the [trust ledger](trust.md) for the cases that are
assumed and not checked.

| Rule | Requirement | Checked how | Ledger category |
|---|---|---|---|
| **R-Param** | `assume_parametric(T)` is admissible on a function only if, in every instance in the image, it produces no value of type `T` except by moving one it was given: it calls no method of `T` that returns or writes a `T` (`Default`, `Clone`, `From`, arithmetic), and constructs none from bytes | where the function's MIR is available, a syntactic analysis of the body and its callees infers it; elsewhere it is an assumed side condition | `PARAM` |
| **R-Model** | when the contract library gives an external type an index or an invariant, every function in the image that can produce or mutate a value of that type has a contract; a call to one without a contract is rejected | deny by default in the verifier; the list of producers and mutators is extracted from the instance inventory | `MODEL` |
| **R-Fabricate** | a type whose refinement constrains its values (an invariant, or a field refinement other than a bare index) does not implement `Pod` or any other trait that lets generic code create it from bytes; where it must, the reading function returns the unrefined base type and a checked function validates it | a lint over the type inventory | none: violations are errors |
| **R-Index** | an index of a type depends only on state that cannot change through a shared reference | syntactic where the type's fields are visible; an assumed side condition for opaque and external types | `MODEL` |

**R-Param** in practice. Of the 37 uses in the prototypes, most are on functions that
move values and nothing else: a `lock` returns a guard for the content that is there, a
`deref` returns a reference to it, `Vec::push` stores what it is given. For these the rule
holds and can be inferred from the library's MIR. `Arc::clone` and `BTreeMap::get` return
references or shared handles to existing values and are fine for the same reason.
`BTreeMap::entry` is fine by itself, but the `Entry` it returns has `or_default`, which is
not. The rule is per function, and the analysis must follow the methods of the types a
function returns only as far as they are called.

**R-Model** is needed because an external type has methods the proof author never looked
at. The [walk-through](../overview/walkthrough.md) models an `AtomicU8` that holds a
signal number as `AtomicU8[0, 64]`, with contracts on `new`, `load`, and `store`. The
model is valid only while every other way of writing the atomic (`swap`, `fetch_add`,
`get_mut`) is either specified likewise or unused. Today an unspecified `fetch_add` is
rejected by accident: the intrinsic it calls has no MIR, so the call "may panic". The
intrinsics table of extension E2 would classify it as not panicking, and at that moment
`x.fetch_add(1, Relaxed)` on a cell that holds 64 would be accepted. Deny-by-default for
modelled types removes the accident.

**R-Fabricate** is a statement about 131 types. That is the number of `Pod` derives in
the core kernel. `Pod` means "every bit pattern is a valid value", and `read_val::<T>()`
produces a `T` from bytes that user space supplied, without running any constructor the
verifier checked. A `Pod` struct with a refined field has an invariant that one `read`
system call can violate. One type refined in the experiments is `Pod`: `SemBuf`, the
operation record that `semop` reads from user memory. Its refinement gives the semaphore
number a name (`u16[index]`) and constrains nothing, so every bit pattern satisfies it;
the range check is a separate, validated precondition downstream. That is the pattern
the rule prescribes. It was followed because the agent happened to write it that way,
and nothing would have rejected the alternative.

**R-Index** closes a hole in the argument about concurrency. The verifier treats a value
behind a shared reference as immutable. A specification that gives a queue the index
"current length", when the length lives in an atomic, lets `if q.len() > 0 { q.at(q.len()
- 1) }` verify although another thread can empty the queue between the two calls. For
types the verifier checks, the index of a struct is a function of its fields' indices, and
interior-mutable fields have none, so the restriction holds by construction. For trusted
and external specifications it is an obligation on whoever writes the specification.

## The annotation surface

The rules above constrain the verifier. One more constrains what may be written for it.

**R-Annot.** In a verified crate the only admissible use of the verifier's `cfg` is an
attribute of the form `#[cfg_attr(flux, flux::A(..))]`, where `A` is one of: `sig`,
`spec`, `refined_by`, `field`, `invariant`, `variant`, `constant`, `qualifier`, `defs`,
`no_panic`, `no_panic_if`. Each of these states a lemma that the verifier then checks.
One exception inside the list: a `defs` block may contain a `property`, which is an
*axiom* that the verifier assumes. A `property`, and the `properties` attribute that
requests it for a function, are trust-ledger entries. The ring-buffer case study has one
([Appendix I](../appendix/ring-buffer.md#the-one-axiom)), and two false variants of it
were accepted without complaint.
Everything else is a change to what is trusted and goes through the trust ledger:
`trusted`, `ignore`, `opaque`, `assume_parametric`, `extern_spec`, every per-item option
(overflow mode, solver, time-outs), every `#[cfg(flux)]` or `#[cfg(not(flux))]` item,
import, module, or macro, every change to the Flux section of a `Cargo.toml`, and every
change to a specification crate.

The earlier form of this rule was a list of attributes to look for. A deny-list goes stale
with every release of the tool, and it missed `assume_parametric`, `opaque`, and the
`cfg` item of the probe above. An allow-list fails closed.

**R-Same.** For every body in a verified crate, the MIR that the verifier checked is the
MIR that the shipping build compiles: the verifier's driver hashes each body with and
without `--cfg flux`, with the shipping compiler, profile, target, and features, and the
two sets of hashes are equal. This is condition C4 of the
[theorem](../overview/theorem.md). It is stronger than comparing binaries, which relates
two builds that the verifier never saw, and it needs no second build of the kernel. It is
not implemented.

## Beyond individual rules

* **Verified configuration = built configuration.**
  The verifier must see the same `cfg` set, features, and target as the release build.
  `cfg(ktest)` code is not part of the image and is not verified; `debug_assertions` is off.
  (Our experiments ran with `debug_assertions` on, a limitation of the current
  `cargo flux` profile handling; see [The Verifier](verifier.md).)
  R-Same makes this a checked condition. The binary audit cross-checks it from the other
  side: a panic site compiled under a configuration the verifier did not see has no
  obligation.
* **Procedural macros and generated code** are verified after expansion, like everything else
  on MIR. Diagnostics may point into macro definitions; that affects usability, not soundness.
  Generated code is not a detail: in the core kernel, 14,969 of the 21,073 function bodies
  the verifier sees (21,231 bodies when the 158 static initialisers are counted) are produced by macros (derives, `bitflags`, atomic wrappers, system
  call tables), and they carry a large share of the open obligations.
  Two consequences. A contract or a fix applied to *one macro* closes obligations in
  hundreds of bodies, so macros are the highest-leverage unit of work.
  And bodies that a derive macro of a trusted crate emits with `unsafe` inside (the `Pod`
  derives) belong, for the theorem, to the trusted set of the crate that provides the
  macro: they are excluded from checking and recorded in the trust ledger per macro, not
  silently skipped.
* **Probes run in the product's configuration.** Both suites ran on a development host,
  where a panic unwinds. The kernel aborts on panic, and one defect of the verifier exists
  only in that configuration
  ([G.14](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored)).
  It went unnoticed until a proof on the kernel's target turned out not to need a
  contract that it should have needed. The suites must be run for the kernel's target,
  panic strategy, and profile.
* **Probes are generated, not only written.** Both suites were written by hand from a
  list of things that might go wrong, and the second exists because a reviewer's list was
  longer than ours. The durable form is a generator: one probe per MIR operator, per
  terminator kind, per kind of coercion, and per attribute of the tool, each with a
  run-time witness. It is a deliverable of extension E1.
* **Contracts are tested for contradictions.** Everything can be proved from contradictory
  assumptions, so a pair of wrong contracts can make a proof succeed. The test is simple:
  insert calls to a function that requires `false` at many places in the kernel and check
  that the verifier rejects each of them. A call that it accepts is at a place that it
  believes to be unreachable. In the [experiment](../experiment/proof.md#can-we-trust-a-result-of-zero)
  604 such calls took about two minutes. This finds contradictions, not contracts that are merely wrong.
* **Proof-carrying upgrades.** A new verifier version is adopted only if the probe suites and
  all seeded-bug suites still pass and the obligation ledger does not *shrink unexpectedly* —
  an obligation that disappears without a corresponding annotation is a red flag for a
  regression in the tool.

## Upstreaming

The gaps are well-defined, individually small, and of interest to every user of Flux's no-panic
mode. The intended path is to report them upstream with the reproducers and contribute the
fixes, rather than to maintain a fork.

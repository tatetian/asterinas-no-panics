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

The complete inventory and newer-version comparison are in
[Flux: Known Issues and Wish List](../appendix/flux-issues.md). The explanations, probe
tables and proposed rules below describe the tested baseline.

## Effect-layer probes

Each probe is a 10–20 line program containing a function that can panic through one specific
mechanism, plus a driver that actually triggers the panic.
A probe **passes** if Flux (`-Fno-panic -Fcheck-overflow=lazy`) rejects the function.
A probe **fails** if Flux accepts the program *and* the compiled program panics.
The suite has at least one probe for each sink class of the [taxonomy](../background/panics-in-rust.md)
(S1–S6) and for the arithmetic model. For library functions (S3) it tests only operators, not `unwrap` or slicing, because it loads no contracts.

### Results

26 probes, Flux commit `94a2273` (2026-12-17), run on a development machine:

| Mechanism | Probes | Outcome |
|---|---|---|
| Bounds check in a `const fn` that runs at run time, and in an `async fn` | 2 | rejected ✔ |
| Overloaded operators (`Index`, `Duration + Duration`, `Duration - Duration`) | 3 | rejected ✔ |
| Closures passed to higher-order functions (`Option::map`, iterator `map`, external callee) | 5 | rejected ✔ |
| Trait-object call into another crate | 1 | rejected ✔ (conservatively) |
| `Drop` implementation in the *same* crate that panics | 1 | rejected ✔ |
| Panics in `const` / `static` initialisers | 2 | rejected by `rustc` at compile time ✔ |
| **Wrapping arithmetic** in lazy mode: `+`, `-`, `*`, `<<`, unary `-`, truncating `as`, `usize as isize` | 7 | rejected ✔ |
| **`Drop` implementation of a type from *another* crate that panics** | 1 | **accepted ✘** |
| **Call through a function pointer** (unknown, or initialised to an external panicking function) | 2 | **accepted ✘** |
| **`async` bodies** containing `panic!`, or awaiting an external panicking future | 2 | **accepted ✘** |

Five accepted programs panic at run time, through three mechanisms. A fourth mechanism was found later (Gap 4).
The arithmetic model, which is the property most specific to our release-build assumption,
held in every probe. Only three of the seven probes test it, though: `+`, `*` and negation are accepted without lazy mode. The other
four are rejected in every mode, because Flux knows nothing about shifts and guards casts and unsigned subtraction anyway.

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
Within a single crate checked in whole-crate mode this is harmless for a pointer to a *named* function, since every local
function is itself required not to panic.
It is unsound as soon as a pointer to a function with a *conditional* contract, to a
function of another crate, or to a closure (Gap 5) is involved.

#### Gap 3: coroutines

A `panic!` inside an `async` block is accepted, although a bounds check in the same block is
rejected. This gap does not need to be closed. Asterinas does not use `async` Rust and its
maintainers do not intend to, so the design forbids coroutines instead of verifying them
(rule R-NoAsync below). The result is recorded for other users of the tool.

#### Gap 4: inline assembly in dependencies

Some instructions stop the kernel. `INT3` always raises an exception, and others raise one for a bad operand. Inside the crate that is checked, Flux
rejects inline assembly as unsupported. In a dependency, its effect inference treats assembly as something that cannot panic:

```rust
// in a dependency, copied in shape from the crate `x86_64`
pub fn breakpoint() { unsafe { asm!("int3") } }
// in the checked crate
pub fn handler() { dep::breakpoint() }         // accepted
```

The program is in `prototypes/refinement-probes/asm-dependency/`. We checked the verdict and did not run the instruction in a kernel. A dependency
with a bounds check in the same place is rejected, so the dependency's code is read. The core kernel depends directly on `x86_64`, although today it
uses only the type `RFlags` from it.

The same crate shows a second danger. `interrupts::enable()` is also safe to call. A call while an OSTD guard keeps interrupts off would break what the
guard promises. Each crate is sound by itself, and the combination is not.

#### Gap 5: closures that are not passed to anyone

This is the most serious gap, because the code looks harmless and nothing in it is trusted. Flux accepts the body of a closure without checking it if the
closure has a parameter and is used in one of three ways: it is called directly, it becomes a function pointer, or it is stored in a field and called from there.

```rust
pub fn first(v: &[u8], i: usize) -> u8 {
    let g = |j: usize| v[j];      // accepted, for every v and i
    g(i)
}

pub fn register(cb: fn(usize) -> u8) -> u8 { cb(7) }
pub fn f() -> u8 { register(|i| [1u8, 2, 3, 4][i]) }     // accepted
```

The reason, as we read it in Flux's source, is this. The type of a closure's parameter is worked out from the places where the closure is passed to a function that
expects an `Fn`. In the three cases there is no such place. Nothing then says that the parameter can have any value at all, and Flux
concludes that it has none. Under that assumption every check in the body holds. If the same closure is passed to a function with an `Fn` bound, it is
checked correctly. That is the only use the first suite had tested.

All our results are exposed to this. For MiniAsterinas we checked and had to correct the result. Later we repaired the three cases in our copy of Flux, and a
[review of that copy](../experiment/proof.md#the-verifier-was-wrong-too) found two more of the same family: a closure that reaches its caller through an `impl` of a trait,
and the `where` clauses of an `impl` in general. The proof of the
scheduler introduces one closure of the first kind (`class_rq`), and the core kernel has about thirty. Those have not been examined.

## Refinement-layer probes

The second suite asks a different question: can an obligation be reported as proved when
it is false? Some probes that belong to the gaps above were added here later, because this suite also runs each program. Each of its 28 probes is a program that panics when compiled with release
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
| **Refined field borrowed as `&mut dyn Trait`; the implementation, written for plain `usize`, stores 0** | a coercion that erases a refinement | **accepted ✘** |
| **The same through `&dyn Trait` and a `Cell`** | the same, behind a shared reference | **accepted ✘** |
| The same method called directly, or through a generic function | controls for the two rows above | rejected ✔ (2 probes) |
| **Closure called directly, turned into an `fn` pointer, or called from a field** | Gap 5 | **accepted ✘** (3 probes) |
| The same closure passed to a function with an `Fn` bound | control for the row above | rejected ✔ |
| **`flux::constant(64)` on a constant whose value is 96** | an annotation that is believed | **accepted ✘** |
| **An `axiom` that says `false`, inside a `defs` block** | an annotation that is believed | **accepted ✘** |
| **`extern_spec` for `Option::unwrap` that gives only a signature, in a crate with the whole-crate switch** | the switch as a default promise | **accepted ✘** |
| **`no_panic_if(false)` on a function that is entered from outside** | an obligation that nobody has | **accepted ✘** |
| **An invariant added to a type that a trusted function returns** | the meaning of a trusted contract | **accepted ✘** |
| **Constant redefined under `#[cfg(flux)]`, shadowing a glob import** | the build the verifier sees | **accepted ✘** |

Twelve programs are accepted and panic. Three are Gap 5. We take the others in four groups.

**A false statement about a library function.** Without a contract, Flux treats `mem::take` conservatively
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
The attribute is not exotic. The specification crates of the round-3 experiments use it 30
times, 28 of them for IPC, on exactly the functions the proofs lean on: the `lock` methods, the guards'
`deref` and `deref_mut`, `Arc::clone`, `BTreeMap::get`, `insert` and `entry`, the linked
list. Without it the verifier lost the refinements of everything stored behind a lock or
in a container. Each use is a trusted statement about a library function, and none was
recorded as such in the experiments' ledgers. Rule R-Param below says when the attribute
is admissible.

**A refinement that survives a coercion.** These two programs were found by a review of the finished design. They are the most serious ones,
because nothing in them is trusted, no library function is called, and every annotation has an allowed form:

```rust
pub struct Cfg { #[flux::field(usize{v: v > 0})] pub block_size: usize }

pub trait Zero { fn zero(&mut self); }
impl Zero for usize { fn zero(&mut self) { *self = 0; } }       // correct for a plain usize

fn z(d: &mut dyn Zero) { d.zero() }

pub fn div(cfg: &mut Cfg, bytes: usize) -> usize {
    z(&mut cfg.block_size);                                     // the field now holds 0
    bytes / cfg.block_size                                      // "proved"
}
```

The implementation of `Zero` is checked for an ordinary `usize`. The field promises more than that. When the field is borrowed as a trait object, the verifier
should forget the extra promise or check it again afterwards. It does neither. The direct call `cfg.block_size.zero()` and the generic
version are rejected correctly, so the defect is in the coercion alone. Rule R-Erase below closes it. MiniAsterinas contains no coercion of this kind, so
its proof is not affected.

**An annotation that is believed and not checked.** Most annotations state something that the verifier then checks. Five of the accepted programs use one that it does not
check, or not where one would expect it:

* `constant(64)` tells the verifier the value of a constant. Flux does not compare it with the real value.
* A `defs` block may contain an `axiom`. Every function of the crate then assumes it.
* With the whole-crate switch, every item of the crate promises not to panic, also an item that has no body to check. So an `extern_spec` that
  only refines the signature of `unwrap` also says, without a word, that `unwrap` never panics. Trusted functions get the same silent promise. Our specifications live in
  separate crates without the switch, so our results are not affected by the first case.
* `no_panic_if(false)` frees the body from its obligation and puts it on the callers. A function that OSTD calls has no caller that is checked.
* A trusted function that returns a `Cfg` promises whatever `Cfg` promises. If somebody later adds an invariant to `Cfg`, the promise grows, and the line
  that says `trusted` does not change.

An earlier version of this chapter had `constant` and `defs` on its list of harmless annotations. Rules R-Annot, R-Extern and R-Excl below are the corrected ones.

**A different program for the verifier.** The last accepted program is not a defect of Flux. The verifier sees the crate with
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

The newer version accepts an isolated `Box<T>` to `Box<dyn Trait>` conversion, but the
boxed refined callback now crashes at the call, and `Arc` coercions still crash
([FC1–FC3](../appendix/flux-issues.md#fc1)).

## The hardened rule set: effects

The following rules define when a function instance `f` is accepted as panic-free.
They are stated over MIR and are independent of Flux's current implementation;
the last column records the status of each rule in the version we tested.

| Rule | Terminator / construct | Requirement | Status |
|---|---|---|---|
| **R-Asm** | `InlineAsm`; a call of a function defined in assembly | may reach a sink. A function that contains one is never summarised. It has a trust-ledger record that names, for each instruction, the operands and processor states for which it raises an exception. A kernel crate may call a function outside OSTD whose call tree contains assembly only if that function has such a record | rejected in the checked crate; **missing** for dependencies |
| R-Assert | `Assert(cond, ..)` | `cond` is proved under the path condition | implemented |
| R-Call | `Call` with statically resolved callee `g` | path infeasible, **or** `g` has contract `no_panic_if(φ)` and `φ` is proved, **or** `g` is inferred `WillNotPanic` | implemented, with a defect in the inference: under `panic = "abort"` it ignored `Assert` terminators in the bodies of callees. Found and fixed during the ring-buffer case study ([G.14](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored)) |
| R-Generic | `Call` to a trait method on a type parameter | in a checked body: the trait method's declared contract, which gives one proof for all instances. In a summarised body: resolved per monomorphic instance | implemented |
| R-Dyn | `Call` through `dyn Trait` | the trait method's declared contract; every implementation is checked against it | implemented for traits of verified crates; conservative for external traits |
| R-Closure | `Call` of `Fn*::call*` on a closure or generic `F` | effect-polymorphic contract (`no_panic_if(F::no_panic())`) or resolved instance | implemented |
| **R-ClosureBody** | the body of a closure | checked for every value that the Rust types of its parameters allow, unless every use of the closure passes it to an `Fn*` bound with a stronger contract. Direct calls, coercions to `fn`, and stores into a place without such a bound count as uses | **missing** (Gap 5) |
| **R-Drop** | `Drop(place)` and implicit drops on assignment | typed as a call `drop_in_place(&mut place)`: the place is folded at its declared type, and the drop glue of that type — recursively, the `Drop::drop` of the type and of its fields — is `WillNotPanic`; for generic or `dyn` types, the contract declared on the bound or on the trait | **missing** as an effect rule; the fold is already checked |
| **R-Unsize** | coercion of a value to `dyn Trait` or `dyn Fn*`, of a function or closure to `fn` | the source is checked against the interface it is coerced to: its signature, its panic effect, its context summary, and its drop glue | **partial**: signatures are checked for `fn` pointers and trait implementations; the coercion to a boxed closure crashes the tool; effects and drop glue are not checked |
| **R-FnPtr** | `Call` through an `fn` pointer; coercion of a function or closure to an `fn` pointer | the pointer *type* carries the panic effect; a coercion is allowed only from a function that is unconditionally `WillNotPanic` (or satisfies the contract attached to the pointer type) | **partial**: the pointer type has a panic effect, and a named function keeps its own when it is coerced. The call through the pointer ignores it, and closures are Gap 5 |
| **R-NoAsync** | any `async` function or block, or other coroutine, in a checked crate | rejected: Asterinas does not use `async` Rust, so the design forbids it instead of verifying it. A call that resumes a coroutine defined in another crate counts as a possible panic | **missing** (a small check: the compiler marks coroutine bodies) |
| R-TailCall | `TailCall` | as R-Call; `become` is rejected in checked crates | **missing**: skipped by the inference (unstable feature) |
| **R-Other** | any kind of terminator that this table does not name | rejected | **missing**: the inference skips what it does not know |
| R-Extern | call to a function without MIR (`extern`, intrinsic) | must have a contract in the trust ledger; default is "may panic". An `extern_spec` that states no panic effect also means "may panic" | implemented for functions without a specification; **wrong** for an `extern_spec` inside a crate that has the whole-crate switch |
| **R-Intrinsic** | the table that classifies compiler intrinsics | each entry is a trust-ledger record with the same evidence as any library contract; intrinsics that are sinks (`abort`, `breakpoint`, the `assert_*_valid` family) are listed as sinks | **missing** (the table is extension E2) |
| R-Sink | definition of fatal sinks | `panic_fmt`, `panic_nounwind_fmt`, `intrinsics::abort`, designated OSTD exits | first two implicit (no MIR); the others need designation |
| R-Coverage | items excluded from checking (`ignore`, `trusted`, files outside `include`) | each appears in the trust ledger; calls *into* them are treated by their contract, not assumed safe | **needs tooling**: today such a body silently keeps the promise of the whole-crate switch |
| **R-Excl** | a type with an invariant or a refined field, and a kernel function that is not checked | the function may not return, write, or hold a mutable reference to a value of the type, unless its trust-ledger record was made with the invariant in place. The record stores the contract with all invariants written out | **missing** |

### Status after the kernel-scale experiment

The status column describes the version of Flux that we tested first. For the [third attempt on MiniAsterinas](../experiment/proof.md#three-attempts) we changed our copy of Flux, and it now has a form of five of these rules.

* **R-ClosureBody**: built. A closure that is called directly is checked at the call. A closure or function that becomes a pointer or a trait object, is returned, or goes into
  an implementation that cannot be found, is checked for all arguments.
* **R-Unsize** and **R-FnPtr**: built for signatures and the panic effect, with the simple policy "no precondition, no panic". The context summary and the drop glue are still not checked,
  and casts of `Box`, `Rc` and `Arc` to trait objects still stop the tool.
* **R-Erase**: built for `&mut` and for shared references to types with interior mutability. The value is weakened to its base type; it is not re-established afterwards.
* **R-Param**: replaced, for the standard library's iterators, by a rule that looks up the implementation behind a bound and keeps facts only if that implementation cannot make values of the type.

We did not build them in this order. We first built the features that the open lines of the kernel asked for, and the rules only when three reviews had shown, hole by hole, that each feature needs them.
Nearly every hole that the reviews found is a case of one of the rules above, which this chapter had already stated. The lesson is about order of work: the rules come first.

### Notes on the missing rules

**One cause, three gaps.** The inference looks at the kinds of terminators that it knows and skips the rest. Drop glue, inline assembly and the
defect with `Assert` were all skipped in this way. R-Other asks for the opposite: the code that handles terminators must name every kind, so that a new kind in the
compiler is an error in the verifier and not a silent gap.

**R-Vacuous: no body is checked under a contradiction.** Gap 5, contradictory contracts, and a precondition that nothing satisfies have one thing in common. The verifier
reports success because it believes that the code never runs. So there is a check that does not depend on knowing all the causes: after solving, ask for
every function and *every closure* whether its entry can be reached at all, and again after every call of a trusted function. If the answer is no, and the programmer has not marked the place as
unreachable, that is an error. Flux has the information and does not report it. Until it does, planted calls that require `false` give the
same answer. They must stand at the start of every body, closures included, and not only after `let` statements.

**R-Drop** has two halves. A destructor is a function that assumes the invariant of its
type, so a value must satisfy that invariant when it is dropped; the probe above shows
that Flux already checks this. What is missing is the effect: the destructor's own
ability to panic. The contract for the destructor of a `dyn Trait` value is declared on
the trait, next to the contracts of its methods, and every concrete type is checked
against it where it is coerced (R-Unsize).
The rule needs care in three places. Flux sees MIR before the compiler has decided which drops really happen, so a value
that was moved away still has a `Drop`; the rule applies only to places that may still hold a value. A generic function `f<T>(x: T)` drops
a `T` and has no bound that could carry a contract. And adding all drops to the call graph would make every scope exit a potential obligation.
The way out is to check each *type* once and not each scope exit: for every destructor in the image, the inference shows that it does not panic, or the type is put on a list. Only drops of
listed types become obligations where they occur, and a generic function may assume that `T` is not on the list.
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
often today: 423 of the 950 exclusion records of the whole-kernel run are an `Arc<T>`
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
argument has five side conditions. The verifier checks none of them by itself. Each
becomes a rule, with a category in the [trust ledger](trust.md) for the cases that are
assumed and not checked.

| Rule | Requirement | Checked how | Ledger category |
|---|---|---|---|
| **R-Param** | `assume_parametric(T)` is admissible on a function only if, in every instance in the image, it produces no value of type `T` except by moving one it was given: it calls no method of `T` that returns or writes a `T` (`Default`, `Clone`, `From`, arithmetic), constructs none from bytes, and takes none out of a value whose type does not mention `T`, as a downcast from `Any` does | where the function's MIR is available, a syntactic analysis of the body and its callees infers it; elsewhere it is an assumed side condition | `PARAM` |
| **R-Model** | when the contract library gives an external type an index or an invariant, every function in the image that can produce or mutate a value of that type has a contract; a call to one without a contract is rejected | deny by default in the verifier; the list of producers and mutators is extracted from the instance inventory | `MODEL` |
| **R-Fabricate** | a type whose refinement constrains its values (an invariant, or a field refinement other than a bare index) does not implement `Pod` or any other trait that lets generic code create it from bytes; where it must, the reading function returns the unrefined base type and a checked function validates it | a lint over the type inventory | none: violations are errors |
| **R-Erase** | A value can be refined beyond what its base type declares, for example `usize{v: v > 0}` or `Cell<usize{v: v > 0}>`. When a reference to such a value becomes a trait object: for `&mut`, the value is weakened to its base type and must be re-established after the borrow; for `&`, the coercion is allowed only if the refined part cannot change through a shared reference. Moving an owned value into a trait object is always allowed | in the verifier, at the coercion. Trait objects of `Any` are included | `ERASE`, for coercions in code that is not checked |
| **R-Index** | an index of a type depends only on state that cannot change through a shared reference | syntactic where the type's fields are visible; an assumed side condition for opaque and external types | `MODEL` |

**R-Param** in practice. Of the 30 uses in the round-3 prototypes, most are on functions that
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
`spec`, `refined_by`, `field`, `invariant`, `variant`, `qualifier`, `no_panic`, `no_panic_if`, and `defs` if it contains
only qualifiers and functions with a body. Each of these states a lemma that the verifier then checks, under two conditions. No body is
checked under a contradiction (R-Vacuous). And a function that is entered from outside the verified crates has no precondition and no `no_panic_if`,
except what its [interface contract](dispatch.md) grants.

Everything else is a change to what is trusted and goes through the trust ledger:
`constant`; an `axiom`, a `property` or an `opaque` sort inside `defs`; the `properties` attribute; `trusted`, `ignore`, `opaque`, `assume_parametric`, `extern_spec`, every per-item option
(overflow mode, solver, time-outs), every `#[cfg(flux)]` or `#[cfg(not(flux))]` item,
import, module, or macro, every change to the Flux section of a `Cargo.toml`, and every
change to a specification crate.

The earlier form of this rule was a list of attributes to look for. A deny-list goes stale
with every release of the tool, and it missed `assume_parametric`, `opaque`, and the
`cfg` item of the probe above. The next form was an allow-list, chosen by reading the names of the attributes, and two of its eleven entries let axioms
in. An allow-list fails closed only if there is evidence for every entry. So an entry needs a probe: a *false* use
of the attribute, with a program that panics, that the verifier must reject. The same holds for every kind of item inside `defs`.

A `property` is a real need. The ring-buffer case study has one
([Appendix I](../appendix/ring-buffer.md#the-one-axiom)), and two false variants of it
were accepted without complaint. Such a statement about machine integers can be proved outside Flux, by giving the same formula to a solver for bit-vectors. The ledger should
demand that.

**R-Same.** For every body that the verifier read, the MIR that it checked is the
MIR that the shipping build compiles. This is condition C4 of the
[theorem](../overview/theorem.md). It takes three steps:

1. The *shipping build* runs the compiler with a small extension that writes a list: a hash of the MIR of every function, closure and
   initialiser, and a hash of every signature, type definition and constant.
2. The verifier writes the same list for what it checked.
3. The gate compares the two by name. A difference is an error, and so is a name that is on one side only.

Comparing binaries with and without annotations is weaker, because it relates two builds that the verifier never saw. Running the verifier twice, with and without its `cfg`,
is weaker too, because neither run is the shipping build. R-Same is not implemented. The ring-buffer case study has the weaker form with two runs.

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
  believes to be unreachable. In the [experiment](../experiment/proof.md#can-we-trust-the-result)
  more than 800 such calls took about twenty minutes. This finds contradictions, not contracts that are merely wrong.
  It can also fail to answer: in one long function the solver could decide neither way within its time limit, although the proof of that function takes less than a second.
* **Every probe has a counterpart that must be accepted.** Otherwise a rejection for an unrelated reason looks like a success. Most probes of the first suite have none yet.
* **Every probe file has a control that must be rejected.** One error in an attribute makes Flux skip a whole file, and then every program in it looks accepted.
* **A changed verifier is attacked before its results are used.** In the [kernel-scale experiment](../experiment/proof.md#the-verifier-was-wrong-too) we changed Flux to close open lines.
  Our own tests passed. Three reviews by someone whose only task was to break the tool then found 34 kinds of safe programs that panic and were accepted;
  about half of the holes were ours and half had been in Flux before. The rule that follows: a change to the verifier or to a contract counts as unreviewed until a reader
  who did not write it has tried to break it, and the programs from that attempt join the probe suite, each with the output of a real run.
* **Review does not replace the generator.** The three reviews found 11, 14 and 9 holes, with no end in sight. Most were of one family: a callable or a reference
  moves through a cast, a bound, a constant or an implementation that the checker does not follow. A generator that enumerates these routes would have found them by construction.
  This is the strongest argument we have for building it before the method is used on a larger kernel.
* **Gated upgrades.** A new verifier version is adopted only if the probe suites and
  all seeded-bug suites still pass and the obligation ledger does not *shrink unexpectedly* —
  an obligation that disappears without a corresponding annotation is a red flag for a
  regression in the tool.

## Upstreaming

[Flux: Known Issues and Wish List](../appendix/flux-issues.md) is the consolidated list,
with minimal examples, version comparisons and checked upstream issue matches. None of
these items has been reported upstream by us.

The gaps are well-defined, individually small, and of interest to every user of Flux's no-panic
mode. The intended path is to report them upstream with the reproducers and contribute the
fixes, rather than to maintain a fork.

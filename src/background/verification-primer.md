# A Formal-Verification Primer for Kernel Developers

This chapter is a self-contained crash course.
It introduces exactly the concepts the rest of the book relies on, and no more.
If you already know what a verification condition, a loop invariant, and a refinement type are,
skip to [Panics in Rust](panics-in-rust.md).

## What "formally verified" means

Testing runs a program on *some* inputs and checks the outcomes.
Formal verification establishes a property for *all* inputs, all interleavings, and all
executions, by mathematical reasoning that a machine checks.

Three ingredients are always present:

1. **A program semantics** — a mathematical account of what the code does.
   In this book the semantics is that of Rust's MIR (the compiler's mid-level IR),
   which is where bounds checks, `unwrap` failures, and all other panics are explicit.
2. **A specification** — the property to establish.
   Ours is fixed once and for all: *the panic handler is unreachable*.
3. **A proof** that the semantics satisfies the specification, checked by a tool
   rather than by a human.

The tool that checks the proof, together with everything else one must believe for the
conclusion to hold, is the **trusted computing base (TCB)**.
A verification effort is only as good as its TCB is small and its assumptions are explicit.
[Trust and the TCB](../design/trust.md) lists ours exhaustively.

## Soundness, completeness, and why verifiers say "no" to correct code

A verifier answers "verified" or "cannot verify".

* A verifier is **sound** if "verified" implies the property really holds.
  Soundness is non-negotiable: an unsound verifier provides no assurance.
* A verifier is **complete** if it verifies every program that satisfies the property.
  No verifier for an interesting property of a Turing-complete language is both sound,
  complete, and always terminating (Rice's theorem).
  Every practical tool therefore gives up completeness: it sometimes rejects correct code.

A rejection that is not a real bug is a **false alarm**.
False alarms are resolved by giving the verifier more information (an *annotation*) or by
restructuring the code so that its correctness becomes evident.
The practical quality of a verification approach is determined almost entirely by
*how often* false alarms occur and *how cheap* they are to resolve.
Most of this book is about driving that cost down, and about delegating what remains to
AI agents without having to trust them.

## Three families of techniques

```mermaid
flowchart LR
    A[Abstract interpretation<br/>and effect analysis] --- B[Model checking<br/>and symbolic execution] --- C[Deductive verification<br/>and type-based verification]
    A -. "fully automatic,<br/>coarse" .-> A
    C -. "needs annotations,<br/>precise, modular" .-> C
```

**Abstract interpretation and effect systems** run the program on abstract values
(for example "an integer in `[0, 63]`", or just "this function may panic")
and compute a fixpoint.
They are fully automatic and scale to millions of lines, but they are imprecise:
each analysis tracks a fixed, usually simple, class of facts.
The Rust borrow checker is an analysis of this kind; so is the "may this function sleep?"
analysis used to find sleep-in-atomic-context bugs.

**Model checking and symbolic execution** enumerate executions, usually up to a bound,
encoding them into a logical formula that a solver examines.
They are precise and need no annotations, but they do not scale to whole kernels:
loops must be unrolled, the environment must be stubbed, and the cost grows quickly with
program size. [Kani](https://github.com/model-checking/kani) is the main Rust tool of this family.

**Deductive verification** proves each function *separately* against a contract
(precondition and postcondition), using the contracts — not the bodies — of the functions it calls.
This **modularity** is what makes it scale: the cost of verifying a function is independent of
the size of the program.
The price is that contracts and loop invariants must be written down.
[Verus](https://github.com/verus-lang/verus), [Creusot](https://github.com/creusot-rs/creusot),
[Prusti](https://github.com/viperproject/prusti-dev), and
[Flux](https://github.com/flux-rs/flux) belong to this family.

The approach proposed in this book combines the first and the third family:
a cheap whole-program effect analysis disposes of every function that cannot reach a panic
site at all (about a third of the core kernel, by our measurement on the compiled image),
and modular deductive reasoning is spent only on the functions where a panic site exists.

## Contracts: preconditions, postconditions, and modular reasoning

Consider:

```rust
fn get(table: &[u32], i: usize) -> u32 {
    table[i]          // panics if i >= table.len()
}
```

Whether `get` panics depends on its callers.
A **precondition** records what `get` requires of them:

```text
requires  i < table.len()
```

Verification now splits into two independent obligations:

* *inside* `get`: assuming the precondition, prove that `table[i]` is in bounds — immediate;
* *at each call site*: prove that the arguments satisfy the precondition.

A **postcondition** is the dual: a fact the function guarantees about its result,
which callers may then assume. For example, `fn len(&self) -> usize` on a non-empty
collection could promise `ensures result > 0`, which lets a caller divide by it.

Preconditions and postconditions together form the function's **contract**.
The crucial property is **modularity**:
callers are checked against the contract, never against the body.
Changing a function body without changing its contract cannot invalidate any proof elsewhere.
For a kernel that changes daily, this is what makes verification maintainable.
The property belongs to *declared* contracts. Where a tool infers a summary from a
function's body (the effects described below), a change to the body can change the
summary, and with it the proofs of callers.

For panic freedom there is an especially simple and important special case of a contract,
the **panic effect**:

* "this function never panics" (no precondition needed), or
* "this function does not panic *if* `P` holds of its arguments".

Entry points of the kernel (system call handlers, interrupt handlers, kernel threads)
receive arbitrary values from user space and devices.
They therefore must have the first, unconditional kind of contract;
all conditional contracts must be discharged somewhere between an entry point and the panic site.

## Verification conditions and SMT solvers

A person reads `if table.len() > 0 { get(table, 0) }` and sees at once that the call is
fine. A tool cannot "see" anything. It has to derive the same conclusion mechanically,
and it does so in two steps: it turns each thing to be proved into a logical formula,
and it hands the formula to a solver. The formula is called a
**verification condition (VC)**. Every VC has the same shape:

```text
what is known at this point of the program   ⟹   what must hold here
```

Three examples, all calling the `get` above, whose precondition is `i < table.len()`.

**A VC that is trivially true.**

```rust
fn first_or_zero(table: &[u32]) -> u32 {
    if table.len() > 0 { get(table, 0) } else { 0 }
}
```

At the call, the tool knows one thing: we are inside the `if`, so `table.len() > 0`.
What must hold is `get`'s precondition with `0` substituted for `i`: `0 < table.len()`.
Writing `len` for `table.len()`, the VC is

```text
for all len:  (len > 0)  ⟹  (0 < len)
```

The two sides say the same thing, so this VC is trivial, and that is typical: most VCs
of a real program are this easy. The left side came from the `if`, the right side from
the contract of `get`; the tool produced both without understanding either, and the
solver confirms that the first implies the second.

**A VC that needs some arithmetic.**

```rust
fn middle_or_zero(table: &[u32]) -> u32 {
    if table.len() > 0 { get(table, table.len() / 2) } else { 0 }
}
```

The known fact is the same. The required fact is now `len / 2 < len`:

```text
for all len:  (len > 0)  ⟹  (len / 2 < len)
```

This is true, and it takes a little reasoning about division to see it. The solver does
that reasoning.

**A VC that is false.**

```rust
fn last(table: &[u32]) -> u32 {
    get(table, table.len() - 1)
}
```

Nothing is known at the call, because there is no `if`. The required fact is
`len - 1 < len`:

```text
for all len:  (len - 1 < len)
```

This fails for `len = 0`: in a release build `0 - 1` wraps around to the largest
`usize`, which is not smaller than 0. The solver finds this value, the VC is rejected,
and the verifier reports an error at the call. The error is a real bug: `last` panics
on an empty table.

So a verifier's answer for a function is the answer to a list of such formulas, one for
each place where something must hold: each call with a precondition, each index, each
division. If all are true for all values, the function is verified. If one is not,
the verifier points at the place it came from.

VCs are checked by an **SMT solver** (Satisfiability Modulo Theories; Z3 is the best
known). The solver does not try all values. It searches for one assignment of values
that makes the left side true and the right side false, a *counterexample*, and it can
show when none exists.
How reliably it answers depends on what the formula contains.
If the formula uses only comparisons, addition, and multiplication or division by
constants, as the examples above do, the solver always answers, typically in
milliseconds.
(Such formulas are called *quantifier-free*: the "for all" in front is the only one,
and none appears inside.)
If the formula has a "for all" inside it ("every element of this array is positive")
or multiplies two unknowns, there is no such guarantee: the solver may time out, or
succeed on one run and fail on the next ("proof instability").

This distinction drives a major design choice in this book.
We deliberately choose a verifier whose VCs are almost always of the first kind,
because predictability matters more than raw expressive power when the proof effort is to be
automated across a 140 KLoC code base that changes continuously.

## Invariants

Three kinds of invariants appear constantly.

**Loop invariants.**
To verify a loop without unrolling it, the verifier needs a fact that holds on entry and is
preserved by every iteration:

```rust
let mut i = 0;
while i < v.len() {   // invariant: i <= v.len()
    sum += v[i];
    i += 1;
}
```

Some tools require the programmer to write loop invariants.
Others *infer* them (see liquid types below).

**Type (data-structure) invariants.**
A fact that holds of every value of a type, at least whenever the value is observable from
outside the module that defines it:

```rust
pub struct SigNum { sig_num: u8 }       // invariant: 1 <= sig_num <= 64
```

A type invariant is established by constructors, preserved by methods that mutate the value,
and may be *assumed* by everyone who receives a value of the type.
Because Rust's privacy rules limit who can touch the field, checking the invariant is a
*module-local* task — exactly like checking that `unsafe` code is encapsulated soundly.

**Lock and shared-state invariants.**
A type invariant on the data inside a `Mutex<T>`, a `SpinLock<T>`, or an atomic.
This is how facts about shared mutable state survive concurrency, and it deserves its own section.

## Concurrency: why safe Rust makes it tractable

Reasoning about concurrent C code is notoriously hard, because any thread may modify any
memory at any time.
Verifiers for C kernels resort to heavyweight concurrent separation logics.

Safe Rust is different in a way that verification can exploit directly:

* A `&mut T` is exclusive. While a function holds one, *no other thread and no other alias*
  can observe or change the referent. Sequential reasoning about the referent is sound.
* A `&T` to a type without interior mutability is immutable. Facts about it stay true.
* Shared mutable state exists only behind **interior-mutability primitives**
  (`Mutex`, `SpinLock`, `RwLock`, atomics, `RefCell`, `Once`, RCU cells).

Therefore the only place where another thread can invalidate what the verifier knows is at
the interface of those primitives, and there a simple discipline suffices:

> Associate an invariant with the *content type* `T` of the primitive.
> Whoever obtains access (for example by locking) may assume the invariant;
> whoever writes must re-establish it before access ends.
> Nothing else may be assumed about the content across two separate accesses.

This is the classic "lock invariant" rule, known since monitors. In Rust a *user* of the
rule needs no special logic: it is a type invariant on the content, checked at every
write the verifier sees. The rule is sound only if the writes the verifier does *not*
see also respect it. Those are the writes made inside library code (the lock itself, a
`Vec`, `mem::take`) and values created outside the checked code, and making sure of them
takes explicit side conditions, which [Soundness Hardening](../design/hardening.md)
lists.
The rule also has a pleasant consequence for kernel code:
a proof that relies on a fact read under one critical section and used in a *later* critical
section will be rejected — and such code has a time-of-check-to-time-of-use race that could
really panic.

The assumption stated in the task — *no undefined behavior, thanks to the soundness of
OSTD's safe API* — is precisely what licenses this style of reasoning for a kernel.
Data races are undefined behavior; they are ruled out.
[Soundness under concurrency](../design/concurrency.md) makes the argument precise.

## Refinement types

A **refinement type** is an ordinary type together with a logical predicate that constrains
its values:

```text
usize{v: v < 64}              an index that is less than 64
&[u8][n]                      a slice whose length is exactly n
Option<T>[true]               an Option that is known to be Some
```

Refinement types turn contracts into *types*:

```rust
#[spec(fn(table: &[u32][@n], i: usize{i < n}) -> u32)]
fn get(table: &[u32], i: usize) -> u32 { table[i] }
```

reads "for any length `n`, given a slice of length `n` and an index below `n`, return a `u32`".
The precondition has become the type of `i`.

### Reading a Flux annotation

The examples in this book use Flux's notation, which has two forms that look alike and
mean different things.

| Notation | Reads as | Explanation |
|---|---|---|
| `usize{v: v < 64}` | "some `usize` below 64" | An **existential** refinement: `v` names the value, the predicate constrains it. Nothing more is known about which value it is. |
| `&[u8][n]`, `Vec<T>[n]` | "a slice of length exactly `n`" | An **index**: a logical value attached to the type. For a slice or vector it is the length, for an integer the integer itself, for `Option` whether it is `Some`. In this book "index" in this sense is always the *refinement index*; an array index is called a position or subscript where the two could be confused. |
| `[@n]` | "whatever the length is, call it `n`" | A **binder**: it introduces the name `n` for the rest of the signature. |
| `i32[n]` → `i32[n + 1]` | "returns the argument plus one" | Indices relate inputs to outputs. |
| `#[refined_by(len: int)]` on a struct | "values of this type have an index `len`" | Declares which logical values a user-defined type exposes. |
| `#[field(usize[len])]` | "this field holds exactly `len`" | Ties a field to the struct's index. |
| `#[field(usize{v: v > 0})]`, `#[invariant(len > 0)]` | "this always holds" | A **type invariant**: assumed whenever a value of the type is read, checked whenever one is built or a field is assigned. |

Take the signal-number type used throughout the book:

```rust
struct SigNum(#[field(u8{v: 1 <= v && v <= 64})] u8);

#[sig(fn(&SigNum) -> usize{v: v < 64})]
fn index(&self) -> usize { (self.0 - 1) as usize }
```

The field annotation says that every `SigNum` holds a number from 1 to 64. Every
constructor must show it; every reader may assume it. The signature of `index` promises a
result below 64, which the checker proves from the field's range. A caller can then use
the result as a position in a 64-element array without a run-time check failing.

Three more terms appear in diagnostics and in later chapters.
A **place** is a location the checker tracks: a local variable, a field, the target of a
`Box` or of an exclusive reference.
A **strong update** changes the *type* of a place, as when `x: usize[3]` becomes
`usize[4]` after `x += 1`; it is possible only where the place cannot be seen by anyone
else.
A struct value is normally **folded**: known only by its type and invariant. Assigning to
one of its fields **unfolds** it, the invariant is suspended while the fields are
updated one by one, and it is checked again when the value is folded, which happens
before anyone else can see it. The diagnostic "type invariant may not hold (when place
is folded)" means that this check failed.

Why prefer this formulation over free-form pre- and postconditions?

1. **Refinements compose with the type structure.**
   `Vec<usize{v: v < 64}>` states "every element is below 64" with no quantifier;
   `SpinLock<Table>` where `Table` has refined fields states a lock invariant with no new concept.
   The properties that prevent panics are overwhelmingly of this shape:
   ranges, lengths, non-emptiness, non-zero-ness, "is `Some`", "is this variant".
2. **Refinements can be inferred.**
   This is the single most important practical point and the subject of the next section.
3. **The logic stays quantifier-free**, hence predictable for the solver.

## Liquid types: inference instead of annotation

*Liquid types* (Logically Qualified Data Types) are refinement types whose predicates are
drawn from a quantifier-free logic, with the unknown predicates left as *variables* to be solved for.
The verifier:

1. assigns an unknown predicate `κ` to every place where a refinement is needed but not written
   (local variables, loop heads, closure parameters, instantiations of generic types);
2. generates constraints of the form `assumptions ⟹ κᵢ(…)` and `κᵢ(…) ∧ … ⟹ goal`
   — so-called *constrained Horn clauses*: implications in which the unknowns appear on
   both sides;
3. solves for the `κ`s by a fixpoint computation backed by the SMT solver: each `κ`
   starts as the conjunction of all candidate predicates, and candidates are dropped
   until every constraint holds.

The effect is that **loop invariants and the types of local variables are inferred**;
the human (or agent) writes refinements only at *function signatures* and *data-type
definitions*. In the loop example above, the invariant `i <= v.len()` is found automatically.

Inference has a limit worth knowing. The candidate predicates, called **qualifiers**, are
built from a fixed set of templates (comparisons between two variables, between a
variable and a constant, and so on). An invariant that no template produces is not
found, and the proof fails although the code is correct. The remedy is to write the
missing qualifier by hand. This is rare, and it happened in the first crate we verified.

Function signatures are deliberately *not* inferred across function boundaries:
that would destroy modularity and scalability.
Instead, an unannotated function gets the trivial signature in which nothing is known about
its arguments and nothing is promised about its result.
This is sound and makes the approach **gradual**:
one can run the verifier on an entirely unannotated crate and get a meaningful list of the
panic sites that cannot be discharged by local reasoning alone.

[Flux](https://github.com/flux-rs/flux), the tool this design builds on, is a liquid-type
checker for Rust that operates on MIR as a compiler plugin.

## Effects and whole-program analysis

Not every fact is best expressed as a contract.
"Function `f` never reaches a panic" is a property of `f` *and everything it calls*.
If no function in the call tree of `f` contains a panic site at all, there is nothing to prove,
and a simple traversal of the call graph establishes the fact.
Such a summary — one bit per function, computed as a fixpoint over the call graph —
is called an **effect**.
Effect inference is fully automatic and linear in program size.
Its price is the loss of modularity mentioned above: the summary of a function depends
on the bodies of everything it calls. A design that leans on inferred effects has to
say where they are pinned down by declarations.

Two things make effects subtle in Rust and shape the design:

* **Generics.** `fn apply<F: Fn()>(f: F)` panics if `f` does. The effect must be computed per
  *monomorphic instance*, or be expressed as "does not panic if `F` does not".
* **Dynamic dispatch.** A call through `dyn Trait` or a function pointer can reach any
  implementation. The effect must be part of the *trait's* contract, and every implementation
  must be checked against it.

## Ghost state

Sometimes the reason a panic cannot happen is not visible in any runtime value.
"`Task::current()` returns `Some` because we are in task context" and
"this global was initialised during boot" are examples.
Verifiers handle such facts with **ghost state**: specification-only variables that are
updated alongside the real program, can be mentioned in contracts, and are erased at
compile time.
[Ghost context](../design/ghost-context.md) introduces a restricted, thread-local or monotonic
form of ghost state that needs no reasoning about interleavings and can be inferred like an effect.

## Trusted annotations and how verification efforts quietly fail

Every verifier has escape hatches:
`assume(P)`, `#[trusted]`, externally specified functions whose bodies are not checked.
They are necessary — the contract of a hardware instruction or of a library compiled
elsewhere has to come from somewhere — and they are the principal way in which a
"verified" system turns out not to be.

A kernel maintainer who reviews a trust ledger needs to know what each of Flux's does to
a proof.

| Annotation | What the verifier does | What you are trusting |
|---|---|---|
| `#[trusted]` on a function | uses its signature at every call; does not check its body | that the body satisfies the signature, including "does not panic" |
| `#[ignore]` on an item or module | does not look at it at all | everything about it; calls into it are treated by its contract or as "may panic" |
| `#[opaque]` on a type | hides the fields; the type's index is whatever the trusted functions around it say | that those functions maintain the meaning of the index |
| `#[extern_spec]` | attaches a signature to a function or type of *another* crate | that the other crate's code satisfies it; nothing checks this |
| `#[assume_parametric(T)]` | lets a refinement on the type argument `T` pass through the function unchanged: a `Vec<usize{v: v > 0}>` stays one after `push` | that the function never *creates* a `T`. It is false for anything that calls `T::default()` or a hand-written `clone`, and a false one makes the verifier accept a program that divides by zero |
| `-Finclude`, `--only-check`, per-item options | restricts or changes what is checked | everything left out; a filtered run is not a proof of the crate |

The last two rows are easy to overlook because they do not look like assumptions.

A credible verification approach therefore must

* **enumerate** every trusted item mechanically,
* keep the set **small and stable**,
* subject it to **independent validation** (review, testing, a second tool), and
* make it **impossible to add to silently**, especially when annotations are written by agents.

This is the role of the *trust ledger* described in [Trust and the TCB](../design/trust.md).

## Vocabulary cheat sheet

| Term | Meaning in this book |
|---|---|
| Fatal sink | One of the few functions and instructions in which every panic ends: the panic entry points, an abort, a designated OSTD stop. |
| Panic site | A program point from which a sink can be reached: a compiler-inserted check or a call to a function that may panic. |
| Obligation | The proposition "the failure edge of this panic site is never taken" — the `unwrap` always finds `Some`, the index is always in bounds — to be proved. |
| Contract | A function's precondition, postcondition, and panic effect. |
| Invariant | A fact maintained by a loop, a data type, or lock-protected state. |
| Refinement type | A type plus a predicate on its values. |
| Index | A logical value attached to a type (`Vec<T>[n]`: the length). Not an array subscript. |
| Fold / unfold | Treating a struct as one value with its invariant / as separate fields with the invariant suspended. |
| Qualifier | A candidate predicate from which inference assembles invariants. |
| Parametric | Of a generic function: it handles values of a type parameter without creating or inspecting them. |
| Liquid inference | Automatic solving for unwritten refinements inside a function body. |
| Effect | A per-function summary computed over the call graph (e.g. "never panics"). |
| VC | Verification condition: the logical formula sent to the SMT solver. |
| Sound | "Verified" implies the property holds. |
| False alarm | A rejection of code that is actually correct. |
| TCB | Everything that must be trusted for the final theorem to hold. |
| Trusted item | A contract or assumption that the verifier accepts without proof. |

# Motivation

## From "no undefined behavior" to "no panics"

Asterinas is a framekernel.
All `unsafe` Rust is confined to OSTD, a small framework crate with a safe API;
the rest of the kernel — everything under `kernel/` — is written in safe Rust.
The soundness of OSTD's API is the only thing that must be established for the whole kernel
to be free of undefined behavior (UB), and that one crate is audited extensively and is being
formally verified.

Memory safety, however, is bought partly with a different currency.
Wherever C would corrupt memory, safe Rust **panics**:
an out-of-bounds index, an `unwrap` of `None`, a division by zero, a `RefCell` borrowed twice.
A Rust kernel without UB is not a kernel without those bugs.
It is a kernel in which those bugs are *fail-stop*.

Fail-stop is the right default for a general-purpose system.
It is not good enough for the settings Asterinas increasingly targets —
autonomous vehicles, robots and other embodied-AI platforms, confidential-computing
infrastructure — where "the kernel stopped" is itself the hazard.
In Asterinas a panic either powers the machine off (the default) or unwinds and abandons a
kernel thread mid-operation, leaving the kernel's logical invariants in an unknown state
([details](background/panics-in-rust.md#what-a-panic-does-in-asterinas)).

The question this design answers is therefore:

> **Given that the kernel has no undefined behavior, can we *prove* that it never panics —
> for all inputs, on all interleavings — and can we keep that proof alive as the kernel evolves?**

## Why this is hard

**The property is not confined.**
For UB, the framekernel architecture shrinks the proof obligation to one crate.
For panics there is no such luck.
Any line of safe Rust can panic, and `kernel/core/src` alone has 767 files and 141 KLoC.
Our census ([Panics in Rust](background/panics-in-rust.md#how-many-are-there)) finds roughly
two thousand syntactic panic sites in non-test code of the core kernel, and several thousand
panic call sites in the optimised kernel image.

**Panic sites are not exceptional code.**
One might hope that most functions are trivially panic-free and that a few hot spots need
attention.
The data says otherwise: in the release kernel binary, 61% of the functions belonging to the
core kernel can reach a panic through direct calls alone.
Panic freedom of a kernel is a whole-program property that touches most of the code.

**The reasons are not local.**
A typical `unwrap()` in kernel code is not guarded by an `if` two lines above.
It is justified by an invariant of a data structure, by what a lock protects, by which boot
phase has completed, by the dynamic type behind a trait object, or by an ownership relation
between kernel objects. Proving it requires stating that invariant somewhere.

**The code is concurrent, idiomatic, and changes daily.**
The kernel is multi-threaded and SMP, with interrupts.
It uses traits and trait objects pervasively, closures, iterators, generics, interior mutability,
reference counting, procedural macros.
A verification approach that needs the code rewritten in a restricted dialect, or that needs
a verification expert for every pull request, will not survive contact with the project.

## Why it is nevertheless tractable — and why now

Four observations make us believe that panic freedom for a kernel of this size is within
reach today. Together they shape the whole design.

**1. No UB makes modular reasoning sound.**
In safe Rust a `&mut T` is exclusive and shared mutation happens only through a small set
of interior-mutability primitives.
Facts about data can therefore be attached to *types*
and remain valid under arbitrary preemption and parallelism,
without the user of the method writing a concurrent program logic.
(The method's own soundness rests on a short list of trusted statements about those
primitives and about library code, which the design enumerates.)
The framekernel's guarantee is not only a safety property of its own;
it is the foundation that makes verifying the safe part cheap.
This is the precise sense in which "the convenience of no UBs" can be cashed in.

**2. Panic freedom needs no top-level functional specification.**
Verifying that a file system is *correct* requires someone to say what correct means.
Verifying that it does not panic does not: the theorem is the same one line for every
function in the kernel.
The proof still needs a fragment of functional correctness, exactly the fragment that
panic conditions depend on. For most sites it is shallow: a range, a non-empty list. For
a few it is deep: "a set bit in the bitmap means the corresponding queue is non-empty",
"this comparison is a total order". Both of the subsystems we brought to zero needed
facts of the second kind.
All intermediate annotations — preconditions, invariants — are *lemmas* whose only purpose is
to make the proof go through.
If a lemma is wrong, the proof fails; it cannot make the final theorem false, provided
the lemma is of a form the verifier checks and the gate's conditions hold
([The Agentic Proof Loop](design/agents.md#why-panic-freedom-suits-agents)).
This changes the economics of annotation completely (observation 4).

**3. The needed facts are shallow, and shallow facts can be inferred.**
The predicates that rule out panics are overwhelmingly simple:
"this index is below that length", "this divisor is non-zero", "this option is `Some`",
"this value is in `1..=64`".
Refinement types express exactly such facts, in a quantifier-free logic, and
*liquid type inference* derives most of them automatically inside function bodies.
A mature implementation for Rust now exists (Flux), it has a dedicated whole-crate
*no-panic* mode, and it has been applied to an embedded OS kernel before.

**4. AI agents can write lemmas, and a verifier can keep them honest.**
Because of observation 2, the annotations do not need to be reviewed for *intent*:
a sound checker accepts them only if they are true and sufficient.
An agent can therefore be given a failing obligation and iterate — propose an invariant,
run the verifier, read the error — without a human in the loop,
provided the process makes it impossible to cheat
(by assuming the conclusion, by trusting unchecked code, or by changing what the code does).
Human attention is reserved for a small, explicit, mechanically enumerated set of trusted
assumptions.

## What we propose

We call the approach **Stoic** (a stoic kernel does not panic).
It consists of

* a precise, compiler-derived **definition** of panic freedom and a complete **ledger** of
  proof obligations;
* a **verifier**: Flux in no-panic mode, with wrapping-sound arithmetic, hardened and extended
  where our experiments found gaps;
* a **contract library** stating when functions of `core`, `alloc`, and OSTD panic;
* a **catalog** that maps every class of justification found in the kernel to a proof technique:
  *refinements for values*, *effects for context*, and *types for structure*;
* an **agentic proof loop** with mechanical safeguards, so that the proof effort is automated
  and its trusted base stays small and visible;
* an independent **binary-level audit** that cross-checks, on the artifact that actually boots,
  that no panic site was left out of the proof.

## Goals

The design is judged against four criteria.

| Criterion | What it means here |
|---|---|
| **Automated** | Proof effort is carried by inference and by agents. Human input is limited to reviewing a short list of trusted assumptions and deciding policy questions. |
| **Expressive** | Real `kernel/core/src` code is verified as written: traits and trait objects, generics, closures, locks, `Arc`/`Weak`, interior mutability. Changes to kernel code are limited to annotations and to refactorings that are idiomatic Rust in their own right. |
| **Systematic** | Panic sources are enumerated from the compiler's IR, not from a list of APIs. Every class of justification has a designated technique, and we argue that the classes are exhaustive. |
| **Sound** | "Verified" implies that the panic handler is unreachable, under explicit assumptions. Everything trusted is enumerated. |

## Non-goals and assumptions

This design is concerned with *how to verify* panic freedom, not with fixing the panics that
the kernel currently contains; those are for kernel developers to fix, and the verifier will
find them. We adopt the assumptions given in the task statement:

* **No UB.** OSTD's safe API is sound.
* **The Rust compiler is correct.**
* **Memory is abundant.** Allocation failure is out of scope; fallible allocation can be
  introduced systematically and separately.
* **No stack overflow.** Maximum stack usage can be bounded by a separate static analysis.
* **Release builds.** Integer overflow does not panic (it wraps).

The scope of the prototypes is the core kernel, `kernel/core/src`.
Its complexity is representative of the rest of `kernel/`.
Functional correctness, liveness (termination, deadlock freedom), and timing are out of scope.

## Why it matters beyond the theorem

* **Bugs found on the way.** The verifier's errors are, with a useful hit rate, real bugs:
  input-dependent panics, time-of-check-to-time-of-use races, arithmetic that wraps.
  The prototypes already surfaced several ([Suspected panics found](appendix/findings.md)).
* **Invariants become documentation that cannot rot.**
  Every `unwrap()` that survives verification is accompanied by a machine-checked statement of
  why it is safe.
* **A smaller, faster kernel.**
  A proved-unreachable panic path is dead code: bounds checks, formatting machinery,
  and unwinding tables that a release kernel carries today could eventually be elided
  ([Research agenda](discussion/research.md)).
* **A template.** Nothing here is specific to Asterinas beyond the framekernel premise.
  Any large body of safe Rust on top of a sound foundation can use the same method.

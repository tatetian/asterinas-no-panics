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
In Asterinas a panic powers the machine off
([details](background/panics-in-rust.md#what-a-panic-does-in-asterinas)).

**Why not recover from the panic instead?**
The obvious alternative is to unwind the stack, end the thread or process that panicked,
and keep the kernel running. It looks far cheaper than anything in this book, so we
tested it on the Asterinas kernel before proposing more. Recovery of this kind does not
make prevention unnecessary, for four reasons.

* *Unwinding returns control, not state.* It releases the locks of a function that
  panicked half-way through an update, and hands the half-updated data to everyone else.
  We made a rename panic between its two steps: the kernel carried on, and the file was
  in neither directory. We made the first of three expired timers panic: the kernel
  carried on, and the three sleeping processes slept past their deadline until we
  killed them.
* *Some panics cannot be recovered.* A panic that escapes a destructor while the stack
  is being unwound ends the kernel, by a rule of the language. So does a panic that
  reaches code which cannot be unwound through, such as the kernel's interrupt entry.
* *Recovery contains a failure; it does not avoid one.* When a panic in a system call is
  recovered, the process that made the request is killed. That is better than stopping
  the machine if the process is expendable. For the systems this work targets, it may
  be the one that matters.
* *Unwinding is paid for all the time.* In our builds the kernel image was 20% larger,
  `getppid` (a system call that does almost nothing) took several percent longer, and
  one boot function reserved five times the stack, so that the kernel no longer booted
  with its release stack size.

The chapter [Recover from Panics, or Prevent Them?](background/recover-or-prevent.md)
gives the argument, the measurements, and their limits, including the case for a more
careful, selective recovery, which we did not build. Its conclusions are that prevention
remains necessary, and that the unfinished recovery mode in today's Asterinas should be
removed.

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
The few verification terms used here are explained in the
[primer](background/verification-primer.md) of the next chapter; each is linked where it first appears.

**1. No UB lets us reason about one function at a time.**
In safe Rust a `&mut T` is exclusive, and shared data can change only through a small
set of primitives: locks, atomics, cells.
A fact about a piece of data can therefore be attached to its *type*.
Every piece of code that writes the data must keep the fact true, so every piece of code
that reads it may rely on the fact, whatever other threads do in between.
Nobody has to reason about thread interleavings
([primer](background/verification-primer.md#concurrency-why-safe-rust-makes-it-tractable)).
(The argument itself rests on a short list of trusted statements about those
primitives and about library code, which the design enumerates.)
The framekernel's guarantee is not only a safety property of its own;
it is the foundation that makes verifying the safe part cheap.
This is the precise sense in which "the convenience of no UBs" can be cashed in.

**2. Nobody has to write down what the kernel is supposed to do.**
Verifying that a file system is *correct* requires someone to say what correct means.
Verifying that it does not panic does not: the statement to prove is the same one line
for every function in the kernel.
The proof still needs to know some of what the code does, exactly the part that
panic conditions depend on. For most panic sites that part is simple: a range, a
non-empty list. For a few it is not: "a set bit in the bitmap means the corresponding
queue is non-empty", "this comparison is a total order". Both subsystems in our
experiments needed facts of the second kind.
The annotations a proof needs along the way are
[preconditions and invariants](background/verification-primer.md#contracts-preconditions-postconditions-and-modular-reasoning):
intermediate facts whose only purpose is to make the proof go through.
If such a fact is wrong, the verifier rejects it and the proof fails. A wrong
annotation cannot make the kernel look panic-free when it is not, provided the
annotation is of a kind the verifier checks and does not change the program
([The Agentic Proof Loop](design/agents.md#why-panic-freedom-suits-agents)).
This changes the economics of annotation completely (observation 4).

**3. The needed facts are simple, and a tool can find simple facts by itself.**
The conditions that rule out panics are overwhelmingly simple:
"this index is below that length", "this divisor is non-zero", "this option is `Some`",
"this value is in `1..=64`".
Two things follow from that.

* Such a condition can be attached to a Rust type and checked at compile time:
  not just "a `usize`" but "a `usize` below the length of this slice".
  A type with a condition attached is called a *refinement type*
  ([primer](background/verification-primer.md#refinement-types)).
* Because the conditions are simple comparisons between a few values, a tool can work
  out most of them inside a function body without help. The programmer writes
  conditions only on some function signatures and struct fields. This is called
  *liquid type inference* ([primer](background/verification-primer.md#liquid-types-inference-instead-of-annotation)).

Flux is a tool for Rust that does both. It has a *no-panic* mode, in which a whole
crate is checked for panics, and it has been applied to an embedded OS kernel before.

**4. AI agents can write the annotations, and a verifier can keep them honest.**
Because of observation 2, nobody needs to review an annotation to see whether it says
what was intended: a correct checker accepts it only if it is true and sufficient.
An agent can therefore be given a place the verifier could not prove and iterate —
propose an invariant, run the verifier, read the error — without a human in the loop,
provided the process makes it impossible to cheat
(by assuming the conclusion, by trusting unchecked code, or by changing what the code does).
Human attention is reserved for a small, explicit, mechanically enumerated set of trusted
assumptions.

## What we propose

We call the approach **Stoic** (a stoic kernel does not panic).
It consists of

* a precise **definition** of panic freedom, derived from what the compiler generates,
  and a complete **ledger**: the list of every place in the kernel that must be proved
  not to panic;
* a **verifier**: Flux in no-panic mode, set to treat integer overflow as wrap-around
  (which is what a release kernel does), with the holes our experiments found closed;
* a **contract library** stating when functions of `core`, `alloc`, and OSTD panic;
* a **catalog** that maps every kind of reason found in the kernel to a proof technique:
  conditions on types for facts about values, a call-graph analysis for facts about the
  execution context, and Rust's own types for facts about how objects are linked;
* an **agentic proof loop** with mechanical safeguards, so that the proof effort is automated
  and the set of things that must be trusted stays small and visible;
* an independent **binary-level audit** that cross-checks, on the artifact that actually boots,
  that no panic site was left out of the proof.

## Goals

The design is judged against four criteria.

| Criterion | What it means here |
|---|---|
| **Automated** | Proof effort is carried by inference and by agents. Human input is limited to reviewing a short list of trusted assumptions and deciding policy questions. |
| **Expressive** | Real `kernel/core/src` code is verified as written: traits and trait objects, generics, closures, locks, `Arc`/`Weak`, interior mutability. Changes to kernel code are limited to annotations and to refactorings that are idiomatic Rust in their own right. |
| **Systematic** | Panic sources are enumerated from the compiler's intermediate representation of the code, not from a list of APIs. Every kind of reason why a site cannot panic has a designated technique, and we argue that the kinds cover all cases. |
| **Sound** | If the method says "verified", the panic handler really is unreachable, under explicit assumptions ([primer](background/verification-primer.md#soundness-completeness-and-why-verifiers-say-no-to-correct-code)). Everything trusted is enumerated. |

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
  The prototypes already surfaced several ([Findings](appendix/findings.md)).
* **Invariants become documentation that cannot rot.**
  Every `unwrap()` that survives verification is accompanied by a machine-checked statement of
  why it is safe.
* **A smaller, faster kernel.**
  A proved-unreachable panic path is dead code: bounds checks, formatting machinery,
  and unwinding tables that a release kernel carries today could eventually be elided
  ([Research agenda](discussion/research.md)).
* **A template.** Nothing here is specific to Asterinas beyond the framekernel premise.
  Any large body of safe Rust on top of a sound foundation can use the same method.

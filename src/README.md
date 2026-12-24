# Stoic: Proving Panic Freedom for the Asterinas Kernel

> *A design document, backed by prototypes.*

Asterinas is a Linux-compatible kernel written in Rust on the *framekernel* architecture:
all `unsafe` code is confined to a small framework, OSTD, and the rest of the kernel —
most of its code — is written in safe Rust. Soundness of OSTD therefore gives the whole
kernel freedom from undefined behavior.

This document asks what comes next:

> **Given no undefined behavior, how can we ensure that the kernel never panics?**

It proposes **Stoic**[^name], an approach for *formally proving* that no execution of the
Asterinas kernel reaches the panic handler, designed for a code base of hundreds of
thousands of lines that changes every day, and for a world in which most of the proof work
is done by AI agents.

## The proposal in brief

* **One property, fixed in advance.** Every panic in Rust ends in one function.
  "No panic" is the unreachability of that function from every entry point of the kernel
  image — a property that needs no functional specification of the kernel.
* **One verifier, extended.** [Flux](https://github.com/flux-rs/flux), a refinement type
  checker for Rust, in whole-crate no-panic mode with wrapping-aware arithmetic.
  It is modular, infers most local facts, and works on unmodified Rust.
* **Three kinds of facts, three techniques.** The core kernel's hand-written code
  contains about 1,300 explicit panic sites (`unwrap`, indexing, `assert!`, and the
  like). In a classified sample of 165 of them, the fact that keeps the site from firing
  is about *values* in 53% of the cases, and about the execution *context* or the
  *structure* of the object graph in 44% (±6 points; the two halves are of similar size).
  Stoic uses refinement types for the first, inferred effects ("ghost context") for the
  second, and Rust's own types for the third.
* **Agents write the proofs; a deterministic gate keeps them honest.**
  Because the property is fixed, an annotation an agent writes is a lemma the verifier
  checks, provided it is one of the checked forms and does not change the program the
  verifier sees; the gate enforces both. What must be trusted is listed in a ledger that
  agents cannot extend unnoticed.
* **Module by module, against a ledger.** A module is *closed relative to its trust
  ledger* when its own obligations are proved and everything it assumes about its
  callees and its context is a categorised record of that ledger. The kernel is verified
  when the trust ledger contains only the standing assumptions.
* **A second view.** The source-level proof is cross-checked for coverage by an audit of
  the compiled kernel image.

## What the prototypes showed

In one sentence: the approach works on real kernel code — agents brought two subsystems
of the core kernel, about 1,500 lines each, to the point where the verifier reports no
diagnostic, relative to explicit lists of assumptions (for the scheduler: 11 context
conditions and 145 directly used library and OSTD contracts), and seeded defects in
them are caught — and the verifier it builds on is not yet sound enough, nor its
contract library complete or validated enough, to turn that into a theorem about the
kernel. No part of the kernel has been verified in the sense of the
[theorem](overview/theorem.md).

{{#include appendix/generated/status-table-root.md}}

## How to read this book

| If you want… | Read |
|---|---|
| the case for the project | [Motivation](motivation.md) |
| enough formal-verification background to follow the rest | [A Formal-Verification Primer for Kernel Developers](background/verification-primer.md) |
| to see why real kernel code does not panic, with examples | [Motivating Examples](background/motivating-examples.md) |
| the design on a few pages | [Design Overview](overview/README.md) |
| the precise claim and its assumptions | [The Theorem and Its Assumptions](overview/theorem.md) |
| the component you care about | [Detailed Design](design/README.md) |
| what does not work | [Limitations](discussion/limitations.md) |
| the data | [Appendix](appendix/README.md) |

The book is written for kernel developers. It assumes familiarity with Rust and operating
systems, and none with formal verification.

## Scope and status

The design targets the *core kernel*, `kernel/core/src`, and states what extends to the rest
of the image. It is a design, not a completed verification: the prototypes exercise each
component on real code, at whole-kernel scale where the question is scalability and on
individual modules where the question is proof effort. No kernel source was changed;
all experiments ran on copies, and the patches they produced are kept with the prototypes.

The design was revised after an external review that found three errors of substance:
the theorem did not follow from its stated premises, the gate that keeps agents honest
could be passed with a change that made the verifier check a different program, and the
rule for invariants of shared data rested on unstated assumptions about library code.
Each was confirmed, two of them with a program that today's verifier accepts and that
panics when run ([Soundness Hardening](design/hardening.md#refinement-layer-probes)).
The fixes are specified in this revision and are not implemented.

[^name]: The Stoics held that one should be unperturbed by whatever happens.
A kernel that cannot panic is unperturbed by construction.

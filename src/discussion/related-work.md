# Related Work

## Absence of run-time errors as a verification target

Proving that a program cannot fail at run time, without proving what it computes, is an
established middle ground between testing and full functional verification.

* **Astrée** proved the absence of run-time errors in Airbus flight-control software by
  abstract interpretation, with no false alarms after domain-specific tuning. It set the
  standard for the property and showed that it is tractable on embedded control code.
* **SPARK/Ada** defines a ladder of assurance levels in which "absence of run-time errors"
  (AoRTE, the *Silver* level) sits between data-flow correctness and functional proof, and
  is the level routinely targeted in industrial practice. Stoic aims at the Rust analogue
  of SPARK Silver for an operating-system kernel.
* For C, **Frama-C** (the Eva and WP plug-ins) and **Polyspace** address the same property.

What distinguishes our setting is the combination of heap-allocated, shared, concurrently
accessed state with a language whose type system already rules out the worst
(memory errors, data races). The latter is what makes the former tractable.

## Verified operating-system kernels

**seL4**, **CertiKOS**, and their successors prove functional correctness, of which panic
freedom is a corollary, for kernels of roughly ten thousand lines, at a cost of many
person-years of interactive proof. **Hyperkernel** and **Serval** reach push-button
verification by restricting kernels to finite interfaces. Rust-based verified systems —
**Atmosphere**, **VeriSMo**, **Anvil**, and OSTD's own verification, built with Verus;
earlier **Verve** and **Ironclad** in other languages — target components of comparable size.

Stoic differs in ambition along both axes: a *much weaker* property, on a *much larger*
code base (the Linux-ABI-compatible part of a general-purpose kernel), with code that was
not written to be verified.

Closest in spirit and tooling is **TickTock**, which verified process isolation in the Tock
embedded kernel using Flux: about 3.5 KLoC of annotations for 22 KLoC of Rust, checked in
half a minute, and several isolation bugs found. It is the strongest existing evidence
that refinement types scale to production kernel code with a tolerable annotation ratio.
Stoic adopts the same verifier for a different property and a kernel roughly an order of
magnitude larger, and adds what that change of scale and property requires:
a whole-image closure argument, ghost context, and the agent-driven process.

## Verification tools for Rust

The [tool landscape](../background/tool-landscape.md) chapter compares them for this task.
In brief:

* **Liquid types** [1] introduced refinement types whose predicates are inferred by
  predicate abstraction over a set of qualifiers; **LiquidHaskell** [2] made them a
  practical tool. The interaction of refinements with overloading that those systems
  had to resolve for type classes is the parametricity question of
  [Soundness Hardening](../design/hardening.md#rules-for-the-refinement-layer): a
  refinement on a type argument survives a call only if the callee cannot manufacture
  values of that type.
* **Flux** [3] introduced liquid types for Rust, exploiting ownership to obtain strong updates
  and to avoid heavyweight program logics. Its no-panic mode and effect inference are recent
  additions on which this design builds.
* **RustHorn** [4] and **Thrust** [5] verify Rust programs by reduction to constrained
  Horn clauses, the same solving technology under a different front end; Thrust is a
  refinement type system with prophecies for mutable borrows. Neither has a panic-effect
  mode or has been run at this scale, and both would face the same library and
  context questions.
* **Verus** [6], **Creusot** [7], and **Prusti** [8] are deductive verifiers with rich specification
  languages. Prusti notably checks absence of panics by default without annotations, in the
  same spirit as this work, but on a more restricted language fragment.
* **Kani** is a bounded model checker; **Aeneas** and **hax** translate Rust to proof
  assistants.
* **RustBelt** [9], **RustHornBelt** [10], and **RefinedRust** [11] provide foundational semantic models
  of Rust's type system in separation logic. RustBelt proves the soundness of `Mutex`,
  `RwLock`, `Cell`, and `RefCell` with the content type's predicate as the invariant,
  which is the semantic core of the invariant rule used here; RefinedRust adds
  refinements on that foundation. They are the right setting in which to
  formalise the interference-freedom argument of [Concurrency](../design/concurrency.md)
  for Flux's rules.
* The effort to **verify the Rust standard library** (contracts and harnesses for `core`
  and `alloc`, chiefly with Kani, with other tools including Flux participating) is a
  natural source and sink for the `core`/`alloc` contract library.

## Invariants for shared state

The rule that carries this design's concurrency argument is old. A **monitor** [12]
associates an invariant with the data it protects; **Owicki and Gries** [13] gave the
proof rule for critical regions with a resource invariant; **concurrent separation
logic** [14] made the invariant a resource that is acquired and released with the
lock. **VCC** [15] is the closest precedent in systems verification: it attached
invariants to types in concurrent C and reduced the verification of a hypervisor to
sequential, invariant-based reasoning. What safe Rust adds is that the *admissibility*
of this reasoning (no access outside the lock, no aliasing of exclusive references)
is established by the language and need not be proved program by program.

**Rely–guarantee** reasoning [16] and its circular assume–guarantee forms [17] are the
background for closing modules relative to a ledger: for safety properties, components
may assume each other's guarantees. Our contribution there is bookkeeping (categories,
owners, staleness), not logic.

**Monotonic state** in F\* [18], where a stable predicate is *witnessed* once and
*recalled* later, and persistent or monotone ghost state in **Iris** [19] are the
proof-theoretic versions of "once initialised, always initialised". The `init`
component of [Ghost Context](../design/ghost-context.md) is that idea with the
witnessing inferred.

## Trusting specifications and tools

An empirical study of bugs in verified distributed systems [20] found them at the
boundary: in specifications, in the verifier, and in the shim to unverified code. That
is where this project found its own (three false contracts, a parametricity annotation
with no check, a gate that compared the wrong programs), and it is the argument for
making the trust ledger a first-class artefact. **IronSpec** [21] applies mutation
testing to specifications, which is the technique our gate needs for contracts and for
annotations. Verifiers increasingly ship an audit of assumptions (`dafny audit`
lists every assumed or unverified declaration); the trust ledger is the same idea with
categories, owners, and a discharge plan.

## Fail-stop or keep going

Linux discourages `BUG_ON` in favour of `WARN_ON` and an error return: a kernel that
keeps running with a warning is preferred to one that stops. This design takes the
opposite default for facts it cannot prove (a stop is visible; silent handling of a
broken invariant is not) and requires an explicit record for every place where the
proof effort replaces a stop by handling. **Theseus** [22] and **RedLeaf** [23] take a
third route: they make a Rust kernel *recover* from a panic in one component by
unwinding and restarting it. Recovery and panic freedom are complementary; neither
makes the other unnecessary.

## Panic avoidance in Rust practice

* **Lints**: Clippy's restriction group (`unwrap_used`, `indexing_slicing`, …).
* **Link-time checks**: the `no-panic` crate and similar techniques that fail the build
  when a panic path survives optimisation.
* **Measurements.** Work on shrinking embedded Rust binaries for Tock [24] measured how
  much of an image is panic machinery and what removing it saves; it is the closest
  precedent for our binary census and bears on proof-directed check elision.
* **Rust for Linux** adopts conventions rather than proofs: fallible allocation,
  `build_assert!` for conditions the optimiser must resolve, and a strong norm against
  panicking.
* **Language proposals** for effect annotations (`nopanic`, effect generics) recur in the
  Rust community without a concrete design having been adopted.

Stoic can be seen as taking the lint-level intuition ("this `unwrap` is fine") seriously
enough to check it.

## Context-sensitive kernel rules

* **Sleep in atomic context.** Linux checks it dynamically (`might_sleep`, and `lockdep`
  for lock ordering and context); static tools
  include Sparse's context annotations, DSAC-style analyses for C drivers, and, for Rust,
  **klint**, which tracks the preemption count at compile time with optional per-function
  annotations. Our `atomic` ghost component is the same analysis, placed in a framework
  that also feeds refinement checking.
* **Initialisation order.** Linux orders initialisation by initcall levels and relies on
  convention; object-initialisation checkers for Scala and static-initialisation analyses
  for C++ address the language-level analogue.
* **Typestate and capability patterns** in Rust (session types, token-passing, "ghost of
  departed proofs" style branded types) make context a first-class value. Asterinas's
  `Context` argument is an instance; the catalog prefers it wherever it is available.

The novelty claimed in [Ghost Context](../design/ghost-context.md) is the combination:
one inferred effect mechanism, restricted to monotone and thread-local state (a
restriction that is itself known, see above), with declared bounds on interfaces and
results exposed as hypotheses to a modular type checker.

## Effects and refinement types

Effect systems (from FX and Koka to algebraic effects) and their inference are classical.
Liquid Effects [25] and related work combine refinements with effects for concurrency;
typestate-oriented programming and "ghost state" in program logics provide the other
ingredients. We use only the simplest instances — powerset lattices over a call graph —
because that is all the kernel's context facts need.

## AI-assisted verification

Using language models to write proofs has moved from interactive theorem proving to
program verifiers: **AutoVerus** [26] and similar systems orchestrate agents that propose
invariants and repair proofs against the verifier's feedback, reporting high success rates
on benchmark-sized tasks. The lesson generally drawn is that models are effective when a
sound checker closes the loop.

Stoic's contribution in this direction is not a proof-synthesis technique but a *problem
formulation* that fits it: a fixed top-level specification, so that everything a model
writes is a checked lemma; a taxonomy that turns each failure into a typed work item; and
mechanical gates (trust ledger, an allow-list of annotation forms, MIR and binary
identity) intended to make unsupervised operation safe on a production code base. The
intention has not been tested adversarially.

## References

Only works the text relies on for a specific claim are listed. Systems named without a
number (seL4, CertiKOS, Hyperkernel, Serval, TickTock, Astrée, SPARK, Kani, klint, and
others) are identified well enough by name.

1. P. Rondon, M. Kawaguchi, R. Jhala. *Liquid Types.* PLDI 2008.
2. N. Vazou, E. Seidel, R. Jhala, D. Vytiniotis, S. Peyton Jones. *Refinement Types for Haskell.* ICFP 2014.
3. N. Lehmann, A. Geller, N. Vazou, R. Jhala. *Flux: Liquid Types for Rust.* PLDI 2023.
4. Y. Matsushita, T. Tsukada, N. Kobayashi. *RustHorn: CHC-based Verification for Rust Programs.* ESOP 2020.
5. S. Ogawa, T. Sekiyama, H. Unno. *Thrust: A Prophecy-based Refinement Type System for Rust.* PLDI 2025.
6. A. Lattuada et al. *Verus: Verifying Rust Programs using Linear Ghost Types.* OOPSLA 2023.
7. X. Denis, J.-H. Jourdan, C. Marché. *Creusot: A Foundry for the Deductive Verification of Rust Programs.* ICFEM 2022.
8. V. Astrauskas, P. Müller, F. Poli, A. Summers. *Leveraging Rust Types for Modular Specification and Verification.* OOPSLA 2019.
9. R. Jung, J.-H. Jourdan, R. Krebbers, D. Dreyer. *RustBelt: Securing the Foundations of the Rust Programming Language.* POPL 2018.
10. Y. Matsushita, X. Denis, J.-H. Jourdan, D. Dreyer. *RustHornBelt: A Semantic Foundation for Functional Verification of Rust Programs with Unsafe Code.* PLDI 2022.
11. L. Gäher, M. Sammler, R. Jung, R. Krebbers, D. Dreyer. *RefinedRust: A Type System for High-Assurance Verification of Rust Programs.* PLDI 2024.
12. C. A. R. Hoare. *Monitors: An Operating System Structuring Concept.* Communications of the ACM, 1974.
13. S. Owicki, D. Gries. *An Axiomatic Proof Technique for Parallel Programs.* Acta Informatica, 1976.
14. P. O'Hearn. *Resources, Concurrency and Local Reasoning.* Theoretical Computer Science, 2007.
15. E. Cohen et al. *VCC: A Practical System for Verifying Concurrent C.* TPHOLs 2009.
16. C. B. Jones. *Tentative Steps Toward a Development Method for Interfering Programs.* ACM TOPLAS, 1983.
17. M. Abadi, L. Lamport. *Conjoining Specifications.* ACM TOPLAS, 1995.
18. D. Ahman et al. *Recalling a Witness: Foundations and Applications of Monotonic State.* POPL 2018.
19. R. Jung, R. Krebbers, J.-H. Jourdan, A. Bizjak, L. Birkedal, D. Dreyer. *Iris from the Ground Up.* Journal of Functional Programming, 2018.
20. P. Fonseca, K. Zhang, X. Wang, A. Krishnamurthy. *An Empirical Study on the Correctness of Formally Verified Distributed Systems.* EuroSys 2017.
21. E. Goldweber et al. *IronSpec: Increasing the Reliability of Formal Specifications.* OSDI 2024.
22. K. Boos, N. Liyanage, R. Ijaz, L. Zhong. *Theseus: An Experiment in Operating System Structure and State Management.* OSDI 2020.
23. V. Narayanan et al. *RedLeaf: Isolation and Communication in a Safe Operating System.* OSDI 2020.
24. H. Ayers et al. *Tighten Rust's Belt: Shrinking Embedded Rust Binaries.* LCTES 2022.
25. M. Kawaguchi, P. Rondon, A. Bakst, R. Jhala. *Deterministic Parallelism via Liquid Effects.* PLDI 2012.
26. C. Yang et al. *AutoVerus: Automated Proof Generation for Rust Code.* OOPSLA 2025.

The list was written from memory and has not been checked against the publications;
titles and venues should be verified before any of it is cited elsewhere.

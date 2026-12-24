# Alternatives Considered

The [tool landscape](../background/tool-landscape.md) compares verification tools.
This chapter is about *design* alternatives: other ways the problem could have been
approached, and why we did not choose them. Several are complementary to Stoic and have a
place in the design.

## Alt-1. Ban the syntax: lints instead of proofs

*Idea.* Enable Clippy's restriction lints (`unwrap_used`, `expect_used`,
`indexing_slicing`, `panic`, `arithmetic_side_effects`, …) and forbid panicking constructs
in the kernel. Every `unwrap` becomes a `?` or an explicit error path; every `a[i]` becomes
`a.get(i)`.

*Assessment.* It is simple, tool-independent, and partly right — for unvalidated input,
returning an error *is* the right fix. As a general strategy it fails on three counts:

* It is **not sound**. Lints see syntax. They do not see panics inside callees
  (`Vec::remove`, `split_at`, `RefCell::borrow_mut`, `Duration` arithmetic, OSTD functions),
  through trait objects, or in destructors.
* It **converts panics into error paths that cannot happen**. With about 1,300 sites, of
  which the census judged 96% unreachable, the kernel would gain over a thousand branches
  that are dead, untestable, and must still propagate *something*. The caller has to handle
  an error that signals a broken internal invariant; in practice it will be logged and
  ignored, or bubble up to user space as a spurious `EINVAL`.
  A latent bug then manifests as wrong behaviour instead of a stop.
* It **loses the information**. An `unwrap` documents a belief. The design here keeps the
  belief and checks it.

*Role in Stoic.* The lints are a useful *triage signal* for agents, and banning specific
constructs is reasonable policy at trust boundaries (system call argument parsing).

## Alt-2. Trust the optimiser: link-time panic detection

*Idea.* The technique of the `no-panic` crate: make every panic path reference an undefined
symbol, so that linking fails unless the optimiser removed all of them.

*Assessment.* Attractive because it checks the final binary and needs no verifier.
The binary audit quantifies why it cannot be the method: after full optimisation, 36% of
`aster_core` functions still contain a panic call. The optimiser has no access to type
invariants, lock invariants, or context, and its success varies with inlining heuristics
and compiler versions — a proof that breaks when a function grows past an inlining
threshold is not a proof.

*Role in Stoic.* The same idea, turned from a gate into an observation, *is* the binary
audit; and with proof-directed elision it could become the gate for verified functions.

## Alt-3. Whole-program abstract interpretation

*Idea.* A static analyser in the tradition of Astrée, which proved the absence of run-time
errors in avionics C code: compute an over-approximation of all reachable states by
abstract interpretation; no annotations.

*Assessment.* It has the best automation story — in principle zero annotations — and
industrial precedent for exactly this property. The obstacles are specific to the target:

* The successes are on **embedded control code**: no dynamic allocation, no recursion,
  static task structure. A kernel is the opposite: heap-allocated object graphs,
  reference counting, pervasive dynamic dispatch, unbounded concurrency.
* The dominant justifications here are **type and lock invariants** (J4, J5) and
  **object-graph structure** (J7). Inferring a relational invariant of a heap data
  structure shared between threads is the hard problem of the field. Precision collapses,
  and a single lost invariant produces alarms at every use.
* **No modularity**: every change re-analyses the kernel, and a false alarm can only be
  fixed by tuning the analyser, not by stating a fact.
* **No Rust tool** of this kind is maintained at the required level (MIRAI was the closest).

*Role in Stoic.* The parts of the problem where whole-program inference shines are done
that way: panic effects and ghost context are abstract interpretations over the call graph
with trivially small domains.

## Alt-4. Bounded model checking (Kani)

*Idea.* Kani compiles MIR to a bit-precise model and checks, per harness, that no panic is
reachable within given bounds.

*Assessment.* Strengths: finds real panics with counterexamples; bit-precise, so wrapping
and masking are exact; handles `unsafe`. Weaknesses for this purpose: proofs are per
harness and bounded (loops and data structures need unwinding bounds or manual contracts);
no support for concurrency; cost grows quickly with the size of the code under a harness.
It cannot establish a universal property of a 140 KLoC crate.

*Role in Stoic.* Three places: validating conditional contracts in the contract library
against the real `core`/`alloc` code; producing **witnesses** for escalated sites
(a concrete input that makes an `unwrap` fire is the best possible bug report);
and checking small bit-twiddling functions that the refinement checker handles poorly.

## Alt-5. A foundational program logic for the whole kernel (Verus, Creusot, Coq-based tools)

*Idea.* Use a full deductive verifier — the same class of tool that is being used for OSTD —
for the kernel too, and prove panic freedom as the weakest functional specification.

*Assessment.* These tools are strictly more expressive than refinement types, and for a
component whose *functional* correctness matters, they are the right choice.
For panic freedom of the whole kernel they are the wrong trade:

* **Annotation burden.** Without inference, every loop needs an invariant and every function
  on a path needs a contract. Published proof-to-code ratios for verified systems code in
  such tools are well above 1:1; for a property as shallow as panic freedom over 140 KLoC,
  this is the difference between an overlay and a rewrite.
* **Library coverage and idiom support.** In our pattern suite, Verus verified 11 of 20
  kernel panic patterns; the other nine were blocked by missing support or specifications
  for `RefCell`, `Any`, `Weak`, `Mutex`, statics with interior mutability, and formatting
  ([Pattern suite](../appendix/pattern-suite.md)). These are not exotic in a kernel.
  Verus's own model for shared mutable state (ghost permissions and tokens) is powerful but
  requires code to be written for it.
* **Code must be written in the tool's dialect.** Of the 11 verified patterns, one verified
  with annotations alone; seven needed ghost proof code or changes to the executable code;
  three needed additional trusted library contracts. None verified as-is.
* **Solver unpredictability.** Quantified verification conditions bring instability that
  agents can work around but that makes CI gating harder.
* **Whole-crate panic freedom needs configuration.** In verified Verus code every
  panicking operation carries a precondition, so panic freedom of verified functions is
  what Verus proves. As measured, default contracts permit unwinding, and the stronger
  no-unwind mode has gaps in the bundled library specifications; a caller dropping a
  value with a panicking destructor was accepted. Flux in its default mode has the same
  kind of gap, and we score the two tools alike on this point.

*Role in Stoic.* OSTD's verification (in Verus) and Stoic meet at OSTD's API: its panic
contracts should be exported from the Verus specifications. Selected kernel data structures
with intricate invariants may warrant a deeper proof in such a tool, exported to Stoic as a
contract.

## Alt-6. Translate to a proof assistant (Aeneas, hax)

*Idea.* Translate safe Rust into a pure functional program in Lean, Coq, or F\*, where a
panic becomes an error value, and prove that the error is never returned.

*Assessment.* Offers the strongest foundations (a small proof kernel). The translations
target a functional subset: interior mutability, trait objects, and concurrency — the bulk
of kernel idiom — are outside it or modelled axiomatically. Proofs are interactive;
agents are improving at them, but the gap to push-button SMT on kernel-sized code is large.

## Alt-7. Design a new verifier

*Idea.* Build a tool specialised in panic freedom: effect inference, refinement checking,
and ghost context in one purpose-built analyser.

*Assessment.* A refinement type checker that is faithful to Rust's ownership rules,
supports traits, closures, and generics, and has usable diagnostics is years of work.
Flux already is one, and its no-panic mode — however young — demonstrates that its authors
aim at the same property. The parts that are new in this design (hardening rules, ghost
context, guards as places, dynamic-type indices) are additive.
A new tool would spend its first years re-reaching Flux's baseline.

The task statement explicitly allows inventing a tool. We invent the smallest thing that
is missing.

## Alt-8. Change the language: an effect system for panics in Rust

*Idea.* `fn f() nopanic`, checked by the compiler, as periodically discussed in the Rust
community.

*Assessment.* It would be the ideal carrier for the *unconditional* part of the property
and would make the contract library's tier 0–1 unnecessary. It does not exist, and an
effect system alone cannot discharge conditional panics (`unwrap` on a value that is
`Some`): the interesting cases need the value reasoning that refinement types provide.
Flux's `no_panic`/`no_panic_if` is such an effect system, implemented outside the language.

## Alt-9. Tolerate panics: recovery instead of prevention

*Idea.* Accept that panics happen and contain them: unwind the stack, kill the offending
thread or process, and keep the kernel running. Asterinas has an unfinished mechanism of
this kind, which is switched off in the source.

*Assessment.* This is the alternative a kernel developer thinks of first, so it has its
own chapter, [Recover from Panics, or Prevent Them?](../background/recover-or-prevent.md),
and its own experiment ([Appendix J](../appendix/unwinding.md)). In short:

* unwinding releases the locks of a function that panicked in the middle of an update,
  and so exposes half-updated data. In the experiment a file ended up in neither of two
  directories, and three processes slept past their deadline;
* a panic that escapes a destructor during unwinding, or that reaches code which cannot
  be unwound through, ends the kernel anyway;
* when a panic in a system call is recovered, the process that made the request is
  killed. That contains the failure and does not avoid it;
* it is not free: in our builds the kernel image was 20% larger, a minimal system call
  took several percent longer, and the kernel needed larger stacks to boot.

Recovery and prevention do not exclude each other, and a recovery limited to regions
designed for it could have value while the proofs are incomplete. We did not build or
evaluate one.

*Role in Stoic.* None. Stoic does not rely on recovery. We recommend removing the
unfinished mechanism, so that the kernel has one behaviour on panic: report and stop.

## Alt-10. Start from the binary

*Idea.* Verify the machine code or LLVM IR rather than MIR, removing the compiler from the
TCB.

*Assessment.* The facts that discharge panics are type-level and are gone by then.
Stoic keeps the source-level proof and adds the binary-level *audit* as the check on the
compilation path.

## Summary

| Alternative | Sound | Scales | Automated | Expressive | Verdict |
|---|---|---|---|---|---|
| Alt-1 Lint bans | no | yes | yes | — | policy at boundaries; triage signal |
| Alt-2 Link-time detection | yes (when it passes) | yes | yes | no | basis of the audit |
| Alt-3 Abstract interpretation | yes | not for heap + concurrency | yes | limited by invariant inference | used for effects only |
| Alt-4 Bounded model checking | within bounds | no | harness-level | yes, bit-precise | contracts, witnesses |
| Alt-5 Full deductive verification | yes | modular but costly | low without inference | high, in its dialect | OSTD; selected structures |
| Alt-6 Proof-assistant translation | yes, foundational | no | low | functional subset | not used |
| Alt-7 New tool | — | — | — | — | not justified |
| Alt-8 Language effect | partial | yes | yes | unconditional only | does not exist |
| Alt-9 Recovery | n/a | yes | yes | n/a | not a substitute; measured in Appendix J |
| **Stoic** | modulo trust ledger | yes, modular | inference + agents | idiomatic Rust; limits stated | proposed |

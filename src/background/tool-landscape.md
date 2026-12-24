# The Tool Landscape

The task asks to "pick or extend an existing formal verification tool or invent a new one,
which should be capable of verifying a huge Rust codebase".
This chapter surveys the candidates, derives selection criteria from the problem,
and reports two experiments that informed the choice:
a suite of twenty kernel panic patterns attempted in the two strongest candidates,
and a run of the chosen tool over the entire core kernel.

## What the problem demands of a tool

From the four stop criteria and the nature of kernel code:

| # | Requirement | Why |
|---|---|---|
| Q1 | **Sound for all inputs and interleavings** — a proof, not a search | "Sound" |
| Q2 | **Modular**: each function checked against callees' contracts | 140 KLoC in `kernel/core` alone; daily changes; CI |
| Q3 | **Inference** of local facts and loop invariants | "Automated": annotations per function, not per line |
| Q4 | **Works on unmodified, idiomatic Rust**: traits, generics, closures, trait objects, `Arc`, interior mutability | "Expressive" |
| Q5 | **Panic freedom as a first-class property**, including panics in callees | the property itself |
| Q6 | **Cross-crate specifications** for code the kernel does not own | `core`, `alloc`, OSTD |
| Q7 | **Faithful to the compiled program**: same compiler front end, release semantics | "Sound"; assumption A5 |
| Q8 | **Predictable solver behaviour** | agents and CI need stable feedback |
| Q9 | **Maintained**, tracking current nightly Rust | Asterinas uses nightly features |

## Candidates

| Tool | Technique | Annotations | Q1 | Q2 | Q3 | Q4 | Q5 | Notes |
|---|---|---|:--:|:--:|:--:|:--:|:--:|---|
| **Flux** | liquid refinement types on MIR | signatures and type definitions; locals inferred | ✔ | ✔ | ✔ | ◐ | ✔ | has a whole-crate no-panic mode |
| **Verus** | SMT-based deductive verification, ghost code | contracts, loop invariants, proofs | ✔ | ✔ | ✘ | ◐ | ✔ | used for OSTD; very expressive |
| **Creusot** | deductive, via Why3 | contracts, loop invariants | ✔ | ✔ | ✘ | ◐ | ✔ | strong on functional correctness |
| **Prusti** | deductive, via Viper | none needed for panic freedom in simple code | ✔ | ✔ | ◐ | ✘ | ✔ | restricted Rust fragment; slower; less active |
| **Kani** | bounded model checking | per-harness | ◐ | ✘ | — | ✔ | ✔ | bit-precise; bounded; no concurrency |
| **Aeneas / hax** | translation to Lean, Coq, F\* | interactive proofs | ✔ | ✔ | ✘ | ✘ | ◐ | functional subset of Rust |
| **MIRAI** | abstract interpretation | few | ◐ | ◐ | ✔ | ◐ | ✔ | unmaintained |
| **Clippy lints** | syntactic | none | ✘ | — | — | ✔ | ✘ | forbids constructs; proves nothing |
| **`no-panic` crate** | link-time check after optimisation | none | ✔ | ✘ | ✔ | ✔ | ✔ | depends on the optimiser |
| **klint** | compile-time preemption-count tracking | few | ◐ | ✔ | ✔ | ✔ | ✘ | one context property only |

✔ meets the requirement, ◐ partially, ✘ does not.
On Q5, Flux and Verus are scored alike. In verified Verus code every panicking
operation carries a precondition, as in Flux's no-panic mode, and both have the same
kind of gap: a destructor defined in unverified code is not followed.

Two candidates meet the non-negotiable requirements Q1 and Q2 and are actively developed
against current Rust: **Flux** and **Verus**. We examined both hands-on.

### Flux

Flux adds *refinements* to Rust types — `i32{v: v > 0}`, `Vec<T>[n]` — and checks them with
a liquid type system: refinements are drawn from a decidable logic, and those of local
variables and loop heads are *inferred* by solving Horn constraints
([Primer](verification-primer.md#refinement-types)).
It is a `rustc` plugin operating on MIR, so it sees exactly the compiler's view of the
program. Specifications are attributes on ordinary Rust; the code compiles unchanged
without Flux.

For this task, three features matter most:

* a **no-panic mode**, which turns "this function never panics" into something the tool
  checks ([described below](#fluxs-no-panic-mode));
* **modular checking through traits**, including trait objects;
* a **lazy overflow mode** that models wrapping arithmetic soundly without demanding
  overflow proofs.

Flux has been used to verify isolation properties of the Tock embedded kernel
([Related Work](../discussion/related-work.md)), which is evidence both for its
applicability to kernel code and for the annotation overhead being tolerable.
That work proved that processes cannot reach each other's memory. It did not prove that
Tock never panics, and it did not use the no-panic mode.

Its weaknesses, as found in our experiments: the no-panic mode is young and has soundness
gaps; library specifications are thin; some Rust constructs crash the tool;
facts that are not about values need encodings or extensions.

### Flux's no-panic mode

The design leans on this one feature more than on any other, so this section says what
it is and how much is known about it.

Flux was built to check facts that someone wrote on a signature, such as "this index is
below the length of that slice". That alone does not give panic freedom. If a function
calls a library function that may panic, and nothing is written on that library
function, the call is accepted.

The no-panic mode adds the missing rule. It has two parts.

* **A mark.** A function can be marked `no_panic`, meaning "this never panics". Inside a
  marked function, Flux requires every call to go to a function that also never panics.
  The callee qualifies if it carries the mark itself, if it carries a conditional mark
  (`no_panic_if`) whose condition holds at this call, or if Flux can work out the answer
  on its own.
* **A way to work it out.** Most functions the kernel calls are small library functions
  that nobody will ever annotate. For these, Flux reads the callee's compiled body and
  the bodies of everything it calls in turn. It accepts the callee if it finds nothing
  beneath it that could panic: no call to a panic function, no check inserted by the
  compiler, no call whose target it cannot determine. This walk does no reasoning about
  values. A bounds check counts as a possible panic even where it can never fail.

The checks in a function's *own* body, such as an index or a division, are not part of
the mode. The ordinary refinement check handles them and must prove that each one
cannot fail.

**Whole-crate** refers to a switch in the crate's manifest, `no-panic = true`, that puts
the mark on every function of the crate at once. The claim is then about the crate and
not about selected functions: nothing in it panics, as long as everything it calls
outside itself passes one of the two tests above.

**How much is known about it.** Less than about the rest of Flux, and the choice of tool
should be read with that in mind.

* It is not what Flux is known for. The published work on Flux, the Tock result
  included, is about other properties. We know of no published proof that used the
  no-panic mode, on a kernel or on anything else. The Flux manual describes the switch
  in two sentences.
* The evidence for it is therefore our own, and it is mixed. The mode processed the whole
  core kernel and rejected every panicking variant in the pattern suite. Our probes also
  found cases it accepts wrongly: a panic in a destructor from another crate, a call
  through a function pointer, a coroutine
  ([Hardening](../design/hardening.md#effect-layer-probes)).
* Later, the ring-buffer case study found a defect in the walk itself. With the kernel's
  build settings it ignored the compiler-inserted checks inside library functions, so a
  library function that divides or indexes was taken to be panic-free
  ([Findings G.14](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored)).
  The probes had missed it because they were not run with those settings.

**Why choose Flux all the same.** The choice is of the engine underneath, not of this
layer.

* The expensive part of a verifier is reading real Rust as the compiler sees it,
  inferring the facts that hold inside loops, and solving the resulting conditions
  quickly. That part of Flux is published, has been used on a production kernel, and is
  what no other candidate offers at this annotation cost.
* The no-panic layer on top is small and simple: the walk is a few hundred lines of Rust,
  and the rule at call sites is one more condition in the checker. A kernel project can read
  all of it, test it and repair it. The defect above was repaired by changing one arm
  of one `match`.
* The alternatives are worse on the points that cannot be repaired cheaply. Verus has no
  such gap at call sites, because every call from verified code needs a specification,
  but it asks for hand-written loop invariants, and in the experiment below it could not
  handle nine of twenty kernel idioms. Writing a new tool would mean rebuilding the
  engine.

The design does not take the mode's word for anything. Each kind of construct it must
handle has a probe that it has to reject, each contract is tested by removing it, the
verdicts on the case-study crate were compared with execution, and the binary audit
looks at the compiled image independently
([Trust and the TCB](../design/trust.md)).

### Verus

Verus is a deductive verifier with a Rust-embedded specification language, ghost and proof
code, and linear ghost resources for reasoning about shared state.
It is the tool behind OSTD's verification and several verified systems.
Specifications and loop invariants are written by hand; code is placed in a `verus!` block
or annotated with attribute syntax; anything called from verified code needs a
specification.

It can express far more than Flux — full functional correctness, protocols on shared
state — and for that reason asks far more of the author.

## Experiment 1: twenty kernel panic patterns

We distilled twenty recurring panic patterns from `kernel/core/src` into small
self-contained Rust files, each with a *good* variant (cannot panic, for the reason the
kernel relies on) and *bad* variants (can panic; each demonstrated by a test).
The patterns span all justification classes
([Motivating Examples](motivating-examples.md)).
An agent then attempted to prove each good variant panic-free in Flux, and another in Verus,
while every bad variant had to be rejected.
Details are in the [appendix](../appendix/pattern-suite.md).

| Outcome for the good variant | Flux | Verus |
|---|:--:|:--:|
| Verified, no newly trusted function bodies | **11** | **8** |
| — of which verified without touching the code at all | 1 | 0 |
| Verified only with explicitly trusted adapter functions | 7 | 3 |
| Not verified | 2 | 9 |
| Bad variants rejected | 41 of 41 | 41 of 41 (18 at the front end, before any proof) |

These are operational results and not statements about what either tool can express:
one agent run per tool, on patterns that the same pipeline distilled from idioms Flux
can parse. A Verus expert, or patterns written for Verus, would shift the numbers.

What the experiment shows:

**Flux gets further on kernel idioms.**
The nine patterns Verus could not handle involve `RefCell`, `dyn Any`, `Weak`, `Mutex`,
once-initialised statics, thread-local state, and formatting — constructs the bundled
Verus library does not specify or the tool does not accept in the form the kernel uses.
Flux, checking ordinary MIR, takes these constructs as input without requiring the program
to be rewritten in a verification dialect; where it fails, it is mostly because a *fact*
is missing. Not always: the suite and the whole-crate trial also hit internal errors on
some constructs (unsizing to trait objects, certain associated types).
In both columns, "no newly trusted bodies" does not mean "no assumptions": contracts for
library functions (bundled with the tool or added by the experiment) are assumed in every
row.

**Both need the library.**
In both tools, the most frequent obstacle was not logic but a missing contract for a
standard-library function (`Range::next`, `Vec::push`, `u32::ilog2`, `copy_from_slice`).
Many of the code changes in the Flux column — `for` loops rewritten as `while`, iterator
chains as explicit loops — would be unnecessary with a complete contract library.
This is the single most important engineering finding of the experiment and the reason the
contract library is a first-class component of the design.

**Context and structure need more than value refinements.**
The patterns Flux did not verify are *sleep in atomic mode* (context) and *formatting*
(library effects). The ones that needed trusted adapters are concentrated in J5–J7:
lifecycle options, `Weak` back-pointers, once-initialisation, `RefCell` borrows, locked
collections. In each case the agent found that the least intrusive sound solution was a
*typed refactoring* (pass the `&Context`, take `&Arc<Self>`, keep the reference returned by
initialisation), and that tokens or flags introduced only for the proof were either
insufficient or unsound. These observations shaped the "effects for context" and
"types for structure" pillars.

**Both tools accept a panic in an external destructor.**
A function that drops a value whose `Drop` implementation — defined in another, unverified
crate — panics is accepted by Flux in no-panic mode and by Verus. Neither result is a
logical error in the tools' core; both are gaps in what is *checked*.
For a property that must hold of a whole image, such gaps are decisive, and closing them
is part of the design ([Hardening](../design/hardening.md)).

## Experiment 2: Flux on the whole core kernel

The second question is scale. We ran Flux in whole-crate no-panic mode on `aster-core`,
unmodified apart from enabling the tool, for the real bare-metal target and with no
contracts beyond what Flux infers.

{{#include ../appendix/generated/flux-trial-summary.md}}

Two conclusions:

* **Processing the crate is not the bottleneck.** A crate of 140 KLoC is processed in
  minutes on a workstation, function by function, with a long tail of a few expensive
  bodies. This run loads no contracts, and a third of the bodies fail early, which is
  cheap; with a partial contract library the same crate takes 7.5 to 10.5 minutes. The
  cost of a fully annotated kernel is an extrapolation we have not made.
* **The error list is dominated by missing contracts, not by kernel logic.**
  The bulk of the diagnostics are calls to functions outside the crate about which the
  verifier knows nothing — many of which *never* panic (a log-level check, a guard
  dereference, `Arc::clone`). The residue that reflects real obligations is of the same
  order as the number of panic sites the binary audit finds in `aster-core` functions.

The run also exposed robustness problems: a small number of items had to be excluded
because the tool crashed on them. They are listed in the
[appendix](../appendix/flux-trial.md) with reproducers.

## Decision

We choose **Flux** as the verification engine, and extend it.

| Requirement | Flux today | Planned |
|---|---|---|
| Q1 Sound | gaps in drop glue, function pointers, coroutines; built-in checks in library bodies ignored (patched, G.14) | closed by hardening (E1) |
| Q2 Modular | yes | — |
| Q3 Inference | yes | — |
| Q4 Idiomatic Rust | accepts it; proofs often need rewrites for lack of contracts; some crashes | contract library (E2); robustness (E6); guards as places (E4) |
| Q5 Panic freedom | whole-crate mode; young, with no published use | ledger output (E7); probes and tests of the mode itself |
| Q6 Cross-crate specs | host `std` only | `no_std` contract crates (E2) |
| Q7 Faithful | MIR-level; lazy overflow | binary audit as cross-check |
| Q8 Predictable | decidable logic; rare timeouts | per-function timeout |
| Q9 Maintained | active; tracks nightly | — |

The decision rests on Flux's engine and not on the maturity of its no-panic mode, which
this design treats as a component to be hardened and tested
([above](#fluxs-no-panic-mode)).

The decision is not exclusive.
Verus remains the tool for OSTD, whose panic contracts Stoic consumes;
Kani has a role in validating contracts and producing witnesses;
the `no-panic` crate's idea reappears as the binary audit.
[Alternatives Considered](../discussion/alternatives.md) discusses these and other
approaches as *designs* rather than tools.

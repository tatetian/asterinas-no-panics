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

* a **no-panic mode**: an effect analysis over the call graph plus the rule that, in a
  function that must not panic, every callee must be shown not to;
* **modular checking through traits**, including trait objects;
* a **lazy overflow mode** that models wrapping arithmetic soundly without demanding
  overflow proofs.

Flux has been used to verify isolation properties of the Tock embedded kernel
([Related Work](../discussion/related-work.md)), which is evidence both for its
applicability to kernel code and for the annotation overhead being tolerable.

Its weaknesses, as found in our experiments: the no-panic mode is young and has soundness
gaps; library specifications are thin; some Rust constructs crash the tool;
facts that are not about values need encodings or extensions.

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
| Q1 Sound | gaps in drop glue, function pointers, coroutines | closed by hardening (E1) |
| Q2 Modular | yes | — |
| Q3 Inference | yes | — |
| Q4 Idiomatic Rust | accepts it; proofs often need rewrites for lack of contracts; some crashes | contract library (E2); robustness (E6); guards as places (E4) |
| Q5 Panic freedom | whole-crate mode | ledger output (E7) |
| Q6 Cross-crate specs | host `std` only | `no_std` contract crates (E2) |
| Q7 Faithful | MIR-level; lazy overflow | binary audit as cross-check |
| Q8 Predictable | decidable logic; rare timeouts | per-function timeout |
| Q9 Maintained | active; tracks nightly | — |

The decision is not exclusive.
Verus remains the tool for OSTD, whose panic contracts Stoic consumes;
Kani has a role in validating contracts and producing witnesses;
the `no-panic` crate's idea reappears as the binary audit.
[Alternatives Considered](../discussion/alternatives.md) discusses these and other
approaches as *designs* rather than tools.

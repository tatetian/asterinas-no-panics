# The Tool Landscape

A design for proving panic freedom needs a verifier that can handle a huge Rust code base. One can pick an
existing tool, extend one, or build a new one. This chapter surveys the candidates, derives selection criteria from the problem,
and reports two experiments that informed the choice:
a suite of twenty kernel panic patterns attempted in the two strongest candidates,
and a run of the chosen tool over the entire core kernel.

## What the problem demands of a tool

From the four goals of this design (automated, expressive, systematic, sound) and the nature of kernel code:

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
| **Flux** | liquid refinement types on MIR | signatures and type definitions; locals inferred | ◐ | ✔ | ✔ | ◐ | ✔ | has a whole-crate no-panic mode |
| **Verus** | SMT-based deductive verification, ghost code | contracts, loop invariants, proofs | ✔ | ✔ | ✘ | ◐ | ✔ | used for OSTD; very expressive |
| **Creusot** | deductive, via Why3 | contracts, loop invariants | ✔ | ✔ | ✘ | ◐ | ✔ | strong on functional correctness |
| **Prusti** | deductive, via Viper | none needed for panic freedom in simple code | ✔ | ✔ | ◐ | ✘ | ✔ | restricted Rust fragment; slower |
| **Kani** | bounded model checking | per-harness | ◐ | ◐ | — | ✔ | ✔ | bit-precise; bounded unless function and loop contracts are written; no concurrency |
| **Aeneas / hax** | translation to Lean, Coq, F\* | interactive proofs; in F\*, annotations for an SMT solver | ✔ | ✔ | ✘ | ✘ | ◐ | functional subset of Rust |
| **MIRAI** | abstract interpretation | few | ◐ | ◐ | ✔ | ◐ | ✔ | original repository archived |
| **Clippy lints** | syntactic | none | ✘ | — | — | ✔ | ✘ | forbids constructs; proves nothing |
| **`no-panic` crate** | link-time check after optimisation | none | ◐ | ✘ | ✔ | ✔ | ✔ | depends on the optimiser; needs a build that unwinds, which the kernel is not |
| **klint** | compile-time preemption-count tracking | few | ◐ | ✔ | ✔ | ✔ | ✘ | one context property only |

✔ meets the requirement, ◐ partially, ✘ does not.
Flux gets ◐ on Q1 because its no-panic mode has known gaps today, which this design has to close.
The technique itself, a proof about all inputs, meets the requirement.

Three candidates offer modular proofs, promise soundness and are actively developed against
current Rust: **Flux**, **Verus** and **Creusot**. We examined Flux and Verus hands-on.
Creusot has the same marks as Verus. Like Verus it asks for hand-written loop invariants, and
we *expected* it to behave like Verus on kernel code, so we did not run it. That is an expectation and
not a result. Verus was the more useful of the two to study, because OSTD is being verified with it.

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
([Related Work](../discussion/related-work.md)). This shows that Flux can handle a kernel of about 22,000
lines, at roughly one line of annotation for six lines of code. It says little about the idioms that dominate
in Asterinas. Tock is a small kernel for microcontrollers, it makes little use of the heap and of locks, and
its memory abstraction was redesigned for the proof.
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
  in one sentence.
* The evidence for it is therefore our own, and it is mixed. The mode processed the whole
  core kernel. In the pattern suite it rejected the panicking variants of the eleven
  patterns about values. Our probes also
  found cases it accepts wrongly: a panic in a destructor from another crate and a call
  through a function pointer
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
  quickly. That part of Flux is published and has been used on a real kernel. In our
  experiment it needed less than half of the annotation lines that Verus needed.
* The no-panic layer on top is small and simple: the walk is a few hundred lines of Rust,
  and the rule at call sites is one more condition in the checker. A kernel project can read
  all of it, test it and repair it. The defect above was repaired by changing one arm
  of one `match`.
* The alternatives are worse on points that are not cheap to repair. Verus has no
  such gap at call sites, because every call from verified code needs a specification.
  For the same reason it can say nothing about a crate until specifications for everything the crate
  calls exist, and it needs hand-written loop invariants. Writing a new tool would mean
  rebuilding the engine.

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

The result depends on what one counts as success. The agent may prove the idiom as the kernel writes it, or it may
replace the idiom by different code that has the same purpose and is easier to prove:

| Patterns | Flux | Verus |
|---|---|---|
| P01–P04 and P12–P18, mostly about values | all 11 proved | all 11 proved |
| P05–P11: `Option` that is `Some` during a lifetime, `dyn Any`, `Weak`, once-initialised globals, current thread, `RefCell`, a collection behind a lock | none as the kernel writes them; all 7 after replacing the idiom | none as the kernel writes them; all 7 after replacing the idiom |
| P19: formatting | not proved | not proved |
| P20: sleep in atomic mode | not proved; a version that passes the context as an argument verifies | the same |

An earlier version of this chapter reported this experiment as "Flux proved 18 patterns and Verus 11". That comparison
was unfair. It counted the replacements that the Flux agent wrote and left out those that the Verus agent wrote.

These are operational results and not statements about what either tool can express. There was
one agent run per tool, and the patterns were distilled by the same pipeline that solved them. Library contracts
are assumed in every row, and in several rows the agent also asked the tool to trust a function body.
The results for Verus are for its default mode, which is weaker: it lets a function unwind.

What the experiment shows:

**Neither tool proves the facts about context and structure as the kernel writes them.**
Both prove a replacement. The replacements differ in kind. With Flux they are typed refactorings in plain Rust: pass
the `&Context`, take `&Arc<Self>`, keep the reference that the initialisation returned. With Verus
they pass a *permission*, a value that exists only for the proof, along with the data. The first
kind is easier to get into a kernel that people maintain. But it is not a difference in what the tools
can prove.

**The tools differ in cost.** On the eleven patterns that both proved, Flux needed 81 lines of annotation
and Verus 199, mainly because Flux infers loop invariants. Flux needed more changes to the
executable code: 218 lines against 85. Many of them are explained by missing library contracts, as the next
point says. The total number of lines touched is about the same.

**A replacement can hide the problem.** In five of the seven replacements, the agent also told Flux to trust one or more functions.
The hard part can end up there. In the pattern of a collection behind a lock, that function resizes the
collection. When we put an off-by-one error into it, Flux still accepted the file, and the program panicked.
A trusted function is an assumption, and a result has to be read together with its list of trusted functions.

**Both need the library.**
In both tools, the most frequent obstacle was not logic but a missing contract for a
standard-library function (`Range::next`, `Vec::push`, `u32::ilog2`, `copy_from_slice`).
Many of the code changes in the Flux column — `for` loops rewritten as `while`, iterator
chains as explicit loops — would be unnecessary with a complete contract library.
This is the single most important engineering finding of the experiment and the reason the
contract library is a first-class component of the design.

**Context and structure need more than value refinements.**
The patterns Flux did not verify are *sleep in atomic mode* (context) and *formatting*
(library effects). The ones that needed a replacement are those of J5–J7:
lifecycle options, `Weak` back-pointers, once-initialisation, `RefCell` borrows, locked
collections. In each case the Flux agent found that a typed refactoring was the least intrusive solution, and that
tokens or flags introduced only for the proof were insufficient in Flux, which does not connect them to
the state they describe. These observations shaped the "effects for context" and
"types for structure" pillars.

**A panic in an external destructor can be missed.**
Take a function that drops a value whose `Drop` implementation is defined in another, unverified
crate and panics. Flux accepts the function in its no-panic mode. Verus accepts it in its default mode
and rejects it in its strict mode, in which a function is declared not to unwind. The strict mode was not usable for the suite,
because the library that comes with Verus does not yet say of `unwrap` and slice indexing that they do not unwind.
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

The run also exposed robustness problems. About 980 of the 21,231 function bodies had to be excluded
because the tool fails on them, 423 of them because of a single construct, the conversion to a trait object. They are listed in the
[appendix](../appendix/flux-trial.md) with reproducers.

## Decision

We choose **Flux** as the verification engine, and extend it. The count of patterns does not decide the matter,
since the two tools tie. Four other observations do.

1. **Flux gives an answer before anyone writes a specification.** 14,091 of the 21,231 bodies of the core kernel
   pass with no annotation, because Flux reads the bodies of the library functions they call. Verus
   needs a specification for every function that verified code calls. We did not run Verus on the core kernel.
2. **Flux infers loop invariants.** This saves lines, and it saves upkeep. When a loop changes, an
   inferred invariant follows, and a written one has to be repaired.
3. **Flux can model release arithmetic.** In the kernel's release build an addition that overflows wraps around.
   Flux has a mode for this that does not ask for a proof that the overflow is absent. Verus has no such mode, so each intended wrap-around
   has to be rewritten.
4. **Flux takes ordinary kernel code as input.** Of the 41 bad variants, 18 were refused by the front end of Verus before any
   proof. A claim about a whole crate needs every function to be accepted as input.

There are points against Flux, too. It crashes on the conversion to a trait object, where Verus does not. Its strict mode misses
destructors, where the strict mode of Verus does not. It needed more changes to the code. And its soundness for this use is not
proved. The table says what is there and what is missing.

| Requirement | Flux today | Verus today | Planned for Flux |
|---|---|---|---|
| Q1 Sound | gaps at destructors and function pointers; built-in checks in library bodies ignored (patched, G.14) | default mode allows unwinding; strict mode has no known gap here | hardening (E1) |
| Q2 Modular | yes | yes | — |
| Q3 Inference | yes | no | — |
| Q4 Idiomatic Rust | accepts most of it; proofs often need rewrites; some crashes | refuses some of it; shared state needs permissions | contract library (E2); robustness (E6); guards as places (E4) |
| Q5 Panic freedom | whole-crate mode; young, with no published use | per function; strict mode lacks library contracts | ledger output (E7); tests of the mode itself |
| Q6 Specifications for other crates | supported; library for host `std` only | supported; larger library | `no_std` contract crates (E2) |
| Q7 Faithful to the build | same compiler front end; wrapping mode | same compiler front end; no wrapping mode | binary audit as cross-check |
| Q8 Predictable | decidable logic in most functions; rare timeouts | not measured | time limit per function |
| Q9 Maintained | active; tracks nightly | active | — |

The decision rests on Flux's engine and not on the maturity of its no-panic mode, which
this design treats as a component to be hardened and tested
([above](#fluxs-no-panic-mode)).

The decision is not exclusive.
Verus remains the tool for OSTD. Whether its proofs can also justify the contracts that Stoic assumes for OSTD is an
open question ([Alternatives Considered](../discussion/alternatives.md));
Kani has a role in validating contracts and producing witnesses;
the `no-panic` crate's idea reappears as the binary audit.
[Alternatives Considered](../discussion/alternatives.md) discusses these and other
approaches as *designs* rather than tools.

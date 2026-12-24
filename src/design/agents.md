# The Agentic Proof Loop

The verifier decides *whether* a function is panic-free.
Someone still has to supply the contracts and invariants it cannot infer,
and to restructure the code where a fact is not expressible.
In this design that someone is an AI agent.
This chapter explains why that is safe, how the loop is organised, and which mechanical
safeguards keep an agent from "proving" the theorem by cheating.

## Why panic freedom suits agents

In most verification work the hard, irreducibly human part is the *specification*:
deciding what the code is supposed to do.
An agent that writes its own specification can prove anything.

Panic freedom is different in three ways.

1. **The specification is fixed.** "No fatal sink is reachable" is not negotiable and
   not written by the agent.
2. **What the agent writes is a lemma, under four conditions.**
   A precondition that is too strong fails at the callers.
   A postcondition or invariant that is false fails at the definition.
   So a wrong annotation makes the proof fail, and cannot make the theorem hold when it
   does not, provided that
   (a) the annotation is one of the forms the verifier checks, and not one that tells it
   what to believe ([R-Annot](hardening.md#the-annotation-surface));
   (b) it does not change the program the verifier sees
   ([R-Same](hardening.md#the-annotation-surface));
   (c) an invariant is established by *every* producer of the type, including the ones
   outside the verified code ([R-Param, R-Model, R-Fabricate](hardening.md#rules-for-the-refinement-layer));
   and (d) the callers at which a precondition would fail are being checked, and are not
   in a part of the kernel that is still out of scope
   ([conditional completion](rollout.md#conditional-completion)).
   Each of the four is a check of the gate or of the manifest. None of them needs
   judgement. Without them the claim is false, and the
   [refinement-layer probes](hardening.md#refinement-layer-probes) contain an accepted
   panic for (a) and one for (b).
3. **Feedback is precise, and fast for small crates.**
   The verifier answers with a source location and the unprovable condition. For a
   library crate the answer comes in seconds. For `aster-core`, which is one crate of
   141,000 lines, an unfiltered run took 7.5 to 10.5 minutes in the experiments, and each
   of the two finished subsystems needed about 60 runs. The loop's unit of checking must
   become smaller than that crate: by splitting it, or by a sound incremental mode in the
   verifier. Until then the cost model counts minutes per iteration, and workers on the
   same crate share one run.

An agent can produce a false "verified" in two ways: by *widening what is trusted*, or by
*changing what the code does*. The first is observable mechanically. The second is
observable mechanically only when the change consists of annotations, where the gate can
show that the program did not change at all. A change to executable code is checked by
tests and by two heuristic lints, and then by a person.

## The loop

```mermaid
flowchart TB
    L["Obligation ledger<br/>(open obligations)"] --> T["<b>Triage</b><br/>classify J1–J9, group by root cause,<br/>order bottom-up in the call graph"]
    T --> W["<b>Worker</b> (per obligation group)<br/>pick technique from the catalog<br/>edit annotations / contracts / code"]
    W --> V{"Verifier<br/>(Flux)"}
    V -->|errors| W
    V -->|clean| G{"<b>Gate</b> (deterministic)"}
    G -->|"annotation-only:<br/>binary identical,<br/>no new trust"| M["Merge"]
    G -->|"refactoring:<br/>tests pass, no new trust"| R["Human review of the diff"]
    G -->|"needs trust or<br/>behaviour change"| H["<b>Escalation</b><br/>to a human owner"]
    R --> M
    W -->|"cannot discharge<br/>(J8/J9 or tool limit)"| H
```

### Triage

The triage agent reads each open obligation with its source context and assigns

* a **justification class** (J1–J9), which selects the technique;
* a **root cause**: many obligations share one. Fifty `as_posix_thread().unwrap()` sites
  are one missing index on `Thread`; thirty `Deref::deref may panic` errors are one missing
  library contract. Fixing root causes, not sites, is what keeps the effort proportional to
  the number of *invariants* in the kernel rather than the number of panic sites;
* an **order**: callees before callers, types before their users, so that contracts exist
  when they are needed.

The census in [Motivating Examples](../background/motivating-examples.md) was produced by
agents doing exactly this job on a sample.

### Worker

A worker receives one obligation group, the relevant catalog entry
([Catalog](catalog.md)), and a sandboxed checkout.
It iterates: edit, run the verifier on the affected crate, read the diagnostics.
Its preference order is fixed:

1. **Nothing** — the obligation disappears once a callee's contract exists.
2. **Annotation** — a refined signature, a field refinement, a type invariant, a trait-level
   contract.
3. **Library contract** — for a function in `core`, `alloc`, or a third-party crate,
   with a citation.
4. **Idiomatic refactoring, within a budget** — bind a dereference once; hoist a check;
   replace an index loop by an iterator; use the typed handle that is already in scope;
   take `&Arc<Self>`.
5. **Escalation** — when the site can really fire, when the fix changes behaviour, when
   the refactoring exceeds the budget, or when only a trusted assumption would do.

Three limits apply to step 4, because every change to executable code costs a person's
review and the experiments show how quickly such changes accumulate: nine of the eleven
pattern proofs changed code, and the scheduler proof changed a fifth of the module's
lines.

* **A budget.** A refactoring that touches more than a set number of lines for one root
  cause, or changes the representation of a data structure, or changes a public
  signature, is an escalation. The number is a project decision; the point is that it
  exists and that the loop reports against it.
* **No silent handling.** Replacing a stop by a recovery (`unwrap` by `unwrap_or`, an
  index by `get` with a default, a `pop` that skips an inconsistent entry) changes a
  latent bug from a visible halt into wrong behaviour. A worker may not introduce such
  handling by itself. It is an escalation, and if it is accepted it is recorded with the
  status *handled dynamically* ([Trust](trust.md#what-a-record-contains)): the invariant
  was not proved, its violation is handled, and the handling path emits a counted
  warning so that a violation is observable. Each module has a budget of such records,
  and the final claim reports them separately from what was proved impossible.
* **No new constructs on which the verifier is known to be weak.** A worker may not
  introduce a function pointer, a new `dyn` type, new interior mutability, a generic
  adapter around a trusted function, or a proof-only token type. These are the
  constructs through which the experiments obtained proofs that were wrong: an encoding
  of capabilities that verified a program leaking a guard, and proof tokens that were
  insufficient or unsound ([Pattern suite](../appendix/pattern-suite.md)).

Workers run in parallel on disjoint parts of the call graph. Their results compose
where they meet at *declared* contracts: a refined signature, a trait-level contract, a
declared effect. They do not compose automatically where the verifier *infers* an
effect from bodies. Whether a function may panic and what context it needs are computed
over the call tree, so one worker's `assert!` in a leaf helper turns every transitive
caller, in every other worker's area, from clean to failing. The design therefore pins
effects at boundaries: every `pub` item of a crate, and of a top-level module of
`aster-core`, carries a declared panic effect and a declared context bound, bodies are
checked against the declaration, and inference works only below that line
([Ghost Context](ghost-context.md#declared-effects-at-boundaries)).

### Gate

The gate is a deterministic program, not a model. For each proposed change it checks:

| Check | Purpose |
|---|---|
| **G1 Verifier clean.** No open obligation in the changed crates beyond the baseline; no new one anywhere. | The proof holds. |
| **G2 Trust ledger unchanged**, or changed only in entries the change is explicitly authorised to touch. | No trust was added. |
| **G3 Inertness** for annotation-only changes: the change adds only attributes of the allowed forms (R-Annot); erasing them yields the previous source up to blank lines; the MIR of every body is the same with and without the verifier's `cfg` (R-Same); and the kernel built from the change is identical to the kernel built before it up to source-position constants (made precise below). | Annotations are inert, and the verifier saw the program that is built. |
| **G4 Test suites pass** for changes that touch code. | Refactorings preserve behaviour as far as tests can tell; these changes additionally go to human review. |
| **G5 No new divergence.** No new `loop` without exit, no new call to a non-returning function, outside an allow-list. | A panic was not replaced by a hang. |
| **G6 No swallowed failures.** Heuristic lint on the diff: `unwrap()` replaced by `unwrap_or*`, `if let Some` with an empty `else`, `assert!` deleted, error results dropped. Flagged changes go to review. | A panic was not replaced by silently wrong behaviour. |
| **G7 Mutants rejected** in the touched modules: at every obligation the change proves, a mechanically derived mutant (the guard negated, the bound shifted by one, the validation removed) is rejected in an unfiltered run. Reported as a mutation score. | The annotations are not vacuous, and the measure does not depend on what the proof's author thought to test. |
| **G8 Vacuity checks pass** for new invariants. | No inconsistent invariant. |

G3 deserves emphasis.
Annotations are attributes guarded by a configuration flag that is never set in a kernel
build, so they expand to nothing.
A change consisting only of annotations must therefore leave the compiled kernel unchanged,
and "the two images are the same" is a check that needs no judgement.
For the common case — the proof needed only lemmas — this removes the human from the loop
entirely while guaranteeing that the kernel's behaviour did not change.

Binary identity alone is not enough, and an earlier version of this gate had a hole.
It compares two builds that both have the flag *unset*. The verifier checks a third
program, the one with the flag *set*. An item under `#[cfg(flux)]` exists only in that
third program and can change what the rest of it means: a constant that shadows a glob
import, a macro that shadows a prelude macro, an inherent method that takes precedence
over a trait method. The gate saw two identical binaries and an erasure that restored
the old source, and passed a change under which the verifier had proved a different
program panic-free. The [probe](hardening.md#refinement-layer-probes) is twelve lines
long. Two of the four parts of G3 exist to close this: the allow-list admits attributes
and no items, and the MIR comparison relates the program that was verified to the
program that is built. Only the binary comparison has been tried; the allow-list and
the MIR comparison are specified here and not implemented.

"The same" needs one qualification, which we found by trying it
(`prototypes/binary-identity/`). Adding the six annotation lines of the
[walk-through](../overview/walkthrough.md) to the real kernel and rebuilding gives:

| Comparison | Result |
|---|---|
| Unchanged source, rebuilt | every section identical (the build is deterministic) |
| Annotated vs. original, ordinary release build | `.text` (4.6 MB) identical; all loaded sections identical except **three 32-bit words in `.rodata`** |
| Annotated vs. original, both built with `-Zlocation-detail=none` | **every section identical** |
| One more annotation line above a function that logs, location detail stripped | 12 bytes of `.text` differ |

The three words are line numbers: annotations placed on their own lines shift the code
below them, and every panic message embeds the line it came from.
The 12 bytes are the same effect through `line!()` in the logging macro.
Code generation is otherwise untouched.

The gate therefore establishes inertness in four exact steps:

1. **Form (syntactic).** Every added line is an attribute
   `#[cfg_attr(flux, flux::A(..))]` with `A` on the allow-list. No item, import, module,
   or macro is guarded by the flag.
2. **Erasure (textual).** Deleting those attributes from the new source yields the old
   source up to blank lines.
3. **Same program (MIR).** With the shipping compiler and profile, every body has the
   same MIR hash with and without the flag.
4. **Identity (binary).** The kernel built from the new source is bit-identical to the
   kernel built from the new source with annotations *blanked in place* (replaced by white
   space, lines preserved).

Step 4 shows that the annotations contribute nothing to the image; step 2 shows that
nothing else changed except line numbers; steps 1 and 3 show that the verifier's view of
the program is the compiler's. That line numbers reach only diagnostics is the
one residual assumption, and the experiment sizes it: a few constants per change, all
operands of panic and log messages.
Alternatively, annotations can be kept in separate specification files, which Flux
supports (detached specifications). Then the kernel sources contain no text that depends
on the flag, no line moves, steps 1 to 3 hold trivially, and the two images are identical
without qualification. The price is that a function and its contract live in different
files. Given how much the gate has to check to make in-place annotations safe, detached
specifications are the better default for agent-written changes, with in-place
annotations for the contracts that people maintain.

Two of the remaining checks are heuristics and are described as such. G5 and G6 look at
the shape of a diff. They flag changes for review; they do not show that behaviour was
preserved.

## Evidence from the prototypes

Every prototype in this project was produced by autonomous agents (OpenAI Codex sessions
driven non-interactively from a written brief). Taken together they are a first, small
trial of the loop — of its workers, not yet of its orchestration, which we did by hand:

{{#include ../appendix/generated/agent-evidence.md}}

### What the trials changed in the loop

Three lessons from these runs are now part of the design.

**Triage assigns an owner, not only a class.**
The first instruction we gave for real modules was "reach zero, assume nothing".
Agents followed it and stopped where the module's callees began, with a correct list of
what they would have had to assume. The instruction that worked was: *prove what is about
this module; declare what is about something else, in a category, with a citation and
the conditions you are leaving out*. Triage therefore decides, per open obligation,
whether the missing fact belongs to the module (prove it), to a library (`LIB`), to OSTD
(`OSTD`), to the execution context (`CTX`), or to a generic parameter (`GEN`/`FMT`),
and a worker may add ledger *proposals* in those categories — which go to the ledger's
owners — but never an `INV`.

**Acceptance criteria are explicit for each pass and include negative controls.**
Each brief listed its criteria up front (zero in an unfiltered run; no trusted bodies;
ledger complete; seeded defects detected; false assertions rejected) and asked for a
report against each. Agents reported "not met" where that was the case, in the first
paragraph. We attribute the candour to the form of the task as much as to the model:
a criterion that can only be reported as met or not met leaves little room for a
flattering summary.
The criteria were not constant across passes, though: after each first pass we added
allowances (a project assumption, an exclusion category) in the light of what was left.
In the loop as designed such a change is a change to the trust ledger's policy and goes
to its owners; in the experiment it was us.

**Macros are work items.**
In the core kernel 70% of the bodies the verifier sees are generated. An agent that
treats each generated body as a site drowns; one that fixes or specifies the generator
closes dozens of obligations at once. Root-cause grouping (step 2 of the loop) must
therefore group by *generator* before it groups by callee or type.

## Cost model

Let `N` be the number of open obligations and `R` the number of root causes behind them.
The census suggests that in the core kernel `R` is far smaller than `N`:
a few dozen handle types, a few hundred data-structure invariants, a contract library of a
few hundred entries. The loop's cost is dominated by

* the one-off **contract library** (shared by all kernel crates and reusable by other projects);
* the **per-invariant** work, which is the part that carries real information about the kernel;
* the **decisions**, which are the part that requires people: escalated sites, new
  entries in the trust ledger, interface contracts, and review of code changes.
  Their number is the main unknown of the project; the prototypes did not measure it.

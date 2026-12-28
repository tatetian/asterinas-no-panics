# Design Overview

Stoic proves panic freedom of the Asterinas kernel by combining one existing verifier,
three complementary proof techniques, and a process that lets agents do the proving while
a deterministic gate keeps the result trustworthy.

This chapter gives the whole picture in a few pages.
[The Theorem and Its Assumptions](theorem.md) states precisely what is proved;
[Architecture](architecture.md) describes the components and how they fit together;
[A Walk-Through](walkthrough.md) follows a single panic site from discovery to proof.
The [Detailed Design](../design/README.md) part then treats each component in depth.

## The idea in one paragraph

Every Rust panic ends in one function.
So the program points that can panic can be enumerated mechanically from the compiler's IR. Each gives an *obligation*.
A kernel can also stop in three other ways: an abort, a function of OSTD that stops the machine, and a processor exception in
kernel mode. For these the design keeps [lists](theorem.md#fatal-sinks).
Each obligation says "this check never fails", and is justified by a fact that lives in one of
a few kinds of places: in **values** (locals, arguments, results, fields, lock-protected data),
in the execution **context** (boot phase, task context, preemption state),
or in the **structure** of the object graph (dynamic types, who keeps whom alive).
We use one technique per kind:
**refinement types for values**, **inferred effects for context**, and **Rust's own types for
structure**.
A refinement type checker (Flux) verifies each function modularly against contracts;
contracts for code outside the kernel proper (`core`, `alloc`, OSTD) form a library.
Annotations are written by agents and checked by the verifier. They need not be trusted, as long as they have one of the checked forms and do not
change the program that the verifier sees;
what must be trusted is listed in a ledger that agents cannot extend unnoticed.
Finally, the kernel binary is audited to check that every panic site it contains corresponds
to an obligation that is proved or explicitly assumed.

## Terms and units

Four words are easy to confuse, and the experiments count all four.

| Term | Meaning | Counted in |
|---|---|---|
| **Panic site** | a MIR terminator through which a function can reach a fatal sink, per monomorphic instance | the image, as machine calls after inlining: 10,535 calls of panic entry points, 4,960 of them inside `aster-core` functions. We have no count per MIR terminator |
| **Obligation** | the proposition "the failure edge of this site is never taken" | one per site |
| **Record** | a site identified by source location and kind, as the obligation ledger stores it; one record stands for all instances and inlined copies of the site | source: about 1,300 explicit sites in hand-written code (estimated from a sample) |
| **Diagnostic** | one message of the verifier; a record can produce several, and one missing contract can produce hundreds | verifier runs: 21,476 with no contracts, 14,782 with the contract library, 11,416 distinct open records |

A percentage in this book is a share of the unit named next to it. The census
percentages are shares of explicit source sites in hand-written code; they say nothing
about generated code, which is 70% of the function bodies.

"Ledger" also needs a qualifier. The **obligation ledger** lists what must be shown and
what has been. The **trust ledger** lists what was assumed. The **baseline** is the set of
open records CI tolerates. The **manifest** ties a result to sources, tools, and ledgers
([diagram](../design/trust.md#the-tcb)).

A module's status is one of three ([Rollout](../design/rollout.md#conditional-completion)):
**clean** (no diagnostic in an unfiltered run), **closed relative to its ledger**
(clean, with every unchecked body, every assumption, and every exported obligation
accounted for), and **closed without debt** (closed, with nothing about the module's own
state assumed). The word "verified" is reserved for the theorem.

## Design decisions at a glance

| Decision | Choice | Why | Alternatives considered |
|---|---|---|---|
| What is a panic? | A call that reaches the `panic_impl` lang item or another fatal sink | Complete for Rust panics, without a list of APIs. The other sinks are lists in the trust ledger | Enumerating panicking APIs; linting `unwrap` |
| Where to analyse | MIR, whole kernel image, per monomorphic instance where needed | Checks, drop glue, operator calls are explicit; generics resolved | Source/AST; LLVM IR; machine code only |
| Core verifier | **Flux** (liquid refinement types), no-panic mode, `check-overflow = "lazy"` | Works on unmodified Rust; infers local invariants; solver-friendly logic; modular; already has a panic effect | Verus, Creusot, Kani, Prusti, a new tool ([comparison](../background/tool-landscape.md)) |
| Arithmetic model | Operations that may overflow yield an unknown value | Sound for release builds without demanding overflow proofs | Unbounded integers (unsound); mandatory no-overflow proofs (costly) |
| Shared state | Type invariants on the content of locks, atomics, cells | Sound under concurrency given no UB, true guard contracts, and parametric library code; no concurrent logic needed by the user | Concurrent separation logic; ownership-transfer ghost tokens |
| Context facts | Inferred effects over the call graph ("ghost context"), declared at module boundaries | One in five sites; hand-threading contracts does not scale | Explicit witness arguments everywhere |
| Structure facts | Indices on handle types; idiomatic typed refactorings; certified idioms | Erased types and liveness are best made static | Heavyweight ghost ownership proofs |
| Who writes annotations | Agents, in a closed loop with the verifier | Annotations are lemmas, not specs; the verifier is the judge | Verification engineers |
| What is trusted | An explicit, machine-enumerated trust ledger with independent validation | The TCB must be visible and hard to grow silently | Ad-hoc `#[trusted]` |
| Same program | Annotations restricted to an allow-list of attribute forms; MIR of every body compared with and without the verifier's flag | The verifier must check the program that is built | Comparing binaries only (insufficient) |
| End-to-end check | Binary-level audit of panic call sites against the obligation ledger | A coverage check: catches code the source-level pipeline never saw | Trusting build configuration |

## The three pillars

```mermaid
flowchart TB
    subgraph facts["Where does the justifying fact live?"]
        V["Values<br/>J1 local · J2 caller · J3 callee<br/>J4 type · J5 shared<br/><i>53% of sampled sites</i>"]
        C["Context<br/>J6 boot phase · task context<br/>borrow state · atomic mode<br/><i>22%</i>"]
        S["Structure<br/>J7 dynamic type · Weak liveness<br/>membership<br/><i>23%</i>"]
    end
    V --> RV["<b>Refinements for values</b><br/>liquid types: inferred inside functions,<br/>contracts at signatures, invariants on types"]
    C --> EC["<b>Effects for context</b><br/>whole-program inference of ambient facts,<br/>surfaced to the refinement checker"]
    S --> TS["<b>Types for structure</b><br/>indices on handles, typed refactoring,<br/>certified idioms"]
    RV --> L["Obligation ledger: every panic site discharged"]
    EC --> L
    TS --> L
```

(Shares of the explicit panic sites in hand-written code, estimated from 165 classified
sites. The remaining 3% or so are J8/J9: unvalidated external data and panics that can
really fire. They are resolved by changing the code or by an explicit, reviewed
assumption. A third of the sites need facts of more than one kind, and the boundary
between context and structure depends on how one chooses to prove a fact, so the sum of
the two, 44% ± 6, is more robust than either number.)

Each pillar is shown below on one panic site.

**Refinements for values.**
The fact is about a value that the code can name: a length, an index, an `Option`.

```rust
#[spec(fn(table: &[Entry]{n: n > 0}) -> &Entry)]
fn last(table: &[Entry]) -> &Entry {
    &table[table.len() - 1]          // in bounds, because the table is not empty
}
```

The annotation is a *refined type*: a slice whose length `n` is greater than zero.
Inside `last`, the checker proves the index in bounds from it.
At every call of `last`, it proves that the argument is not empty.
Inside function bodies, loops included, such facts are inferred and nobody writes them.
The same notation on a struct field states an invariant of the data, also for data behind a lock.
([Verifier](../design/verifier.md), [Contracts](../design/contracts.md))

**Effects for context.**
The fact is about *where* the code runs. No value carries it.

```rust
static ROOT: Once<Arc<Dentry>> = Once::new();

fn root() -> &'static Arc<Dentry> {
    ROOT.get().unwrap()              // safe once boot has set ROOT
}
```

A precondition "`ROOT` is set" would have to be repeated on every function between a system call and `root`.
Instead, the tool marks `root` as "reads `ROOT`" and passes the mark to every function that calls it, directly or through other functions.
Then it checks one place, the boot function: no call before the line that sets `ROOT` may carry the mark.
"Must not sleep while a spin lock is held" works the same way, with the mark "may sleep" and the check at each region that holds a spin lock.
([Ghost context](../design/ghost-context.md); the [primer](../background/verification-primer.md#effects-and-whole-program-analysis) walks through both)

**Types for structure.**
The fact is about what an object really is, or who keeps it alive, after the program has hidden that on purpose.

```rust
let thread: &Arc<Thread> = tracees.get(&tid)?;
let posix = thread.as_posix_thread().unwrap();   // a downcast of `dyn Any`: every tracee is a POSIX thread
```

The kernel hides the type for a good reason: OSTD cannot name the kernel's thread types.
So the code stays, and an *index* on the handle records what is hidden.
The map gets the type `BTreeMap<Tid, Arc<Thread[Posix]>>`.
The checker proves at every insertion that the thread is a POSIX thread, and the downcast of a `Thread[Posix]` is specified to succeed.
A change to the code is proposed only where the caller already holds the value that the `unwrap` recovers, for example a method that upgrades a `Weak` to its own object while its caller holds the `Arc`.
([Catalog](../design/catalog.md#j7-structure))

## The pipeline

```mermaid
flowchart LR
    SRC["Kernel sources<br/>+ annotations"] --> FLUX
    LIB["Contract library<br/>core · alloc · OSTD"] --> FLUX
    FLUX["Flux no-panic<br/>effect inference + refinement checking"] --> LEDGER["Obligation ledger<br/>proved · open · trusted"]
    LEDGER -->|open obligations| AGENTS["Agentic proof loop<br/>triage → annotate / refactor → re-check"]
    AGENTS -->|patches| SRC
    AGENTS -->|new contracts| LIB
    LEDGER --> GATE{"CI gate"}
    TRUST["Trust ledger"] --> GATE
    SRC --> BUILD["Release build"] --> BIN["Kernel image"] --> AUDIT["Binary audit"]
    AUDIT --> GATE
    GATE -->|all discharged, no new trust,<br/>binary consistent| OK(["Panic-free"])
```

1. **Enumerate.** Flux, run on every kernel crate in no-panic mode, reports every panic site
   it cannot discharge. With no annotations at all this already yields a work list for everything that the tool follows.
   [Soundness Hardening](../design/hardening.md) says what it does not follow yet.
2. **Discharge automatically.** Effect inference discharges sites whose callee can never
   panic; liquid inference discharges sites justified locally.
3. **Discharge with agents.** For what remains, an agent classifies the site, picks the
   technique from the catalog, adds a contract, an invariant, or a refactoring, and re-runs
   the verifier until the obligation is gone.
   A module is finished when it is *closed relative to its trust ledger*: all its
   obligations proved, no body left unchecked, nothing exported to its callers
   unaccounted, and everything it relies on outside itself — library semantics, OSTD
   semantics, context facts — recorded in the trust ledger as contracts with
   individually owned side conditions, each to be discharged once for all modules by
   the component responsible for it.
4. **Gate.** A pull request is accepted only if it introduces no open obligation, adds
   nothing to the trust ledger without explicit human approval, and — for annotation-only
   changes — consists of attributes of the allowed forms, leaves the MIR of every
   function unchanged, and leaves the compiled kernel unchanged (identical machine code;
   only line numbers embedded in messages may move).
5. **Audit.** The release image is disassembled; every panic call site in it must map to a
   record that is proved or assumed.

## What is new

The building blocks — refinement types, effect inference, verifier-in-the-loop agents — exist.
The contributions of this design are in how they are composed and extended for a kernel:

1. A **justification taxonomy** for panic sites, by where a fact can live in safe
   Rust, with a census of a 141 KLoC kernel in which context and structure
   account for about 44% of the explicit sites in hand-written code.
2. **Ghost context**: treating ambient kernel facts (initialisation phase, task context,
   atomic mode, dynamic borrow state) as thread-local or monotonic ghost state whose
   requirements are *inferred* as effects, bounded by declarations on interfaces, and
   consumed by a modular refinement checker.
3. A **concurrency argument** that reduces panic freedom of an SMP kernel to sequential,
   type-invariant reasoning. Its premises are no UB, the contracts of the
   interior-mutability primitives, parametricity of library code, closed models of
   external types, and OSTD's handling of thread-local state. The argument is a sketch;
   the reduction itself is the monitor-invariant idea, and what would be new is a proof
   for this tool's rules.
4. A **proof process for agents** in which the only artefacts needing human trust are
   mechanically enumerated, and in which annotation-only changes are checked not to
   change the program: by form, by MIR, and by comparing kernel images.
5. **Closure relative to a categorised trust ledger**. Proof assistants and verifiers already print the axioms that a proof uses.
   What is new is the structure of a record, a contract plus side conditions that each have an owner and a plan, and the rule that
   nothing is exported unaccounted. The result is an assume–guarantee
   decomposition in which a module's proof is closed relative to enumerated library,
   OSTD, and context contracts, so that verification of a large kernel can proceed
   module by module while the whole-image theorem remains a matter of discharging the
   ledger.
6. A **binary-level audit** that checks coverage on the artefact that ships. It extends the known trick of checking at link time that no panic symbol
   remains to single sites and a ledger.
7. An **evaluation of the state of the art on real kernel code**, including soundness gaps
   and missing features in the chosen verifier, with a concrete plan to close them. It includes a catalogue of ways in which
   "no error reported" fails to mean "cannot panic", each with a program that is accepted and panics.
8. The observation, from a [kernel-scale experiment](../experiment/README.md), that **a Rust kernel can die at a call that Rust considers total**, and a treatment
   of these stops as part of the property.

## Status of the prototypes

The design is backed by experiments on the actual code base; details are in the
[Appendix](../appendix/README.md).

{{#include ../appendix/generated/status-table.md}}

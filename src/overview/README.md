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

Every panic in Rust funnels into one function.
So the set of program points that can panic — the *obligations* — can be enumerated completely
and mechanically from the compiler's IR.
Each obligation says "this check never fails", and is justified by a fact that lives in one of
a few kinds of places: in **values** (locals, arguments, results, fields, lock-protected data),
in the execution **context** (boot phase, task context, preemption state),
or in the **structure** of the object graph (dynamic types, who keeps whom alive).
We use one technique per kind:
**refinement types for values**, **inferred effects for context**, and **Rust's own types for
structure**.
A refinement type checker (Flux) verifies each function modularly against contracts;
contracts for code outside the kernel proper (`core`, `alloc`, OSTD) form a library.
Annotations are written by agents and checked by the verifier, so they need not be trusted;
what must be trusted is listed in a ledger that agents cannot extend unnoticed.
Finally, the kernel binary is audited to check that every panic site it contains corresponds
to a discharged obligation.

## Terms and units

Four words are easy to confuse, and the experiments count all four.

| Term | Meaning | Counted in |
|---|---|---|
| **Panic site** | a MIR terminator through which a function can reach a fatal sink, per monomorphic instance | the image: 10,535 call sites of panic entry points, 4,960 inside `aster-core` functions |
| **Obligation** | the proposition "the failure edge of this site is never taken" | one per site |
| **Record** | a site identified by source location and kind, as the obligation ledger stores it; one record stands for all instances and inlined copies of the site | source: about 1,300 explicit sites in hand-written code (estimated from a sample) |
| **Diagnostic** | one message of the verifier; a record can produce several, and one missing contract can produce hundreds | verifier runs: 21,476 with no contracts, 14,782 with the contract library, 11,416 distinct open records |

A percentage in this book is a share of the unit named next to it. The census
percentages are shares of explicit source sites in hand-written code; they say nothing
about generated code, which is 70% of the function bodies.

"Ledger" also needs a qualifier. The **obligation ledger** lists what must be shown and
what has been. The **trust ledger** lists what was assumed. The **baseline** is the set of
open records CI tolerates. The **manifest** ties a result to sources, tools, and ledgers
([diagram](../design/trust.md#the-tcb-exhaustively)).

A module's status is one of three ([Rollout](../design/rollout.md#conditional-completion)):
**clean** (no diagnostic in an unfiltered run), **closed relative to its ledger**
(clean, with every unchecked body, every assumption, and every exported obligation
accounted for), and **closed without debt** (closed, with nothing about the module's own
state assumed). The word "verified" is reserved for the theorem.

## Design decisions at a glance

| Decision | Choice | Why | Alternatives considered |
|---|---|---|---|
| What is a panic? | A call that reaches the `panic_impl` lang item or another fatal sink | Complete by construction; independent of API lists | Enumerating panicking APIs; linting `unwrap` |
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

**Refinements for values.**
Flux checks each function against refined signatures.
Inside a function, liquid inference finds loop invariants and the types of temporaries.
At function boundaries, contracts carry preconditions and postconditions.
On data types, field refinements carry invariants — including for data behind locks.
Contracts on trait methods cover dynamic dispatch.

**Effects for context.**
Facts such as "this global is initialised" or "no spin lock is held" are not written on
signatures.
They are computed by fixpoint over the call graph, exactly like the panic effect itself,
from a small set of annotated primitives in OSTD, effect bounds declared on the kernel's
interface traits, and a description of the context in which each kind of entry point runs.
The results are made available to the refinement checker as facts about the calls it sees.

**Types for structure.**
Where the kernel erases a type and then recovers it by a checked downcast,
or holds a weak pointer and upgrades it with `unwrap`,
the preferred fix is to stop erasing: an index on the handle type, a typed field,
an `&Arc<Self>` receiver, an explicit owner argument.
These are changes a Rust reviewer would welcome irrespective of verification.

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
   it cannot discharge. With no annotations at all this already yields the complete work list.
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
   discharged obligation.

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
5. **Closure relative to a categorised trust ledger**: an assume–guarantee
   decomposition in which a module's proof is closed relative to enumerated library,
   OSTD, and context contracts, so that verification of a large kernel can proceed
   module by module while the whole-image theorem remains a matter of discharging the
   ledger.
6. A **binary-level audit** that checks coverage on the artefact that ships.
7. An **evaluation of the state of the art on real kernel code**, including soundness gaps
   and missing features in the chosen verifier, with a concrete plan to close them.

## Status of the prototypes

The design is backed by experiments on the actual code base; details are in the
[Appendix](../appendix/README.md).

{{#include ../appendix/generated/status-table.md}}

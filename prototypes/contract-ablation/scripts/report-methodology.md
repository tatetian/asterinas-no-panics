# Contract-library ablation and obligation ledger

This experiment changes only dependency/import wiring in a private copy of
`aster-seed`. It adds no kernel proof annotations, no new trusted/ignored kernel
items, and no runtime refactoring (zero refactored lines). The seed already
contains diagnostic-backed exclusions; “zero annotations” here means zero
**additional** kernel proof annotations, not a theorem without assumptions.

S1 and S2 retain an inherited iterator model later found overstrong; they are historical imported-model measurements, not sound proof evidence. S3 removes those assumptions before the effect (S4) and conditional (S5) tiers.

The measurement covers the entire compiled `aster-core` configuration on
x86_64-unknown-none, default features, without ktests. It does not cover every
architecture and conditional source branch. Only completed unfiltered traversals
are evidence for the curve. Filtered probes are retained as setup/debugging logs.

Flux is 94a2273 on nightly-2026-11-23. Ordinary compilation uses
nightly-2026-11-16. Assumptions are valid Rust/no UB, abundant memory, no stack
overflow, and wrapping release arithmetic (`check-overflow=lazy`). Cargo's Flux
profile still exposes debug assertions, as in the baseline; this is not a
separately measured release-profile theorem.

“Clean” means zero emitted diagnostics under Flux's model and the stated trust
base. The prior census probes demonstrate omitted external Drop, function-pointer,
and async effects. Consequently none of these percentages establishes an
unconditional panic-freedom theorem.

## Reproduction and scope

Run `python3 scripts/run.py replay-S1` (or another fresh label) against the matching
library snapshot and saved stage wiring; see `scripts/REPLAY.md`. Each completed stage retains `specs.tar.gz`, the command,
Flux invocation, timing data, and compressed raw diagnostics. `scripts/grow.py`
implements total/effect tier additions; `scripts/conditional.py` adds the
conditional tier. The final library and wiring patch are the delivered state. `scripts/repair_iterators.py` performs the S3 corrective ablation; `arc_effect.py` and `conversion_effect.py` extend the S4 effect tier; `align_conditional.py` and `vm_conditional.py` extend S5.
Stage snapshots, rather than rerunning mutation scripts on an already-mutated
library, are the authoritative replay inputs.

Cargo cannot resolve dependencies using `target.cfg(flux)`: the driver introduces
that cfg after Cargo resolves dependencies. The optional `flux-specs` feature is
therefore enabled only by Flux invocations, while Rust imports use `cfg(flux)`.
Ordinary builds do not activate these dependencies. This is the only wiring
adaptation from the requested cfg-dependent manifest shape.

The classification audit and HIR inventory are frozen in `results/inputs/`.
The census agent completed its MIR experiment and updated its callee audit during
this session. The updated baseline has 7,956 `callee-total` diagnostics, versus
7,862 in the earlier report, without changing the 21,476 emitted diagnostics.
Every stage uses the same updated classification.

## Library design and limitations

S1 imports the no_std upstream core/alloc port, conservatively removing several
panic effects: Option unwrap_or/and/or/ok_or, Result ok/err, and callback-only
Option/Result effects omit destruction of unused generic values or captures.
Their refined signatures remain. This correction is explicit in
`results/import-adjustments.md`; S1 is not the byte-identical original port.

The signal-specific AtomicU8 bound and the initialized-frame-allocator contract
from the earlier module experiment are not loaded. They are not general
whole-crate assumptions. No allocation is claimed to succeed merely because
allocation failure is outside scope: representable capacity/layout limits and
user callbacks remain separate concerns.

Formatting is not blanket-total: fmt builders can call arbitrary Debug, Display
and Write implementations. A useful model needs both argument and destination
panic effects, including derived formatting and erased trait-object dispatch.
The built-in FnOnce panic effect does not by itself express that whole protocol.
Similarly, generic conversion, residual conversion and equality cannot be made
total by naming their traits; their implementations can panic.

Ambient non-atomic context and current-task state cannot be justified by an
unconditional extern annotation. Sleeping-lock calls remain open and are marked
`ctx-assumption` in the ledger. The code currently carries no checked ghost
thread-context capability through these APIs. `Task::current` returns an Option;
asserting that it always returns Some would also be wrong in bootstrap context.

## Ledger semantics

`ledger.py` consumes captured JSON diagnostics, verbose checked-body markers,
summary/timings and the frozen census HIR body inventory. It rejects filtered or
incomplete traversals. One obligation row represents a unique
(function, source span, sink class); duplicate diagnostics retain a multiplicity
count and combined conditions. Every covered body also has a clean/open row. Ten S1/S2 iterator methods fail trait-signature compatibility before a body marker; their diagnostic owners are recovered from exact HIR signature coordinates and marked interface-rejected/open. Body checks and total covered bodies are reported separately.
Excluded bodies are not silently declared clean.

S1 = compiler assertion, S2 = explicit panic, S3 = standard-library/refinement
precondition or effect, S4 = OSTD/third-party effect, S5 = indirect/generic effect,
S6 = implicit/unclassified refinement condition. Explicit tool failures are separate open `limitation` records with `sink: null`, avoiding inventing a panic sink where Flux provides none. Flux does not emit a complete inventory
of implicit Drop/async/function-pointer sinks, so S6 is not a claim that those
missing obligations were enumerated. Conditions retain source snippets from
Flux's secondary precondition spans when available.

IDs are `def path + sink + ordinal`, never line numbers. They survive line-only
edits. Inserting/removing an earlier same-kind site or renumbering Rust impl
paths can shift IDs; the ratchet is a review mechanism, not a proof of semantic
correspondence across refactors. Different diagnostics at one span can collapse
into one ledger obligation. A changed condition can retain the same ID, so this prototype does not detect every semantic change to an existing obligation. The ratchet includes open limitations and also fails on lost body coverage when both inputs contain body rows (the plain-text ID baseline alone cannot check coverage). Keep raw diagnostic counts separate from ledger IDs.

`trust_ledger.py` extracts every extern block and kernel/vendor trust attribute,
including full contract text in compressed JSON. Counts of function **schemas**
refer to physical declarations: macro templates count once. They are not counts
of monomorphized instances or expanded macro-generated contracts. The census
exclusion coverage separately counts excluded bodies and physical attributes.

## Comparison with other censuses

The binary audit counts 4,960 panic call sites inside `aster_core` machine-code
functions, 706 with innermost source attributed to aster-core. It includes
inlined dependency checks and optimized reachable monomorphizations; one source
site can appear multiple times or disappear through optimization. The source
estimate of roughly 1,300 sites instead counts visible syntactic panic patterns,
missing hidden library preconditions and generated code. Flux checks generic and
generated bodies before those binary transformations and emits both proof
preconditions and unknown call effects. These denominators are fundamentally
different; none is a direct precision/recall oracle for another. A diagnostic is
an unproved obligation, not necessarily a reachable panic, and missing diagnostics
are not reliable evidence of absent panic sinks given the known soundness gaps.

## Iterator correction (S3)

The imported Iterator::next postcondition requires a finite size that strictly
decreases on every Some. Rust Iterator permits infinite and non-fused iterators.
The imported Enumerate::next additionally increments its ghost counter on None,
where the Rust implementation returns before incrementing it. Rather than
assuming those properties, S3 removes the generic Iterator method refinements
and the related generic adapter/range models. The associated-refinement
vocabulary remains available for the concrete slice Iterator/Windows contracts;
generic methods make no claims about those uninterpreted functions. Safe
IntoIterator identity and Vec length schemas remain.

A tiny unannotated infinite-iterator implementation fails the imported model's
postconditions, then passes after removal (one checked body, no trusted
or ignored clients). See `repros/iterator-control/README.md`. The removed source is
archived as `results/rejected-iterator-models.tar.gz`; it is not part of the final
active trust base. This is a conservative corrective ablation, not a claim that
every removed declaration was individually disproved.

Diagnostic counts are a visibility measure, not a count of proved or reachable
panics. A solver timeout or caught internal error can replace several ordinary
diagnostics in that body. Every such body remains open; no new exclusion hides
it. Zero-diagnostic body counts and the per-stage tool-failure list must be read
alongside histogram deltas.

# E. Ghost-Context Prototype

The design's treatment of context facts ([Ghost Context](../design/ghost-context.md)) is
its least conventional part, so it was prototyped separately from Flux, as a compiler
driver that extracts facts from MIR and a script that runs the effect analyses.
Two properties were targeted: **initialise-before-use** of once-initialised globals, and
**no sleeping in atomic mode**.

There were two iterations. The first implemented the textbook whole-program formulation
and turned out imprecise; analysing *why* reshaped the design.

## E.1 Iteration 1: whole-program inference over a class-hierarchy call graph

`prototypes/ctx-effects/`: a `rustc_private` driver (`stoic-ctx`), interposed on an ordinary
`cargo check` of the kernel, dumps per function: calls with their resolution kind, drop
sites, references to statics, and the guard-typed locals live at each call.
A script merges the 45 workspace crates into one graph, resolving trait-object and generic
calls by class-hierarchy analysis (every implementation of the method) and closure calls
through a single synthetic node (every closure).

### Scale

| | |
|---|---:|
| Crates / MIR bodies analysed | 45 / 39,885 |
| Call terminators / drop terminators | 112,011 / 8,781 |
| Calls: direct / trait-generic / `dyn` / fn-pointer / closure | 109,211 / 1,596 / 1,091 / 42 / 71 |
| Graph edges after resolution | 228,165 |
| Once-initialised globals (all `spin::Once`): total / in `aster_core` | 172 / 85 |
| Sites that read one and unwrap the result: total / in `aster_core` | 180 / 70 |
| Functions that (transitively) may sleep | 4,765 |
| Call sites with an atomic-mode guard live in the frame (8,412 with drop sites) | 7,037 |

The boot sequence was reconstructed from the sources: boot-protocol entry, OSTD
initialisation, application-processor start-up, kernel component stages
(with their dependency-derived priorities), the first kernel thread, and the first
process — including the detail that interrupts are enabled, and APs are running, *before*
kernel components initialise.

### Results

| Check | Result |
|---|---|
| Unwrapping reads of once-globals proved initialised, by local order alone | 10 of 180 |
| … with entry-point phases declared | 48 of 180 |
| Sleep-in-atomic warnings (live guard, callee may sleep) | 270 (170 in `aster_core`) |
| … of which with a call chain that involves no dynamic dispatch | 31 |
| Initialisation-order hazards confirmed | 0 |
| **Sleep-in-atomic hazards confirmed in source** | **1 family, 5 call sites** ([Findings](findings.md#g7-kernel-sleeping-while-holding-a-spin-lock-j6)) |

### Diagnosis

The analysis found a real bug among its top-ranked warnings, which speaks for the idea.
Its precision speaks against the formulation. The agent's own classification of the 2,359
unresolved initialisation obligations:

| Cause | Obligations |
|---|---:|
| Unrelated callbacks connected through the synthetic closure node | 2,178 |
| Receiver-insensitive resolution of ordinary trait calls | 99 |
| Callbacks assumed runnable from the first interrupt, earlier than their registration | 45 |
| Conditional or lazy initialisation not captured by the must-analysis | 32 |
| Other missing happens-before reasoning | 5 |

and of the 30 highest-ranked sleep warnings: 5 real, 16 caused by treating the initialiser
closure of an already-initialised `Once` as if it ran, 6 by dynamic dispatch to
implementations that cannot be the receiver, 3 by guard-tracking imprecision (a guard
moved into the callee; a stale reference).

Four of these five causes are artefacts of analysing *generic* code with *joined* callees.
None is inherent in the problem. They led directly to the modular formulation now in the
design chapter: monomorphic instances; declared effect bounds on interface traits;
callbacks as entry points with the facts of their registration site; a frame-local rule
for scoped effects; and interaction between the `init` fact and initialiser effects.

## E.2 Iteration 2: the modular formulation

{{#include generated/ctx-v2.md}}

## E.3 What the prototype does not establish

Neither iteration is a proof. The call graph is not closed (function pointers, assembly,
crates without MIR), drop glue is modelled partially, CPU-local cells are collapsed to one
identity, and the entry-point model is a hand-written list. The reports enumerate each
limitation with its direction — over-approximation, which costs precision, or possible
miss, which costs soundness — and the counts of affected sites.

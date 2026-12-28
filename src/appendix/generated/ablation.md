`prototypes/contract-ablation/` measures what a contract library buys, crate-wide, with
**no change to kernel code**: five complete runs after the baseline, four adding
contracts and one (L3) removing an incorrect model.

| Stage | Library added | Function declarations in the library | Bodies with zero diagnostics | Diagnostics |
|---|---|---:|---:|---:|
| baseline | none | 0 | 14,091 (66.4%) | 21,476 |
| L1 | Flux's own `core`/`alloc` specifications, ported to `no_std` | 221 | 14,123 (66.5%) | 21,026 |
| L2 | + unconditional contracts for audited OSTD and library functions (logging, guards, `Task::current`, `Arc` deref, …) | 246 | 14,580 (68.7%) | 15,463 |
| L3 | − an incorrect iterator model found in the imported specifications (see below) | 239 | 14,581 (68.7%) | 15,512 |
| L4 | + effect contracts (`Option`/`Result` combinators, `From`/`Into`, `?`) | 244 | 14,625 (68.9%) | 15,228 |
| L5 | + conditional contracts (atomic orderings, `copy_from_slice`, `Duration`, alignment, VM cursors) | 291 | **14,756 (69.5%)** | **14,782** |

The library column counts function declarations as written (a macro template counts
once): of the final 291, 148 carry an unconditional no-panic effect, 43 a conditional
one, and 100 only a refined signature.
This library removes 31% of the diagnostics. Making dependency MIR available
(B.4) removes 30% with no contracts at all. The two overlap — both mostly remove calls to
functions that never panic — and their combination was not measured.

Three observations.

**Richer contracts trade "unknown" for "unproved".**
Importing Flux's own specifications (L1) barely moves the count, because every `unwrap`
that was "call to a function that may panic" becomes "precondition `is_some` not shown":
refinement errors rise from 1 to 1,817. That is progress of a kind — the diagnostic now
states the missing fact — but it does not shrink the list.

**What is left after the library.** The agent's triage of the 14,782 remaining
diagnostics:

| Residual | Diagnostics | Share |
|---|---:|---:|
| Calls into code whose effect is still unknown: unaudited functions, callbacks, formatting | 6,657 | 45% |
| `unwrap`/`expect` whose precondition is not established | 1,632 | 11% |
| Functions audited as never panicking but still lacking a usable contract | 1,590 | 11% |
| Library functions with a real precondition and no contract yet | 1,514 | 10% |
| Indirect and generic calls without an effect bound | 1,289 | 9% |
| Tool limitations | 845 | 6% |
| Sleeping locks: need the context fact "not in atomic mode" | 575 | 4% |
| Explicit panics | 279 | 2% |
| Bounds, length, division conditions | 401 | 3% |

Of the 6,104 source-written functions in the crate, 3,203 (52%) are free of diagnostics;
the higher overall percentage comes from generated code (derives, macro expansions).

**The imported specifications contained an incorrect model.**
Flux's bundled contract for `Iterator::next` gives every iterator a finite "size" that
strictly decreases on each `Some`; Rust allows infinite and non-fused iterators.
The retained control shows the over-constraint: a valid iterator that returns `Some(0)`
for ever is *rejected* under the imported model (two postcondition errors) and verifies
once the model is removed. The other direction — a client of an iterator from an
unchecked crate being allowed to assume it is finite — follows from the same contract
but was not demonstrated with an accepted panicking program.
A second imported postcondition, for `Enumerate::next`, advanced its counter on `None`,
which the implementation does not. The agent removed both (L3) rather than build on them.
With the self-`Weak` idiom and the first classification of `Formatter::debug_struct`,
this is the third instance in this project of a contract that had been written down as
true and was not, and the strongest argument for the validation regime in
[Trust](../design/trust.md).

The same prototype implements the bookkeeping the design calls for:

* `ledger.py` turns a complete run into an **obligation ledger** — 11,416 distinct open
  obligations (identified by definition path, sink class, and ordinal, so that line-only
  edits do not change identities), 845 tool limitations, and a clean/open status for every
  body. It refuses filtered or incomplete runs.
* `ratchet.py` compares two ledgers. Between L3 and L5 it reports 694 obligations
  resolved and 13 *new* ones, and fails — correctly: all 13 are in one function on which
  the solver had previously timed out, so the richer library made visible what a timeout
  had hidden. An aggregate improvement does not excuse a new open obligation.
* `trust_ledger.py` extracts every assumption: 720 entries — 159 extern contract blocks,
  each with a source citation, 560 inherited exclusion attributes, and one inherited
  trusted helper in the library.

A note on labels: the stages above are called S1 to S5 in the prototype's files. The prototype's ledger also uses the sink classes S1–S5 as defined in
[Panics in Rust](../background/panics-in-rust.md), but its "S6" collects refinement
conditions it could not attribute to a sink (9 records), not drop glue and coroutine
resumption — Flux does not report those at all, which is the soundness gap described in
[Hardening](../design/hardening.md).

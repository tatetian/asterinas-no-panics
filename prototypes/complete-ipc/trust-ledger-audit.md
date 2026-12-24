# Ledger interpretation and audit scope

The ledger distinguishes checked kernel code, external contracts, and excluded
bodies. `scope` is part of each record. Counts must not combine the two new module
invariants with the 587 distinct inherited exclusions outside this module without saying so.
The latter are classified conservatively as INV, with their original failure
signatures and an explicit statement that their obligations remain unproved.
They are not newly established source contracts or 589 newly discovered IPC bugs.

`active-spec-items.json` enumerates each active external declaration/model item.
`extract-specs.py` expands the integer, conversion and atomic specification macros
for the 64-bit target, retaining their macro origins. It is an inventory tool,
not a verifier. `build-ledger.py` attaches the source-audit evidence and exact
contract text; `finalize-ledger.py` records the excluded bodies and audit corrections.
Model records ending `::@model` are associated-refinement implementations, separate
from their method declarations. Opaque external type records carry no invented
value property. For macro expansions `spec_line` is relative to the expanded
fragment; `macro_expansion` identifies the original invocation.

The previous ledger IDs are retained as aliases in `previous_ledger_id`.
The obsolete generic reference-PartialEq contract was removed from the final
ledger because it is absent from the active specs. The bitflags writer contract
now names the actual named-generic forwarding helper. The spin-lock contract is
generic in its guardian, with that guardian's effect made explicit.

Every actual argument panic condition retained by the experiment is either
encoded and checked (atomic orderings, allocator bounds, unwrap discriminants,
vector allocation sizes, slice bounds, nonzero window sizes and parse radix),
or explicitly allowed by the task to remain conditional (derive-formatting name
layout, context, generic effects, and the two isolated IPC invariants). The
integer conversion macros return errors for out-of-range values, not panics.
VM value I/O's default implementation constructs a correctly sized buffer;
fallible readers/writers reject short buffers. Its remaining condition is the
trait implementation's effect, not an invented caller buffer-length requirement.

The source audit also found unused inherited specifications that should not be
part of this experiment's active trust surface. `flux-core/src/lib.rs` no longer
imports ptr, alloc or task; `iter/mod.rs` no longer imports adapters. Iterator
adapter method signatures were removed. In particular the inactive Enumerate
spec incremented its counter even on None, whereas the source increments only
after a successful next. The active Range size model was corrected to return
zero for reversed ranges. No IPC diagnostics were hidden by these removals:
filtered and unfiltered checks were repeated afterwards.

`used_by` conservatively credits original module diagnostics to a contract. These
credits overlap: an ordering obligation and an isolated round-trip assumption
may share an indistinguishable generated span. They must not be summed as unique
diagnostics. The disposition JSON assigns exactly one technique to each starting
record, preserving multiplicity. Generated projection diagnostics omit their
owner, so those rows list invocation-level candidate ledger bodies; no precise
one-to-one attribution is invented. Each DERIVE body has its own ledger entry.

The proof boundary includes Flux/rustc, their built-in typing/effect semantics,
and the standard unsafe-code validity obligations. This does not establish
memory safety, termination, absence of allocation failure/abort, or a complete
model of implicit Drop and function-pointer effects. The final whole-crate run
still reports errors and caught checker failures outside IPC. No whole-kernel
panic-freedom claim follows from the module's zero count.

The inherited inventory has 589 rows. Two historical trusted-to-ignore duplicates
for configfs macro methods are merged into their final exclusion records, leaving
587 distinct inherited records. Their previous records remain in historical_records.

A second complete run changed one thing: the dependencies were compiled with
`-Zalways-encode-mir`, so that the MIR of *all* their functions — not only generic and
inlinable ones — is kept in crate metadata, where Flux's inference can read it.
No annotation or contract was added.

{{#include flux-mir-table.md}}

One compiler flag removes 30% of the diagnostics: about 5,100 call sites of functions that
never panic are now inferred as such, and `NoMIRAvailable` all but disappears.

What does *not* improve is as instructive. Most of the former "no MIR" sites become
`Transitive`: the callee's body was inspected, and something in it may panic.
For a lock acquisition that something is the deadlock or sleep-in-atomic check;
for `Arc::clone`, the reference-count overflow guard; for logging, the formatting machinery
behind a trait object. These are exactly the functions that need *declared* contracts with
a justification ([The Contract Library](../design/contracts.md)); inference alone cannot
supply them, and should not.

A third run additionally tried to run Flux *on* the 49 workspace crates that `aster-core`
depends on, so that they export Flux's own metadata (inferred effects and signatures).
Only 11 crates got that far. The others — OSTD among them — stopped on unsupported
constructs, internal errors, or ordinary refinement errors (Flux checks array bounds and
division even when panic freedom is not requested, and does not export metadata for a crate
with errors). The 11 crates changed the result marginally
(14,999 → 14,939 diagnostics).
Verifying the dependencies is therefore a project of its own, in the same shape as the one
for the core kernel, and the contract library is what decouples the two.

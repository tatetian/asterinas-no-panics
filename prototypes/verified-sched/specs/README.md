# Scheduler experiment contracts

Only `stoic-sched-specs` is linked into aster-core. It imports the copied `flux-core`
and `flux-alloc` no_std ports. `stoic-core-specs` and `stoic-ostd-specs` are retained
copies of the earlier experiment, **not linked**: their specialized atomic and
allocator assumptions are not part of this experiment. Do not link both atomic
models together.

`stoic-sched-specs` contains the new source-cited contracts. They model ranged
integer values, primitive conversion and arithmetic, atomic ordering rules,
non-panicking OSTD accessors, and BinaryHeap length for non-zero-sized elements.
The length bound is target-specific (x86_64). Atomic operations carry no stable
value-range model: attempts to express one were rejected or crashed Flux and
were removed. Lock acquisition, arbitrary guardians, allocation/collection
mutators, formatting, callbacks, and once-initialization are not declared total.

All extern specifications are trusted assumptions, not verification of the
external implementation. Each new function contract cites a local OSTD/kernel
file or the pinned Rust library source. Upstream contracts have their original
citations; `UPSTREAM.diff` records the earlier no_std port. The imported generic
contracts inherit the known implicit-Drop limitation of this Flux revision.
See the task report for the exact scope and negative-test evidence.

The copied package manifests use local absolute paths intentionally for this
offline experiment. `stoic-sched-specs/Cargo.toml` points to aster-exp5. Ordinary
Rust builds do not activate the cfg(flux) contracts.

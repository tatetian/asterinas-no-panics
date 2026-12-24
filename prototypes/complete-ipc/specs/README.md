# Active IPC specification crates

The clone at `/root/no-panic-tools/aster-exp8` points to these four crates.
`../trust-ledger.json` records every active external declaration/model item,
including expanded integer and atomic macro instances, plus module invariants,
derive exclusions, and separately scoped inherited outside-module exclusions.

Contracts are declarations, not library implementation proofs. Conditions that
Flux does not encode are explicit in `condition_not_modelled`. Generic formatting,
allocation, comparison, conversion, callback and destruction effects remain
conditional. The source is pinned to the installed nightly-2026-11-23 rust-src.

The inherited pointer, allocator and task spec modules and iterator adapters
remain on disk for provenance but are not imported by flux-core. The corresponding
Iterator adapter method specifications were removed. The Range size model now
returns zero for reversed ranges. See `../trust-ledger-audit.md`.

`../patches/specs.patch` is relative to the original verified-ipc seed;
`../patches/specs-pass2.patch` is relative to the first Round 3 pass.
`LICENSE.flux` is retained from the copied Flux specification source.

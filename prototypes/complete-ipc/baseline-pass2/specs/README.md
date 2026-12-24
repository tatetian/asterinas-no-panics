# Active IPC specification crates

These four crates are copies of `verified-ipc/specs`, with Round 3 changes.
The clone's `kernel/core/Cargo.toml` points here; `stoic-ostd-specs` points at
`/root/no-panic-tools/aster-exp8`, not the preserved previous clone.

New or strengthened contracts are catalogued in `../trust-ledger.json`.
This ledger is incomplete for inherited contracts; see
`../inherited-spec-inventory.json` and the A3 assessment in `../REPORT.md`.
`../patches/specs.patch` records the precise changes from the copied spec seed.

The Rust source citations use nightly-2026-11-23's locally installed rust-src.
The OSTD citations use the new clone. These are declared contracts: compiling
an extern-spec crate does not verify the external implementation.

`LICENSE.flux` is retained from the copied Flux specification source.

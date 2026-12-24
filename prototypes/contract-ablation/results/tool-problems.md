# Flux limitations by stage

Every listed diagnostic remains open. No new kernel exclusion was added. Full per-body messages/spans are in tool-problems.json.gz; the original stage JSON retains all diagnostics.

| Stage | Failure class | Diagnostics | Example function |
|---|---|---:|---|
| S1 | fixpoint sort/encoding crash | 4 | `device::misc::hwrng::{impl#3}::read_at` |
| S1 | solver timeout | 7 | `fs::fs_impls::overlayfs::inode::open::{impl#1}::emit_entries` |
| S1 | use of ignored static | 4 | `init::booted_from_rootfs` |
| S1 | unsupported associated function | 838 | `arch::cpu::_::_::_::_#1::{impl#0}::project` |
| S2 | fixpoint sort/encoding crash | 3 | `device::misc::hwrng::{impl#3}::read_at` |
| S2 | solver timeout | 3 | `fs::fs_impls::overlayfs::inode::open::{impl#1}::emit_entries` |
| S2 | use of ignored static | 4 | `init::booted_from_rootfs` |
| S2 | unsupported associated function | 838 | `arch::cpu::_::_::_::_#1::{impl#0}::project` |
| S3 | fixpoint sort/encoding crash | 1 | `device::misc::hwrng::{impl#3}::read_at` |
| S3 | solver timeout | 3 | `fs::fs_impls::overlayfs::inode::open::{impl#1}::emit_entries` |
| S3 | use of ignored static | 4 | `init::booted_from_rootfs` |
| S3 | unsupported associated function | 838 | `arch::cpu::_::_::_::_#1::{impl#0}::project` |
| S4 | fixpoint sort/encoding crash | 1 | `device::misc::hwrng::{impl#3}::read_at` |
| S4 | solver timeout | 2 | `fs::fs_impls::overlayfs::inode::open::{impl#1}::emit_entries` |
| S4 | use of ignored static | 4 | `init::booted_from_rootfs` |
| S4 | unsupported associated function | 838 | `arch::cpu::_::_::_::_#1::{impl#0}::project` |
| S5 | fixpoint sort/encoding crash | 1 | `device::misc::hwrng::{impl#3}::read_at` |
| S5 | solver timeout | 2 | `fs::fs_impls::overlayfs::inode::open::{impl#1}::emit_entries` |
| S5 | use of ignored static | 4 | `init::booted_from_rootfs` |
| S5 | unsupported associated function | 838 | `arch::cpu::_::_::_::_#1::{impl#0}::project` |

## Setup failures and controls

- Cargo cannot resolve target.cfg(flux) dependencies introduced only by Flux; optional feature wiring solves this.
- Arc<Global> Clone specialization does not match the generic extern impl parameters. The final library uses the generic allocator-dependent effect.
- Guard Deref signatures require exact explicit lifetimes and associated-type projection; Self::Target was ambiguous.
- Splitting anonymous-lifetime VM specs across impl blocks duplicates extern lifetime specs. Methods now share one block.
- Imported Iterator trait signatures reject valid infinite iterators. The one-body control in repros/iterator-control reproduces this and passes after repair.
- A direct invalid atomic ordering control is rejected by a rustc lint, so it is not counted as Flux evidence. The negative Flux control takes arbitrary Ordering.
- Include filters applied to spec declarations can hide the very library under test. The capture wrapper removes include filtering for dependencies; only unfiltered kernel runs supply measurements.

Inherited exclusion reasons and source locations are preserved in inputs/exclusions.json and inputs/exclusion-coverage.json. The final trust ledger records every physical inherited annotation.

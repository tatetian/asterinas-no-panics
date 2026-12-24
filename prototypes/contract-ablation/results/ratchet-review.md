# Ratchet review: S3 to S5

Observed CLI exit codes: 1 for S3→S5 (13 new, 694 resolved IDs, no lost bodies); 0 for S5→S5.

All new IDs belong to Vmar::remap. S3 emitted only a solver timeout; S5 emits 15 diagnostics grouped into 13 obligations. Counts here demonstrate newly visible obligations, not a runtime regression. Same-ID condition changes are not detected by this prototype.

| ID | Condition |
|---|---|
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::1` | `core::option::{impl#0}::map` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::2` | `#[sig(fn(Option<T>[true]) -> T)]` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::3` | `core::option::{impl#0}::as_deref_mut` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::4` | `#[sig(fn(Option<T>[true]) -> T)]` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S2::1` | `core::panicking::assert_failed` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::5` | `core::option::{impl#3}::cloned` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::6` | `core::option::{impl#0}::as_deref_mut` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S4::1` | `ostd::sync::rwmutex::{impl#1}::write` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::7` | `core::option::{impl#0}::as_deref_mut` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::8` | `#[sig(fn(Option<T>[true]) -> T)]` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S4::2` | `ostd::sync::mutex::{impl#1}::lock` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::9` | `core::option::{impl#0}::as_deref_mut` |
| `aster_core::vm::vmar::vmar_impls::remap::{impl#0}::remap::S3::10` | `core::option::{impl#0}::as_deref_mut` |

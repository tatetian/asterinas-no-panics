| Pattern | Verdict | Spec/proof lines | Rust Δ (+/−) | rustc | Bad: proof/front end | Good time (s) | Features / blocker |
|---|---|---:|---:|:---:|:---:|---:|---|
| [P01](p01_guarded_index.rs) | verified-annotated | 7 | 0 (+0/−0) | yes | 2/0 | 0.992 | Attribute marking; branch-sensitive bounds |
| [P02](p02_newtype_index.rs) | verified-rewritten | 19 | 0 (+0/−0) | yes | 2/0 | 1.502 | TryFromSpecImpl; constructor/get contracts |
| [P03](p03_loop_index.rs) | verified-rewritten | 23 | 6 (+5/−1) | yes | 2/0 | 1.179 | Loop/field invariants; bounded pow replaced |
| [P04](p04_nonzero_divisor.rs) | needs-trusted | 10 | 0 (+0/−0) | yes | 2/0 | 0.870 | Constructor contracts; trusted ilog2 spec |
| [P05](p05_lifecycle_option.rs) | not-expressible | 12 | 0 (+0/−0) | yes | 0/2 | 0.663 | Blocked: RefCell and mapped Ref |
| [P06](p06_dynamic_type.rs) | not-expressible | 10 | 0 (+0/−0) | yes | 0/2 | 0.646 | Blocked: Any trait/type erasure |
| [P07](p07_weak_upgrade.rs) | not-expressible | 14 | 0 (+0/−0) | yes | 0/2 | 0.656 | Blocked: Weak; cyclic construction |
| [P08](p08_init_once.rs) | not-expressible | 8 | 0 (+0/−0) | yes | 0/2 | 0.649 | Blocked: static contract, OnceLock |
| [P09](p09_task_context.rs) | not-expressible | 15 | 0 (+0/−0) | yes | 0/2 | 0.687 | Blocked: TLS/RefCell; RAII context restoration |
| [P10](p10_refcell_borrow.rs) | not-expressible | 8 | 0 (+0/−0) | yes | 0/2 | 0.679 | Blocked: RefCell and borrow effects |
| [P11](p11_locked_collection.rs) | not-expressible | 11 | 0 (+0/−0) | yes | 0/2 | 0.660 | Blocked: std Mutex/MutexGuard |
| [P12](p12_ostd_contract.rs) | verified-rewritten | 20 | 23 (+10/−13) | yes | 2/0 | 1.295 | Exclusive Segment; Result and reader contracts; bit vectors |
| [P13](p13_caller_assert.rs) | verified-rewritten | 10 | 2 (+1/−1) | yes | 2/0 | 1.000 | Caller requires; map closure refactor |
| [P14](p14_range_unreachable.rs) | verified-rewritten | 13 | 0 (+0/−0) | yes | 2/0 | 1.886 | NonZero constructor; loop invariant; bit-vector proof |
| [P15](p15_trait_dispatch.rs) | verified-rewritten | 18 | 16 (+13/−3) | yes | 2/0 | 1.741 | Arc<dyn Inode>; verified trait impls; slice refactors |
| [P16](p16_iterator_closure.rs) | verified-rewritten | 29 | 12 (+7/−5) | yes | 2/0 | 1.354 | Closure requires/ensures; existential witness; iterator specs |
| [P17](p17_conversions.rs) | needs-trusted | 21 | 7 (+4/−3) | yes | 2/0 | 1.834 | Trusted byte/array conversions; native-width fact |
| [P18](p18_time_arithmetic.rs) | needs-trusted | 29 | 19 (+14/−5) | yes | 2/0 | 1.004 | Trusted Duration view and methods/operators |
| [P19](p19_strings_formatting.rs) | not-expressible | 13 | 0 (+0/−0) | yes | 1/2 | 0.793 | Blocked: formatting/UTF-8 coverage |
| [P20](p20_sleep_in_atomic.rs) | not-expressible | 21 | 0 (+0/−0) | yes | 0/2 | 0.811 | Blocked: TLS, Cell, guard Drop effects |

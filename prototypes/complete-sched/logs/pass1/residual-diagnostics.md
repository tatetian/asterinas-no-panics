# Final residual scheduler diagnostics

Raw primary locations and definition ownership are counted separately.

| Owner | Module call site | Raw primary | Obligation |
|---|---|---|---|
| `<sched::sched_class::fair::FairClassRq as sched::sched_class::SchedClassRq>::enqueue` | kernel/core/src/sched/sched_class/fair.rs:274 | kernel/core/src/sched/sched_class/fair.rs:274 | Queue length must leave room for amortized growth (both usize length and byte-capacity conditions). |
| `<sched::sched_class::fair::FairClassRq as sched::sched_class::SchedClassRq>::enqueue` | kernel/core/src/sched/sched_class/fair.rs:274 | kernel/core/src/sched/sched_class/fair.rs:274 | Queue length must leave room for amortized growth (both usize length and byte-capacity conditions). |
| `<sched::sched_class::idle::IdleClassRq as sched::sched_class::SchedClassRq>::enqueue` | kernel/core/src/sched/sched_class/idle.rs:34 | /root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/panic.rs:61 | The asserted scheduler lifecycle/singleton condition remains unproved. |
| `<sched::sched_class::stop::StopClassRq as sched::sched_class::SchedClassRq>::enqueue` | kernel/core/src/sched/sched_class/stop.rs:35 | /root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/panic.rs:61 | The asserted scheduler lifecycle/singleton condition remains unproved. |
| `<sched::sched_class::ClassScheduler as ostd::task::scheduler::Scheduler>::enqueue` | kernel/core/src/sched/sched_class/mod.rs:228 | /root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/macros/mod.rs:293 | The asserted scheduler lifecycle/singleton condition remains unproved. |
| `sched::sched_class::ClassScheduler::select_cpu` | kernel/core/src/sched/sched_class/mod.rs:307 | /root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/src/macros/mod.rs:293 | The asserted scheduler lifecycle/singleton condition remains unproved. |
| `sched::sched_class::real_time::PrioArray::enqueue` | kernel/core/src/sched/sched_class/real_time.rs:128 | kernel/core/src/sched/sched_class/real_time.rs:128 | Queue length must leave room for amortized growth (both usize length and byte-capacity conditions). |
| `sched::sched_class::real_time::PrioArray::enqueue` | kernel/core/src/sched/sched_class/real_time.rs:128 | kernel/core/src/sched/sched_class/real_time.rs:128 | Queue length must leave room for amortized growth (both usize length and byte-capacity conditions). |

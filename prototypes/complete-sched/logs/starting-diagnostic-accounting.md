# Starting diagnostic accounting

Each row maps a starting diagnostic to its closure technique; this is not an independent contract ablation measurement.

| ID | Source | Technique | Ledger support |
|---|---|---|---|
| S001 | kernel/core/src/sched/sched_class/policy.rs:120 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S002 | kernel/core/src/sched/sched_class/time.rs:27 | Clock context plus bounded GCD fix | ostd::arch::tsc_freq |
| S003 | kernel/core/src/sched/sched_class/time.rs:14 | Clock context plus bounded GCD fix | ostd::arch::tsc_freq |
| S004 | kernel/core/src/sched/sched_class/time.rs:12 | Clock context plus bounded GCD fix | ostd::arch::tsc_freq; spin::once::Once<T, R>::call_once |
| S005 | kernel/core/src/sched/sched_class/time.rs:39 | Clock context plus bounded GCD fix | ostd::arch::tsc_freq; spin::once::Once<T, R>::call_once |
| S006 | kernel/core/src/sched/sched_class/time.rs:41 | Clock context plus bounded GCD fix | ostd::arch::tsc_freq |
| S007 | kernel/core/src/sched/sched_class/fair.rs:144 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S008 | kernel/core/src/sched/sched_class/fair.rs:168 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S009 | kernel/core/src/sched/sched_class/fair.rs:189 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_fmt |
| S010 | kernel/core/src/sched/sched_class/fair.rs:277 | Widen fair time-slice arithmetic (fix proposal) | <u128 as core::convert::From<u64>>::from |
| S011 | kernel/core/src/sched/sched_class/fair.rs:296 | A3/P2 amortised-growth assumption | alloc::collections::BinaryHeap<T, A>::push |
| S012 | kernel/core/src/sched/sched_class/fair.rs:283 | Carry checked Task/Thread pairs in queues |  |
| S013 | kernel/core/src/sched/sched_class/fair.rs:308 | Source-cited library/OSTD contract | alloc::collections::BinaryHeap<T, A>::pop |
| S014 | kernel/core/src/sched/sched_class/fair.rs:310 | Carry checked Task/Thread pairs in queues |  |
| S015 | kernel/core/src/sched/sched_class/fair.rs:330 | Proved nonzero atomic weight domain | core::sync::atomic::Atomic |
| S016 | kernel/core/src/sched/sched_class/idle.rs:30 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_fmt |
| S017 | kernel/core/src/sched/sched_class/idle.rs:28 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_fmt |
| S018 | kernel/core/src/sched/sched_class/idle.rs:39 | CFG/P1 release assertions | configuration::release_debug_assertions_off |
| S019 | kernel/core/src/sched/sched_class/real_time.rs:104 | Carry checked Task/Thread pairs in queues |  |
| S020 | kernel/core/src/sched/sched_class/real_time.rs:96 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S021 | kernel/core/src/sched/sched_class/real_time.rs:101 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugList<'a, 'b>::entries |
| S022 | kernel/core/src/sched/sched_class/real_time.rs:101 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S023 | kernel/core/src/sched/sched_class/real_time.rs:96 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S024 | kernel/core/src/sched/sched_class/real_time.rs:98 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S025 | kernel/core/src/sched/sched_class/real_time.rs:98 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugList<'a, 'b>::entries |
| S026 | kernel/core/src/sched/sched_class/real_time.rs:98 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S027 | kernel/core/src/sched/sched_class/real_time.rs:98 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::array::BitArray<A, O> as core::ops::Deref>::deref |
| S028 | kernel/core/src/sched/sched_class/real_time.rs:96 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S029 | kernel/core/src/sched/sched_class/real_time.rs:98 | Length-indexed bitvec contracts and bitmap recovery fix | bitvec::slice::BitSlice<T, O>::iter_ones |
| S030 | kernel/core/src/sched/sched_class/real_time.rs:101 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S031 | kernel/core/src/sched/sched_class/real_time.rs:125 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::slice::IterOnes<'a, T, O> as core::iter::Iterator>::next |
| S032 | kernel/core/src/sched/sched_class/real_time.rs:131 | Length-indexed bitvec contracts and bitmap recovery fix | bitvec::slice::BitSlice<T, O>::set |
| S033 | kernel/core/src/sched/sched_class/real_time.rs:131 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::array::BitArray<A, O> as core::ops::DerefMut>::deref_mut |
| S034 | kernel/core/src/sched/sched_class/real_time.rs:128 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::slice::IterOnes<'a, T, O> as core::iter::Iterator>::next; alloc::collections::VecDeque<T, A>::pop_front |
| S035 | kernel/core/src/sched/sched_class/real_time.rs:128 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::slice::IterOnes<'a, T, O> as core::iter::Iterator>::next; alloc::collections::VecDeque<T, A>::pop_front |
| S036 | kernel/core/src/sched/sched_class/real_time.rs:127 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::slice::IterOnes<'a, T, O> as core::iter::Iterator>::next; alloc::collections::VecDeque<T, A>::pop_front |
| S037 | kernel/core/src/sched/sched_class/real_time.rs:124 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::array::BitArray<A, O> as core::ops::Deref>::deref |
| S038 | kernel/core/src/sched/sched_class/real_time.rs:124 | Length-indexed bitvec contracts and bitmap recovery fix | bitvec::slice::BitSlice<T, O>::iter_ones |
| S039 | kernel/core/src/sched/sched_class/real_time.rs:137 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::slice::IterOnes<'a, T, O> as core::iter::Iterator>::next |
| S040 | kernel/core/src/sched/sched_class/real_time.rs:137 | Length-indexed bitvec contracts and bitmap recovery fix | bitvec::slice::BitSlice<T, O>::iter_ones |
| S041 | kernel/core/src/sched/sched_class/real_time.rs:137 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::array::BitArray<A, O> as core::ops::Deref>::deref |
| S042 | kernel/core/src/sched/sched_class/real_time.rs:167 | Source-cited library/OSTD contract | core::array::from_fn |
| S043 | kernel/core/src/sched/sched_class/real_time.rs:168 | Source-cited library/OSTD contract |  |
| S044 | kernel/core/src/sched/sched_class/real_time.rs:192 | Proved atomic priority range | <core::sync::atomic::AtomicU8 as core::convert::From<u8>>::from |
| S045 | kernel/core/src/sched/sched_class/real_time.rs:190 | Carry checked Task/Thread pairs in queues |  |
| S046 | kernel/core/src/sched/sched_class/real_time.rs:209 | Source-cited library/OSTD contract | core::option::Option<T>::or_else |
| S047 | kernel/core/src/sched/sched_class/real_time.rs:229 | Equivalent explicit comparison/loop/refined combinator |  |
| S048 | kernel/core/src/sched/sched_class/stop.rs:31 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_fmt |
| S049 | kernel/core/src/sched/sched_class/stop.rs:29 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_fmt |
| S050 | kernel/core/src/sched/sched_class/stop.rs:40 | CFG/P1 release assertions | configuration::release_debug_assertions_off |
| S051 | kernel/core/src/sched/sched_class/mod.rs:48 | Source-cited library/OSTD contract | alloc::boxed::Box<T, A>::leak |
| S052 | kernel/core/src/sched/sched_class/mod.rs:48 | Source-cited library/OSTD contract | alloc::boxed::Box<T>::new |
| S053 | kernel/core/src/sched/sched_class/mod.rs:51 | Source-cited library/OSTD contract | ostd::task::scheduler::inject_scheduler |
| S054 | kernel/core/src/sched/sched_class/mod.rs:60 | Source-cited library/OSTD contract | ostd::task::scheduler::enable_preemption_on_cpu |
| S055 | kernel/core/src/sched/sched_class/mod.rs:229 | CFG/P1 release assertions | configuration::release_debug_assertions_off |
| S056 | kernel/core/src/sched/sched_class/mod.rs:244 | Equivalent explicit comparison/loop/refined combinator |  |
| S057 | kernel/core/src/sched/sched_class/mod.rs:229 | Equivalent explicit comparison/loop/refined combinator |  |
| S058 | kernel/core/src/sched/sched_class/mod.rs:236 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S059 | kernel/core/src/sched/sched_class/mod.rs:228 | Source-cited library/OSTD contract | ostd::task::AtomicCpuId::set_if_is_none |
| S060 | kernel/core/src/sched/sched_class/mod.rs:236 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S061 | kernel/core/src/sched/sched_class/mod.rs:248 | Equivalent explicit comparison/loop/refined combinator |  |
| S062 | kernel/core/src/sched/sched_class/mod.rs:239 | Source-cited library/OSTD contract | ostd::task::AtomicCpuId::set_if_is_none |
| S063 | kernel/core/src/sched/sched_class/mod.rs:236 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S064 | kernel/core/src/sched/sched_class/mod.rs:223 | Source-cited library/OSTD contract | <alloc::sync::Arc<T, A> as core::clone::Clone>::clone |
| S065 | kernel/core/src/sched/sched_class/mod.rs:285 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S066 | kernel/core/src/sched/sched_class/mod.rs:285 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S067 | kernel/core/src/sched/sched_class/mod.rs:285 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S068 | kernel/core/src/sched/sched_class/mod.rs:295 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S069 | kernel/core/src/sched/sched_class/mod.rs:302 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId; ostd::util::id_set::AtomicIdSet<I>::load |
| S070 | kernel/core/src/sched/sched_class/mod.rs:314 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S071 | kernel/core/src/sched/sched_class/mod.rs:299 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S072 | kernel/core/src/sched/sched_class/mod.rs:314 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S073 | kernel/core/src/sched/sched_class/mod.rs:309 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S074 | kernel/core/src/sched/sched_class/mod.rs:309 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S075 | kernel/core/src/sched/sched_class/mod.rs:295 | CFG/P1 release assertions | configuration::release_debug_assertions_off |
| S076 | kernel/core/src/sched/sched_class/mod.rs:314 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S077 | kernel/core/src/sched/sched_class/mod.rs:297 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S078 | kernel/core/src/sched/sched_class/mod.rs:327 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S079 | kernel/core/src/sched/sched_class/mod.rs:327 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S080 | kernel/core/src/sched/sched_class/mod.rs:327 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S081 | kernel/core/src/sched/sched_class/mod.rs:342 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S082 | kernel/core/src/sched/sched_class/mod.rs:344 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S083 | kernel/core/src/sched/sched_class/mod.rs:342 | CPU-count refinements and explicit bounded traversal | ostd::cpu::num_cpus; ostd::cpu::CpuId |
| S084 | kernel/core/src/sched/sched_class/mod.rs:350 | Source-cited library/OSTD contract | core::option::Option<T>::or_else |
| S085 | kernel/core/src/sched/sched_class/mod.rs:355 | Source-cited library/OSTD contract | <alloc::sync::Arc<T, A> as core::clone::Clone>::clone |
| S086 | kernel/core/src/sched/sched_class/mod.rs:444 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S087 | kernel/core/src/sched/sched_class/mod.rs:443 | Equivalent explicit comparison/loop/refined combinator |  |
| S088 | kernel/core/src/sched/stats/loadavg.rs:40 | Declared lock/guardian context | ostd::sync::RwLock<T, G>::read |
| S089 | kernel/core/src/sched/stats/loadavg.rs:76 | Bounded scalar load-average arithmetic | aster_util::fixed_point::FixedU32<FRAC_BITS>::raw; aster_util::fixed_point::FixedU32<FRAC_BITS>::from_raw |
| S090 | kernel/core/src/sched/stats/loadavg.rs:76 | Bounded scalar load-average arithmetic | aster_util::fixed_point::FixedU32<FRAC_BITS>::raw; aster_util::fixed_point::FixedU32<FRAC_BITS>::from_raw |
| S091 | kernel/core/src/sched/stats/loadavg.rs:76 | Bounded scalar load-average arithmetic | aster_util::fixed_point::FixedU32<FRAC_BITS>::raw; aster_util::fixed_point::FixedU32<FRAC_BITS>::from_raw |
| S092 | kernel/core/src/sched/stats/loadavg.rs:76 | Bounded scalar load-average arithmetic | aster_util::fixed_point::FixedU32<FRAC_BITS>::raw; aster_util::fixed_point::FixedU32<FRAC_BITS>::from_raw |
| S093 | kernel/core/src/sched/stats/scheduler_stats.rs:17 | Declared singleton/registration context | spin::once::Once<T, R>::call_once |
| S094 | kernel/core/src/sched/stats/scheduler_stats.rs:20 | Declared singleton/registration context | ostd::timer::register_callback_on_cpu |
| S095 | kernel/core/src/sched/stats/scheduler_stats.rs:36 | Declared singleton/registration context | spin::once::Once<T, R>::get |
| S096 | kernel/core/src/sched/stats/scheduler_stats.rs:36 | Declared singleton/registration context | spin::once::Once<T, R>::get |
| S097 | kernel/core/src/sched/nice.rs:12 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugTuple<'a, 'b>::field; core::fmt::DebugTuple<'a, 'b>::finish |
| S098 | kernel/core/src/sched/nice.rs:13 | Source-cited library/OSTD contract | <aster_util::ranged_integer::RangedI8<MIN, MAX> as core::cmp::PartialEq>::eq |
| S099 | kernel/core/src/sched/nice.rs:13 | Source-cited library/OSTD contract | <aster_util::ranged_integer::RangedI8<MIN, MAX> as core::cmp::PartialEq>::eq |
| S100 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S101 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S102 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S103 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S104 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S105 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S106 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S107 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S108 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S109 | kernel/core/src/sched/nice.rs:17 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S110 | kernel/core/src/sched/nice.rs:18 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugTuple<'a, 'b>::field; core::fmt::DebugTuple<'a, 'b>::finish |
| S111 | kernel/core/src/sched/sched_class/policy.rs:15 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S112 | kernel/core/src/sched/sched_class/policy.rs:15 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_str |
| S113 | kernel/core/src/sched/sched_class/policy.rs:15 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugTuple<'a, 'b>::field; core::fmt::DebugTuple<'a, 'b>::finish |
| S114 | kernel/core/src/sched/sched_class/policy.rs:20 | Source-cited library/OSTD contract | <aster_util::ranged_integer::RangedI8<MIN, MAX> as core::cmp::PartialEq>::eq |
| S115 | kernel/core/src/sched/sched_class/policy.rs:15 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S116 | kernel/core/src/sched/sched_class/policy.rs:20 | Equivalent explicit comparison/loop/refined combinator |  |
| S117 | kernel/core/src/sched/sched_class/policy.rs:15 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S118 | kernel/core/src/sched/sched_class/policy.rs:21 | Equivalent explicit comparison/loop/refined combinator |  |
| S119 | kernel/core/src/sched/sched_class/policy.rs:23 | Equivalent explicit comparison/loop/refined combinator |  |
| S120 | kernel/core/src/sched/sched_class/policy.rs:37 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_str |
| S121 | kernel/core/src/sched/sched_class/policy.rs:37 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S122 | kernel/core/src/sched/sched_class/policy.rs:37 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S123 | kernel/core/src/sched/sched_class/policy.rs:71 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_str |
| S124 | kernel/core/src/sched/sched_class/policy.rs:71 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S125 | kernel/core/src/sched/sched_class/policy.rs:71 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S126 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S127 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S128 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S129 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S130 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S131 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S132 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S133 | kernel/core/src/sched/sched_class/policy.rs:90 | Narrow atomic API and prove stable admissible values | core::sync::atomic::Atomic |
| S134 | kernel/core/src/sched/sched_class/policy.rs:91 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugTuple<'a, 'b>::field; core::fmt::DebugTuple<'a, 'b>::finish |
| S135 | kernel/core/src/sched/sched_class/policy.rs:101 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S136 | kernel/core/src/sched/sched_class/policy.rs:126 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S137 | kernel/core/src/sched/sched_class/policy.rs:159 | Declared lock/guardian context | ostd::sync::SpinLock<T, G>::lock |
| S138 | kernel/core/src/sched/sched_class/fair.rs:125 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S139 | kernel/core/src/sched/sched_class/fair.rs:225 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S140 | kernel/core/src/sched/sched_class/real_time.rs:25 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S141 | kernel/core/src/sched/sched_class/real_time.rs:25 | FMT family and explicit equivalent Debug implementations | core::fmt::Formatter<'a>::write_str |
| S142 | kernel/core/src/sched/sched_class/real_time.rs:25 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S143 | kernel/core/src/sched/sched_class/real_time.rs:25 | Source-cited library/OSTD contract | core::intrinsics::discriminant_value |
| S144 | kernel/core/src/sched/sched_class/real_time.rs:67 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S145 | kernel/core/src/sched/sched_class/real_time.rs:119 | Length-indexed bitvec contracts and bitmap recovery fix | bitvec::slice::BitSlice<T, O>::set |
| S146 | kernel/core/src/sched/sched_class/real_time.rs:119 | Length-indexed bitvec contracts and bitmap recovery fix | <bitvec::array::BitArray<A, O> as core::ops::DerefMut>::deref_mut |
| S147 | kernel/core/src/sched/sched_class/real_time.rs:117 | A3/P2 amortised-growth assumption | alloc::collections::VecDeque<T, A>::push_back |
| S148 | kernel/core/src/sched/sched_class/real_time.rs:153 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S149 | kernel/core/src/sched/sched_class/mod.rs:145 | FMT family and explicit equivalent Debug implementations | core::fmt::DebugStruct<'a, 'b>::field; core::fmt::DebugStruct<'a, 'b>::finish |
| S150 | kernel/core/src/sched/sched_class/mod.rs:200 | Expose lock guard; invoke callback in its effect scope |  |
| S151 | kernel/core/src/sched/stats/loadavg.rs:67 | Declared lock/guardian context | ostd::sync::RwLock<T, G>::write |
| S152 | kernel/core/src/sched/stats/loadavg.rs:65 | Bounded scalar load-average arithmetic | aster_util::fixed_point::FixedU32<FRAC_BITS>::saturating_from_num |

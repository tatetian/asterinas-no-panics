from pathlib import Path
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched/sched_class');S=O/'specs/stoic-sched-specs/src'
p=S/'lib.rs';s=p.read_text();s=s.replace('#![no_std]', '#![no_std]\n#![cfg_attr(flux, flux::defs { fn cpu_count() -> int; })]');p.write_text(s)
p=S/'ostd.rs';s=p.read_text().replace('1 <= n && n <= 4294967295','n == crate::cpu_count() && 1 <= n && n <= 4294967295').replace('0 <= id && id <= 4294967295','0 <= id && id < crate::cpu_count() && id <= 4294967295');s+='''
#[extern_spec]
impl CpuId {
    #[no_panic]
    #[sig(fn(u32[@id]) -> CpuId[id] requires id < crate::cpu_count())]
    fn new(raw_id: u32) -> CpuId;
}
mod cpu_current {
    use super::*;
    #[extern_spec]
    impl CpuId {
        #[no_panic]
        fn current_racy() -> CpuId;
    }
}
#[extern_spec]
impl<I: ostd::util::id_set::Id> ostd::util::id_set::IdSet<I> {
    #[no_panic]
    fn contains(&self, id: I) -> bool;
}
#[extern_spec]
impl<I: ostd::util::id_set::Id> ostd::util::id_set::AtomicIdSet<I> {
    #[no_panic]
    #[sig(fn(&Self, core::sync::atomic::Ordering{o: o != core::sync::atomic::Ordering::AcqRel}) -> ostd::util::id_set::IdSet<I>)]
    fn load(&self, ordering: core::sync::atomic::Ordering) -> ostd::util::id_set::IdSet<I>;
}
''';p.write_text(s)
p=O/'specs/flux-alloc/src/vec/mod.rs';s=p.read_text().replace('#[spec(fn(self: &mut Vec<T, A>[@n], T) ensures self: Vec<T, A>[n+1])]', '#[no_panic]\n    #[spec(fn(self: &mut Vec<T, A>[@n], T) requires n < 18446744073709551615 && (n + 1) * T::size_of() <= 9223372036854775807 ensures self: Vec<T, A>[n+1])]');p.write_text(s)
p=S/'extra.rs';s=p.read_text();s+='''
#[extern_spec]
impl<T, A: Allocator> alloc::vec::Vec<T, A> {
    #[no_panic]
    #[sig(fn(alloc::vec::Vec<T, A>[@n]) -> Box<[T][n], A>)]
    fn into_boxed_slice(self) -> Box<[T], A>;
}
''';s=s.replace('    fn get(&self) -> Option<&T>;', '    #[sig(fn(&spin::once::Once<T, R>) -> Option<&T>[true])]\n    fn get(&self) -> Option<&T>;');p.write_text(s)
p=R/'mod.rs';s=p.read_text().replace('use alloc::{boxed::Box, sync::Arc};','use alloc::{boxed::Box, sync::Arc, vec::Vec};').replace('PinCurrentCpu, all_cpus','PinCurrentCpu, num_cpus')
s=s.replace('    rqs: Box<[SpinLock<PerCpuClassRqSet, LocalIrqDisabled>]>,','    #[cfg_attr(flux, flux::field(Box<[SpinLock<PerCpuClassRqSet, LocalIrqDisabled>][stoic_sched_specs::cpu_count()]>))]\n    rqs: Box<[SpinLock<PerCpuClassRqSet, LocalIrqDisabled>]>,')
s=s.replace('''        ClassScheduler {
            rqs: all_cpus().map(class_rq).collect(),''','''        let count = num_cpus();
        let mut rqs = Vec::new();
        let mut id = 0;
        while id < count {
            rqs.push(class_rq(CpuId::new(id as u32)));
            id += 1;
        }
        ClassScheduler {
            rqs: rqs.into_boxed_slice(),''')
s=s.replace('let guard = disable_local();\n\n        let mut selected = guard.current_cpu();','let _guard = disable_local();\n\n        let mut selected = CpuId::current_racy();')
a=s.index('        match self.last_chosen_cpu.get()');b=s.index('        self.last_chosen_cpu.set_anyway',a)
s=s[:a]+'''        let count = num_cpus();
        let start = match self.last_chosen_cpu.get() {
            Some(cpu) => u32::from(cpu) as usize + 1,
            None => 0,
        };
        let mut id = start;
        while id < count {
            let candidate = CpuId::new(id as u32);
            if affinity.contains(candidate) {
                self.consider_cpu(candidate, &mut minimum_load, &mut selected);
            }
            id += 1;
        }
        id = 0;
        while id < start {
            let candidate = CpuId::new(id as u32);
            if affinity.contains(candidate) {
                self.consider_cpu(candidate, &mut minimum_load, &mut selected);
            }
            id += 1;
        }

'''+s[b:]
a=s.index('    /// Returns a cycling iterator');b=s.index('\n}\n\nimpl PerCpuClassRqSet',a);s=s[:a]+s[b:];p.write_text(s)
p=R/'time.rs';s=p.read_text();a=s.index('    let mut a = 1_000_000_000;');b=s.index('\n}\n',a);s=s[:a]+'''    let mut state = GcdState { a: 1_000_000_000, b: freq % 1_000_000_000 };
    while state.b != 0 {
        let remainder = state.a % state.b;
        state = GcdState { a: state.b, b: remainder };
    }
    (1_000_000_000 / state.a, freq / state.a)'''+s[b:];s+='''
struct GcdState {
    #[cfg_attr(flux, flux::field(u64{a: 0 < a && a <= 1000000000}))]
    a: u64,
    #[cfg_attr(flux, flux::field(u64{b: b < 1000000000}))]
    b: u64,
}
''';p.write_text(s)

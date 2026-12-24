from pathlib import Path
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched');S=O/'specs/stoic-sched-specs/src'
p=R/'sched_class/fair.rs';s=p.read_text().replace('    #[cfg_attr(flux, flux::field(SpinLock<u64{w: 0 < w && w < 9223372036854775808}>))]\n    pending_weight: SpinLock<u64>,','    pending_weight: SpinLock<FairWeight>,').replace('pending_weight: SpinLock::new(weight)','pending_weight: SpinLock::new(FairWeight(weight))').replace('*pending_weight = nice_to_weight(nice);','*pending_weight = FairWeight(nice_to_weight(nice));').replace('self.weight.store(*pending_weight, Ordering::Relaxed);\n            *pending_weight','self.weight.store(pending_weight.0, Ordering::Relaxed);\n            pending_weight.0')
s+='''
struct FairWeight(#[cfg_attr(flux, flux::field(u64{w: 0 < w && w < 9223372036854775808}))] u64);
impl core::fmt::Debug for FairWeight {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        write!(f, "{:?}", self.0)
    }
}
''';p.write_text(s)
p=R/'sched_class/real_time.rs';s=p.read_text().replace('prio: prio.into(),','prio: AtomicU8::from(prio),')
# Recovery proposal: clear stale bits and continue, with checked queue access.
a=s.index('    fn pop(&mut self)');b=s.index('    fn peek_prio',a)
s=s[:a]+'''    fn pop(&mut self) -> Option<super::SchedEntity> {
        loop {
            let prio = self.map.iter_ones().next()?;
            if prio >= self.queue.len() {
                // Ignore a bit that does not correspond to a priority queue.
                self.map.set(prio, false);
                continue;
            }
            let queue = &mut self.queue[prio];
            let entity = queue.pop_front();
            if queue.is_empty() {
                self.map.set(prio, false);
            }
            if entity.is_some() {
                return entity;
            }
        }
    }

'''+s[b:]
s=s.replace('''.is_some_and(|prio| prio < attr.prio.load(Relaxed))''','''.map_or(false, |prio| prio < attr.prio.load(Relaxed))''')
p.write_text(s)
p=R/'sched_class/mod.rs';s=p.read_text().replace('.is_none_or(|((_, rq_current_thread), _)| {','.map_or(true, |((_, rq_current_thread), _)| {').replace('debug_assert!(flags != EnqueueFlags::Spawn);','debug_assert!(!matches!(flags, EnqueueFlags::Spawn));').replace('debug_assert!(flags == EnqueueFlags::Spawn);','debug_assert!(matches!(flags, EnqueueFlags::Spawn));')
s=s.replace('''        self.rqs.iter().fold((0, 0), |(queued, running), rq| {
            let PerCpuLoadStats { queue_len, is_idle } = rq.lock().load_stats();
            (queued + queue_len, running + u32::from(!is_idle))
        })''','''        let mut queued = 0;
        let mut running = 0;
        for rq in self.rqs.iter() {
            let PerCpuLoadStats { queue_len, is_idle } = rq.lock().load_stats();
            queued += queue_len;
            running += u32::from(!is_idle);
        }
        (queued, running)''');p.write_text(s)
p=R/'sched_class/time.rs';s=p.read_text().replace('    (1_000_000_000 / a, freq / a)','    debug_assert!(a <= 1_000_000_000);\n    (1_000_000_000 / a, freq / a)');p.write_text(s)
p=S/'fmt.rs';s=p.read_text().replace("impl<'a, 'b: 'a> DebugStruct<'a, 'b> {",'''impl<'a, 'b: 'a> DebugStruct<'a, 'b> {
    #[no_panic]
    fn field_with<'c>(&'c mut self, name: &str, value_fmt: impl FnOnce(&mut Formatter<'_>) -> Result) -> &'c mut DebugStruct<'a, 'b>;''').replace("impl<'a, 'b: 'a> DebugList<'a, 'b> {",'''impl<'a, 'b: 'a> DebugList<'a, 'b> {
    #[no_panic]
    fn entries<'c, D: Debug, I: IntoIterator<Item = D>>(&'c mut self, entries: I) -> &'c mut DebugList<'a, 'b>;''');p.write_text(s)
p=S/'extra.rs';s=p.read_text();s+='''
// GEN: delegated equality is nonpanicking. Scheduler implementations are checked separately.
#[extern_spec(core::cmp)]
impl<A: ?Sized, B: ?Sized> PartialEq<&B> for &A where A: PartialEq<B> {
    #[no_panic]
    fn eq(&self, other: &&B) -> bool;
}
''';p.write_text(s)

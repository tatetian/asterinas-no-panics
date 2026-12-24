from pathlib import Path
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched/sched_class');S=O/'specs/stoic-sched-specs/src'
p=R/'fair.rs';s=p.read_text();a=s.index('    const FACTOR_NUMERATOR:');b=s.index('    NICE_TO_WEIGHT[',a)
weights=[1024*5**(-v)//4**(-v) if v<0 else 1024*4**v//5**v for v in range(-20,20)]
s=s[:a]+'''    #[cfg_attr(flux, flux::spec([u64{w: 0 < w && w < 9223372036854775808}; 40]))]
    const NICE_TO_WEIGHT: [u64; 40] = [
'''+''.join('        '+', '.join(map(str,weights[i:i+8]))+',\n' for i in range(0,40,8))+'''    ];

'''+s[b:]
s=s.replace('pub(crate) const fn nice_to_weight', '#[cfg_attr(flux, flux::sig(fn(Nice) -> u64{w: 0 < w && w < 9223372036854775808}))]\npub(crate) const fn nice_to_weight')
s=s.replace('#[cfg_attr(flux, flux::field(AtomicU64[|v| true]))]\n    weight:', '#[cfg_attr(flux, flux::field(AtomicU64[|v| (0 < v && v < 9223372036854775808) || v > 9223372036854775808]))]\n    weight:')
s=s.replace('    pending_weight: SpinLock<u64>,','    #[cfg_attr(flux, flux::field(SpinLock<u64{w: 0 < w && w < 9223372036854775808}>))]\n    pending_weight: SpinLock<u64>,').replace('weight: AtomicU64::new(weight),','weight: AtomicU64::from(weight),')
s=s.replace('''        self.weight.store(
            self.weight.load(Ordering::Relaxed) | HAS_PENDING,
            Ordering::Relaxed,
        );''','''        let weight = self.weight.load(Ordering::Relaxed);
        let flagged = if weight < HAS_PENDING { weight + HAS_PENDING } else { weight };
        self.weight.store(flagged, Ordering::Relaxed);''')
s=s.replace('    fn fetch_weight(&self)', '    #[cfg_attr(flux, flux::sig(fn(&Self) -> (u64{w: 0 < w && w < 9223372036854775808}, u64{w: 0 < w && w < 9223372036854775808}))))]\n    fn fetch_weight(&self)').replace('if weight & HAS_PENDING == 0 {','if weight < HAS_PENDING {').replace('let old_weight = weight & !HAS_PENDING;','let old_weight = weight - HAS_PENDING;')
s=s.replace('    fn time_slice(&self, cur_weight: u64) -> u64 {\n        self.period() * cur_weight / (self.total_weight + cur_weight)\n    }', '''    #[cfg_attr(flux, flux::sig(fn(&Self, u64{w: w > 0}) -> u64))]
    fn time_slice(&self, cur_weight: u64) -> u64 {
        (u128::from(self.period()) * u128::from(cur_weight)
            / (u128::from(self.total_weight) + u128::from(cur_weight))) as u64
    }''')
p.write_text(s)
p=S/'atomics.rs';s=p.read_text();s+='''
#[extern_spec]
impl From<u64> for AtomicU64 {
    #[no_panic]
    #[sig(fn(u64{w: 0 < w && w < 9223372036854775808}) -> AtomicU64[|v| (0 < v && v < 9223372036854775808) || v > 9223372036854775808])]
    fn from(v: u64) -> AtomicU64;
}
''';p.write_text(s)
p=S/'primitive.rs';s=p.read_text();s+='''
#[extern_spec(core::convert)]
impl From<u64> for u128 {
    #[no_panic]
    #[sig(fn(u64[@v]) -> u128[v])]
    fn from(value: u64) -> Self;
}
''';p.write_text(s)
# Queue only SchedEntity pairs. Root enqueue already checks AsThread before building the pair.
for name in ['fair.rs','real_time.rs','idle.rs','stop.rs']:
 p=R/name;s=p.read_text().replace('Arc<Task>', 'super::SchedEntity')
 s=s.replace('entity.as_thread().unwrap().sched_attr()', 'entity.1.sched_attr()').replace('task.as_thread().unwrap().sched_attr()', 'task.1.sched_attr()')
 p.write_text(s)
p=R/'mod.rs';s=p.read_text().replace('fn enqueue(&mut self, task: Arc<Task>, flags:', 'fn enqueue(&mut self, task: SchedEntity, flags:').replace('fn pick_next(&mut self) -> Option<Arc<Task>>;', 'fn pick_next(&mut self) -> Option<SchedEntity>;')
s=s.replace('''            .and_then(|task| {
                let thread = task.as_thread()?.clone();
                Some((task, thread))
            })''','')
s=s.replace('fn enqueue_entity(&mut self, (task, thread): SchedEntity, flags: Option<EnqueueFlags>) {\n        match thread.sched_attr().policy_kind() {','fn enqueue_entity(&mut self, entity: SchedEntity, flags: Option<EnqueueFlags>) {\n        match entity.1.sched_attr().policy_kind() {')
for c in ['stop','real_time','fair','idle']:s=s.replace(f'self.{c}.enqueue(task, flags)',f'self.{c}.enqueue(entity, flags)')
p.write_text(s)

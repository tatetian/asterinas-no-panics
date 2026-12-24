from pathlib import Path
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched/sched_class');S=O/'specs/stoic-sched-specs/src'
p=R/'policy.rs';s=p.read_text().replace('use ostd::sync::SpinLock;', 'use ostd::sync::{SpinLock, SpinLockGuard, LocalIrqDisabled};');a=s.index('    #[cfg_attr(flux, flux::sig(fn(&Self, F) -> T))]');b=s.index('\n}\n',a);s=s[:a]+'''    pub(super) fn lock_policy(&self) -> SpinLockGuard<'_, SchedPolicy, LocalIrqDisabled> {
        self.policy.disable_irq().lock()
    }
'''+s[b:];p.write_text(s)
p=R/'mod.rs';s=p.read_text();a=s.index('        self.policy.update(|policy| {');b=s.index('\n    pub(crate) fn last_cpu',a);s=s[:a]+'''        let mut policy = self.policy.lock_policy();
        let ret = f(&mut policy);
        match *policy {
            SchedPolicy::RealTime { rt_prio, rt_policy } => self.real_time.update(rt_prio.get(), rt_policy),
            SchedPolicy::Fair(nice) => self.fair.update(nice),
            _ => {}
        }
        ret
    }
'''+s[b:];p.write_text(s)
p=S/'collections.rs';s=p.read_text();s=s.replace('use alloc::{alloc::Allocator, collections::BinaryHeap};','use alloc::{alloc::{Allocator, Global}, collections::BinaryHeap};\n#[extern_spec(alloc::collections)]\n#[refined_by(len: int)]\n#[invariant(0 <= len)]\nstruct BinaryHeap<T, A: Allocator = Global>;')
s=s.replace('fn(&BinaryHeap<T, A>) -> usize{n:', 'fn(&BinaryHeap<T, A>[@len]) -> usize{n: n == len && (').replace('n <= 9223372036854775807})]', 'n <= 9223372036854775807)})]')
s+='''
mod ordered {
    use super::*;
    #[extern_spec]
    impl<T: Ord, A: Allocator> BinaryHeap<T, A> {
        #[no_panic]
        #[sig(fn(this: &mut BinaryHeap<T, A>[@n], T)
              requires n < 18446744073709551615 && (n + 1) * T::size_of() <= 9223372036854775807
              ensures this: BinaryHeap<T, A>[n+1])]
        fn push(&mut self, item: T);
        #[no_panic]
        #[sig(fn(this: &mut BinaryHeap<T, A>[@n]) -> Option<T>[n > 0]
              ensures this: BinaryHeap<T, A>[if n > 0 { n-1 } else { 0 }])]
        fn pop(&mut self) -> Option<T>;
    }
}
#[extern_spec]
impl<T: Ord> BinaryHeap<T> {
    #[no_panic]
    #[sig(fn() -> BinaryHeap<T>[0])]
    fn new() -> BinaryHeap<T>;
}
''';p.write_text(s)
p=S/'extra.rs';s=p.read_text();a=s.index('#[extern_spec]\nimpl<T, A: Allocator> VecDeque');b=s.index('#[extern_spec]\nimpl<T> Option<T>',a);s=s[:a]+s[b:];p.write_text(s)
(S/'deque.rs').write_text('''use flux_attrs::*;
use alloc::{collections::VecDeque, alloc::{Allocator, Global}};
#[extern_spec(alloc::collections)]
#[refined_by(len: int)]
#[invariant(0 <= len)]
struct VecDeque<T, A: Allocator = Global>;
#[extern_spec]
impl<T> VecDeque<T> {
    #[no_panic]
    #[sig(fn() -> VecDeque<T>[0])]
    fn new() -> VecDeque<T>;
}
#[extern_spec]
impl<T, A: Allocator> VecDeque<T, A> {
    #[no_panic]
    #[sig(fn(this: &mut VecDeque<T, A>[@n], T)
          requires n < 18446744073709551615 && (n + 1) * T::size_of() <= 9223372036854775807
          ensures this: VecDeque<T, A>[n+1])]
    fn push_back(&mut self, value: T);
    #[no_panic]
    #[sig(fn(this: &mut VecDeque<T, A>[@n]) -> Option<T>[n > 0]
          ensures this: VecDeque<T, A>[if n > 0 { n-1 } else { 0 }])]
    fn pop_front(&mut self) -> Option<T>;
    #[no_panic]
    #[sig(fn(&VecDeque<T, A>[@n]) -> bool[n == 0])]
    fn is_empty(&self) -> bool;
}
''')
p=S/'lib.rs';p.write_text(p.read_text()+'\n#[cfg(flux)]\nmod deque;\n')

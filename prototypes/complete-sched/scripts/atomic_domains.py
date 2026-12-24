from pathlib import Path
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7');S=O/'specs/stoic-sched-specs/src'
p=S/'atomics.rs';s=p.read_text();s=s.replace('macro_rules! atomic_specs', '#[extern_spec(core::sync::atomic)]\n#[refined_by(p: int -> bool)]\nstruct Atomic<T: core::sync::atomic::AtomicPrimitive>;\nmacro_rules! atomic_specs')
s=s.replace('($atom:ident, $int:ident)', '($atom:ident, $int:ident, $pred:expr)')
s=s.replace('fn new(v: $int)', '#[sig(fn(v: $int{$pred(v)}) -> $atom[$pred])]\n            fn new(v: $int)')
s=s.replace('fn(&$atom, Ordering{o:', 'fn(&$atom[@p], Ordering{o:').replace('-> $int)]','-> $int{v: p(v)})]')
s=s.replace('fn(&$atom, $int, Ordering{o:', 'fn(&$atom[@p], $int{v:p(v)}, Ordering{o:')
s=s.replace('fn fetch_add(', '#[sig(fn(&$atom[|v| true], $int, Ordering) -> $int)]\n            fn fetch_add(').replace('fn fetch_max(', '#[sig(fn(&$atom[|v| true], $int, Ordering) -> $int)]\n            fn fetch_max(')
s=s.replace('AtomicU8, u8);','AtomicU8, u8, |v| 0 <= v && v <= 3);').replace('AtomicI8, i8);','AtomicI8, i8, |v| -20 <= v && v <= 19);').replace('AtomicU64, u64);','AtomicU64, u64, |v| true);')
# Avoid lambda application syntax: expand actual sig preconditions after macro expansion substitution.
s=s.replace('$int{$pred(v)}','$int{v: $pred(v)}')
p.write_text(s)
p=R/'kernel/core/src/sched/nice.rs';s=p.read_text().replace('struct AtomicNice(AtomicI8);','struct AtomicNice(#[cfg_attr(flux, flux::field(AtomicI8[|v| -20 <= v && v <= 19]))] AtomicI8);').replace('self.0.load(core::sync::atomic::Ordering::Relaxed).try_into().unwrap()','Nice::try_from(self.0.load(core::sync::atomic::Ordering::Relaxed)).unwrap()');p.write_text(s)
p=R/'kernel/core/src/sched/sched_class/policy.rs';s=p.read_text().replace('struct AtomicSchedPolicyKind(AtomicU8);','struct AtomicSchedPolicyKind(#[cfg_attr(flux, flux::field(AtomicU8[|v| 0 <= v && v <= 3]))] AtomicU8);');p.write_text(s)

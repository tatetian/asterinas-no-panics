from pathlib import Path
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7');S=O/'specs/stoic-sched-specs/src'
p=S.parent/'Cargo.toml';s=p.read_text().replace('[package.metadata.flux]','spin = "0.9"\nbitvec = { version = "1", default-features = false, features = ["alloc", "atomic"] }\n[package.metadata.flux]');p.write_text(s)
p=S/'lib.rs';s=p.read_text().replace('feature(generic_atomic, atomic_internals)','feature(generic_atomic, atomic_internals, core_intrinsics, discriminant_kind)');s+='\n#[cfg(flux)]\nmod extra;\n#[cfg(flux)]\nmod bits;\n';p.write_text(s)
(S/'extra.rs').write_text('''use flux_attrs::*;
use alloc::{boxed::Box, sync::Arc, collections::{VecDeque, BinaryHeap}, alloc::{Allocator, AllocatorClone}};
#[extern_spec]
impl<T> Box<T> {
    #[no_panic]
    fn new(x: T) -> Box<T>;
}
#[extern_spec]
impl<T: ?Sized, A: Allocator> Box<T, A> {
    #[no_panic]
    fn leak<'a>(b: Box<T, A>) -> &'a mut T where A: 'a;
}
// GEN: allocator clone must not panic. Arc reference-count overflow aborts, not panics.
#[extern_spec]
impl<T: ?Sized, A: AllocatorClone> Clone for Arc<T, A> {
    #[no_panic]
    fn clone(&self) -> Arc<T, A>;
}
#[extern_spec]
impl<T, A: Allocator> VecDeque<T, A> {
    #[no_panic]
    fn pop_front(&mut self) -> Option<T>;
}
// GEN: T's comparisons are total and nonpanicking.
#[extern_spec]
impl<T: Ord, A: Allocator> BinaryHeap<T, A> {
    #[no_panic]
    fn pop(&mut self) -> Option<T>;
}
#[extern_spec]
impl<T> Option<T> {
    #[no_panic_if(F::no_panic())]
    fn or_else<F: FnOnce() -> Option<T>>(self, f: F) -> Option<T>;
    #[no_panic_if(F::no_panic())]
    fn is_some_and<F: FnOnce(T) -> bool>(self, f: F) -> bool;
    #[no_panic_if(F::no_panic())]
    fn is_none_or<F: FnOnce(T) -> bool>(self, f: F) -> bool;
}
#[extern_spec(core::array)]
#[no_panic_if(F::no_panic())]
fn from_fn<T, const N: usize, F: FnMut(usize) -> T>(cb: F) -> [T; N];
#[extern_spec(core::intrinsics)]
#[no_panic]
fn discriminant_value<T>(v: &T) -> <T as core::marker::DiscriminantKind>::Discriminant;
#[extern_spec(core::intrinsics)]
#[no_panic]
unsafe fn transmute<Src, Dst>(src: Src) -> Dst;
// CTX: the Once has not previously been poisoned. The initializer effect is checked.
#[extern_spec]
impl<T, R: spin::relax::RelaxStrategy> spin::Once<T, R> {
    #[no_panic_if(F::no_panic())]
    fn call_once<'a, F: FnOnce() -> T>(&'a self, f: F) -> &'a T;
    #[no_panic]
    fn get(&self) -> Option<&T>;
}
''')
# Ranged comparison effects: generated implementations compare the stored primitive only.
p=S/'ranged.rs';s=p.read_text()
for ty,it in [('RangedI8','i8'),('RangedU8','u8')]:
 s+='''\n#[extern_spec]
impl<const MIN: IT, const MAX: IT> PartialEq for TY<MIN, MAX> {
    #[no_panic]
    #[sig(fn(&TY<MIN, MAX>[@x], &TY<MIN, MAX>[@y]) -> bool[x == y])]
    fn eq(&self, other: &TY<MIN, MAX>) -> bool;
}
#[extern_spec]
impl<const MIN: IT, const MAX: IT> Ord for TY<MIN, MAX> {
    #[no_panic]
    fn cmp(&self, other: &TY<MIN, MAX>) -> core::cmp::Ordering;
}
'''.replace('TY',ty).replace('IT',it)
p.write_text(s)
# Bitvec contracts preserve only lengths, never bitmap contents or queue membership.
(S/'bits.rs').write_text('''use flux_attrs::*;
use bitvec::{array::BitArray, slice::{BitSlice, IterOnes}, order::BitOrder, store::BitStore, view::BitViewSized};
use core::ops::{Deref, DerefMut};
#[extern_spec(bitvec::slice)]
#[refined_by(len: int)]
#[invariant(0 <= len)]
struct BitSlice<T: BitStore, O: BitOrder>;
#[extern_spec(bitvec::slice)]
#[refined_by(len: int)]
#[invariant(0 <= len)]
struct IterOnes<'a, T: 'a + BitStore, O: BitOrder>;
#[extern_spec]
impl<A: BitViewSized, O: BitOrder> Deref for BitArray<A, O> {
    #[no_panic]
    #[sig(fn(&BitArray<A, O>) -> &BitSlice<A::Store, O>[8 * A::size_of()])]
    fn deref(&self) -> &BitSlice<A::Store, O>;
}
#[extern_spec]
impl<A: BitViewSized, O: BitOrder> DerefMut for BitArray<A, O> {
    #[no_panic]
    #[sig(fn(&mut BitArray<A, O>) -> &mut BitSlice<A::Store, O>[8 * A::size_of()])]
    fn deref_mut(&mut self) -> &mut BitSlice<A::Store, O>;
}
#[extern_spec]
impl<T: BitStore, O: BitOrder> BitSlice<T, O> {
    #[no_panic]
    #[sig(fn(&mut BitSlice<T, O>[@n], usize{i: i < n}, bool))]
    fn set(&mut self, index: usize, value: bool);
    #[no_panic]
    #[sig(fn(&BitSlice<T, O>[@n]) -> IterOnes<T, O>[n])]
    fn iter_ones(&self) -> IterOnes<'_, T, O>;
}
#[extern_spec]
impl<'a, T: 'a + BitStore, O: BitOrder> Iterator for IterOnes<'a, T, O> {
    #[no_panic]
    #[sig(fn(&mut IterOnes<'a, T, O>[@n]) -> Option<usize{i: i < n}>)]
    fn next(&mut self) -> Option<usize>;
}
''')
# Context contracts, explicitly conditional in ledger.
p=S/'ostd.rs';s=p.read_text();s+='''
#[extern_spec(ostd::task::scheduler)]
#[no_panic]
fn inject_scheduler(scheduler: &'static dyn ostd::task::scheduler::Scheduler<Task>);
#[extern_spec(ostd::task::scheduler)]
#[no_panic]
fn enable_preemption_on_cpu();
#[extern_spec(ostd::timer)]
#[no_panic]
fn register_callback_on_cpu<F: Fn() + Sync + Send + 'static>(func: F);
#[extern_spec]
impl AtomicCpuId {
    #[no_panic]
    fn set_if_is_none(&self, cpu_id: CpuId) -> Result<(), CpuId>;
}
''';p.write_text(s)
# RT priority stores: finite fixed domain, constructor's numeric precondition is checked.
p=S/'atomics.rs';s=p.read_text();s+='''
#[extern_spec]
impl From<u8> for AtomicU8 {
    #[no_panic]
    #[sig(fn(u8{v: 1 <= v && v <= 99}) -> AtomicU8[|v| 1 <= v && v <= 99])]
    fn from(v: u8) -> AtomicU8;
}
''';p.write_text(s)
p=R/'kernel/core/src/sched/sched_class/real_time.rs';s=p.read_text().replace('    prio: AtomicU8,','    #[cfg_attr(flux, flux::field(AtomicU8[|v| 1 <= v && v <= 99]))]\n    prio: AtomicU8,').replace('    pub(crate) fn new(prio: u8,','    #[cfg_attr(flux, flux::sig(fn(u8{p: 1 <= p && p <= 99}, RealTimePolicy) -> Self))]\n    pub(crate) fn new(prio: u8,').replace('    pub(crate) fn update(&self, prio: u8,','    #[cfg_attr(flux, flux::sig(fn(&Self, u8{p: 1 <= p && p <= 99}, RealTimePolicy)))]\n    pub(crate) fn update(&self, prio: u8,');p.write_text(s)

use flux_attrs::*;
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
impl<T> Option<T> {
    #[no_panic_if(F::no_panic())]
    #[sig(fn(Option<T>, F) -> Option<T> where F: FnOnce() -> Option<T>)]
    fn or_else<F: FnOnce() -> Option<T>>(self, f: F) -> Option<T>;
}
#[extern_spec(core::array)]
#[no_panic_if(F::no_panic())]
#[sig(fn(F) -> [T; N] where F: FnMut(usize) -> T)]
fn from_fn<T, const N: usize, F: FnMut(usize) -> T>(cb: F) -> [T; N];
#[extern_spec(core::intrinsics)]
#[no_panic]
fn discriminant_value<T>(v: &T) -> <T as core::marker::DiscriminantKind>::Discriminant;
// CTX: the Once has not previously been poisoned. The initializer effect is checked.
#[extern_spec]
impl<T, R: spin::relax::RelaxStrategy> spin::once::Once<T, R> {
    #[no_panic_if(F::no_panic())]
    #[sig(fn(&spin::once::Once<T, R>, F) -> &T where F: FnOnce() -> T)]
    fn call_once<'a, F: FnOnce() -> T>(&'a self, f: F) -> &'a T;
}
mod once_get {
use super::*;
#[extern_spec]
impl<T, R> spin::once::Once<T, R> {
    #[no_panic]
    #[sig(fn(&spin::once::Once<T, R>) -> Option<&T>[true])]
    fn get(&self) -> Option<&T>;
}

}

#[extern_spec]
impl<const FRAC_BITS: u32> aster_util::fixed_point::FixedU32<FRAC_BITS> {
    #[no_panic]
    #[sig(fn(u32) -> aster_util::fixed_point::FixedU32<FRAC_BITS> requires FRAC_BITS < 32)]
    fn saturating_from_num(val: u32) -> aster_util::fixed_point::FixedU32<FRAC_BITS>;
    #[no_panic]
    fn raw(self) -> u32;
    #[no_panic]
    fn from_raw(raw: u32) -> aster_util::fixed_point::FixedU32<FRAC_BITS>;
}


#[extern_spec]
impl<T, A: Allocator> alloc::vec::Vec<T, A> {
    #[no_panic]
    #[sig(fn(alloc::vec::Vec<T, A>[@n]) -> Box<[T][n], A>)]
    fn into_boxed_slice(self) -> Box<[T], A>;
}

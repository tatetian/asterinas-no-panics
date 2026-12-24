use flux_attrs::*;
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
    #[sig(fn(&BitArray<A, O>) -> &<BitArray<A, O> as Deref>::Target[8 * A::size_of()])]
    fn deref(&self) -> &BitSlice<A::Store, O>;
}
#[extern_spec]
impl<A: BitViewSized, O: BitOrder> DerefMut for BitArray<A, O> {
    #[no_panic]
    #[sig(fn(&mut BitArray<A, O>) -> &mut <BitArray<A, O> as Deref>::Target[8 * A::size_of()])]
    fn deref_mut(&mut self) -> &mut BitSlice<A::Store, O>;
}
#[extern_spec]
impl<T: BitStore, O: BitOrder> BitSlice<T, O> {
    #[no_panic]
    #[sig(fn(&mut BitSlice<T, O>[@n], usize{i: i < n}, bool))]
    fn set(&mut self, index: usize, value: bool);
}
mod ones {
use super::*;
#[extern_spec]
impl<T: BitStore, O: BitOrder> BitSlice<T, O> {
    #[no_panic]
    #[sig(fn(&BitSlice<T, O>[@n]) -> IterOnes<T, O>[n])]
    fn iter_ones(&self) -> IterOnes<'_, T, O>;
}
}
#[extern_spec]
impl<'a, T: 'a + BitStore, O: BitOrder> Iterator for IterOnes<'a, T, O> {
    #[no_panic]
    #[sig(fn(&mut IterOnes<T, O>[@n]) -> Option<<IterOnes<T, O> as Iterator>::Item{i: i < n}>)]
    fn next(&mut self) -> Option<usize>;
}

use core::{ops::{Deref, DerefMut, Index, IndexMut}, slice::SliceIndex};
use alloc::{vec::Vec,
    alloc::{Allocator, Global},
};

use flux_attrs::*;

//---------------------------------------------------------------------------------------
// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
#[refined_by(len: int)]
#[invariant(0 <= len)]
struct Vec<T, A: Allocator = Global>;

//---------------------------------------------------------------------------------------

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T> Vec<T> {
    #[flux::sig(fn() -> Vec<T>[0])]
    #[no_panic]
    fn new() -> Vec<T>;
}

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T, A: Allocator> Vec<T, A> {
    #[spec(fn(self: &mut Vec<T, A>[@n], T) ensures self: Vec<T, A>[n+1])]
    fn push(v: &mut Vec<T, A>, value: T);
}

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T, A: Allocator> Vec<T, A> {
    #[spec(fn(&Vec<T, A>[@n]) -> usize[n])]
    #[no_panic]
    fn len(v: &Vec<T, A>) -> usize;

    #[spec(fn(self: &mut Vec<T, A>[@n]) -> Option<T>[n > 0] ensures self: Vec<T, A>[if n > 0 { n-1 } else { 0 }])]
    #[no_panic]
    fn pop(&mut self) -> Option<T>;

    #[spec(fn(self: &Vec<T, A>[@n]) -> bool[n == 0])]
    #[no_panic]
    fn is_empty(&self) -> bool;
}

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T: Clone, A: Allocator + Clone> Clone for Vec<T, A> {
    #[spec(fn(self: &Vec<T, A>[@n]) -> Vec<T, A>[n])]
    fn clone(&self) -> Vec<T, A>;
}

//---------------------------------------------------------------------------------------

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T, I: SliceIndex<[T]>, A: Allocator> Index<I> for Vec<T, A> {
    #[assume_parametric(T)]
    #[spec(fn(&Vec<T, A>[@len], {I[@idx] | <I as SliceIndex<[T]>>::in_bounds(idx, len)}) -> _)]
    // T-cond. Source: rust/library/alloc/src/vec/mod.rs; delegates to sealed slice index under the preceding bounds precondition.
    #[no_panic]
    fn index(z: &Vec<T, A>, index: I) -> &<I as SliceIndex<[T]>>::Output;
}

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T, I: SliceIndex<[T]>, A: Allocator> IndexMut<I> for Vec<T, A> {
    #[assume_parametric(T)]
    #[spec(fn(&mut Vec<T,A>[@len], {I[@idx] | <I as SliceIndex<[T]>>::in_bounds(idx, len)}) -> _)]
    // T-cond. Source: rust/library/alloc/src/vec/mod.rs; delegates to sealed slice index under the preceding bounds precondition.
    #[no_panic]
    fn index_mut(z: &mut Vec<T, A>, index: I) -> &mut <I as SliceIndex<[T]>>::Output;
}

//---------------------------------------------------------------------------------------
// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<'a, T, A: Allocator> IntoIterator for &'a Vec<T, A> {
    #[spec(fn (&Vec<T, A>[@n]) -> <&Vec<T, A> as IntoIterator>::IntoIter[0,n])]
    #[no_panic]
    fn into_iter(v: &'a Vec<T, A>) -> <&'a Vec<T, A> as IntoIterator>::IntoIter;
}

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
#[assoc(fn with_size(self: Self, n:int) -> bool { self.len == n })]
impl<T> FromIterator<T> for Vec<T> {}

// ---------------------------------------------------------------------------------------

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec(alloc::vec)]
#[assoc(fn as_deref(v: Self, target: int) -> bool { v.len == target })]
impl<T, A: Allocator> Deref for Vec<T, A> {
    #[sig(fn(self: &Self[@v]) -> &[T][v])]
    #[no_panic]
    fn deref(&self) -> &[T];
}

// Source: rust/library/alloc/src/vec/mod.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec(alloc::vec)]
impl<T, A: Allocator> DerefMut for Vec<T, A> {
    #[sig(fn(self: &mut Self[@v]) -> &mut [T][v])]
    #[no_panic]
    fn deref_mut(&mut self) -> &mut [T];
}

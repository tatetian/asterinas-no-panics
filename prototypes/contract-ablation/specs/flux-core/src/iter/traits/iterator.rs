use flux_attrs::*;

defs! {
    fn default_iterator_size<T>(self: T) -> int;
    fn default_iterator_done<T>(self: T) -> bool;

    use crate::num::max;
}

// Source: rust/library/core/src/iter/traits/iterator.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec(core::iter)]
#[assoc(
    fn valid_item(self: Self, item: Self::Item) -> bool { true }
    fn size(self: Self) -> int { default_iterator_size(self) }
    fn done(self: Self) -> bool { default_iterator_done(self) }
    fn step(self: Self, other: Self) -> bool { true }
)]
// The default size/done functions are uninterpreted; generic methods make no claims about them.
// Source: rust/library/core/src/iter/traits/iterator.rs; Iterator may be infinite or non-fused.
trait Iterator {
    
    fn next(&mut self) -> Option<Self::Item>;

    
    fn enumerate(self) -> Enumerate<Self>
    where
        Self: Sized;

    
    fn map<B, F>(self, f: F) -> Map<Self, F>
    where
        Self: Sized,
        F: FnMut(Self::Item) -> B;

    
    fn cloned<'a, T>(self) -> Cloned<Self>
    where
        T: 'a + Clone,
        Self: Sized + Iterator<Item = &'a T>;

    
    fn copied<'a, T>(self) -> Copied<Self>
    where
        T: 'a + Copy,
        Self: Sized + Iterator<Item = &'a T>;

    
    fn skip(self, n: usize) -> Skip<Self>
    where
        Self: Sized;

    
    fn take(self, n: usize) -> Take<Self>
    where
        Self: Sized;

    
    fn for_each<F>(self, f: F)
    where
        Self: Sized,
        F: FnMut(Self::Item);

    
    fn collect<B: FromIterator<Self::Item>>(self) -> B
    where
        Self: Sized;

    /// Core impl: https://github.com/rust-lang/rust/blob/c871d09d1cc32a649f4c5177bb819646260ed120/library/core/src/iter/traits/iterator.rs#L3049
    
    fn position<P>(&mut self, predicate: P) -> Option<usize>
    where
        Self: Sized,
        P: FnMut(Self::Item) -> bool;
}

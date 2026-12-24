use flux_attrs::*;

// Source: rust/library/core/src/iter/traits/collect.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
#[assoc(fn with_size(self: Self, n:int) -> bool { true })] // default: don't know!
trait FromIterator<T> {}

// Source: rust/library/core/src/iter/traits/collect.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec(core::iter)]
trait IntoIterator {
    #[spec(fn(self: Self) -> Self::IntoIter)]
    fn into_iter(self) -> Self::IntoIter
    where
        Self: Sized;
}

// Source: rust/library/core/src/iter/traits/collect.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec(core::ops)]
impl<I: Iterator> IntoIterator for I {
    #[spec(fn(self: I[@s]) -> I[s])]
    fn into_iter(self) -> I;
}

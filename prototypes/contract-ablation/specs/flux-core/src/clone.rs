use flux_attrs::*;

// Source: rust/library/core/src/clone.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
#[assoc(
    fn clone_no_panic() -> bool { false }
    fn cloned(old: Self, new: Self) -> bool { true }
)]
trait Clone: Sized {
    #[spec(fn(&Self[@old]) -> Self{ new: Self::cloned(old, new) })]
    // T-effect. Source: rust/library/core/src/clone.rs; false by default, must be established per implementation.
    #[no_panic_if(Self::clone_no_panic())]
    fn clone(&self) -> Self;
}

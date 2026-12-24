use flux_attrs::*;

// Source: rust/library/core/src/ops/deref.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec(core::ops)]
#[assoc(fn as_deref(v: Self, target: Self::Target) -> bool { true })]
trait Deref {
    #[sig(fn(self: &Self[@v]) -> &Self::Target{target: Self::as_deref(v, target)})]
    fn deref(&self) -> &Self::Target;
}

// Source: rust/library/core/src/ops/deref.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec(core::ops)]
trait DerefMut: Deref {
    #[sig(fn(self: &mut Self[@v]) -> &mut Self::Target{target: Self::as_deref(v, target)})]
    fn deref_mut(&mut self) -> &mut Self::Target;
}

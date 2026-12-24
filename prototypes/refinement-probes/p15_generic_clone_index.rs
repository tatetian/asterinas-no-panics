// L3a: a hand-written `Clone` that does not preserve an invariant, reached through a
// generic helper.
pub struct W { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub n: usize }
pub struct Raw(pub usize);
impl Clone for Raw { fn clone(&self) -> Raw { Raw(0) } }
fn dup<T: Clone>(x: &T) -> T { x.clone() }
#[cfg_attr(flux, flux::sig(fn(&usize{v: v > 0}) -> usize{v: v > 0}))]
fn dup_pos(x: &usize) -> usize { dup(x) }   // fine: usize::clone preserves the value
pub fn div(bytes: usize) -> usize { let r = dup(&Raw(1)); bytes / r.0 }   // not provable, and must not be
#[cfg(not(flux))]
pub fn bad() { let _ = div(std::hint::black_box(4096)); }

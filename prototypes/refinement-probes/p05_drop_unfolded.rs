// L7.3: a destructor assumes its type's invariant; an owned local is strongly updated and
// then dropped implicitly.
pub struct S { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] n: usize }
impl Drop for S { fn drop(&mut self) { let _ = 100 / self.n; } }
pub fn f(mut s: S) { s.n = 0; }
#[cfg(not(flux))]
pub fn bad() { f(S { n: 1 }); }

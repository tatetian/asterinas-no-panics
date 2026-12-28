// A closure that is stored in a field and called from there.
pub struct W<F>(F);
pub fn f(i: usize) -> u8 { let w = W(|i: usize| [1u8, 2, 3, 4][i]); (w.0)(i) }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(f(std::hint::black_box(7))); }

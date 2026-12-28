// Control for p20: the same closure passed to a function with an `Fn` bound.
fn call<F: Fn(usize) -> u8>(g: F, i: usize) -> u8 { g(i) }
pub fn first_after(v: &[u8], i: usize) -> u8 { call(|j: usize| v[j], i) }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(first_after(&[1], std::hint::black_box(9))); }

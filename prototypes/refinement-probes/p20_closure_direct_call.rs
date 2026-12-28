// A closure with a parameter that is called directly. Flux checks its body under parameter types that nothing constrains.
pub fn first_after(v: &[u8], i: usize) -> u8 { let g = |j: usize| v[j]; g(i) }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(first_after(&[1], std::hint::black_box(9))); }

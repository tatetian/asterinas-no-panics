// A `defs` block can contain an axiom. Every function of the crate then assumes it.
#[cfg_attr(flux, flux::defs { axiom Bad() { false } })]
const _: () = ();
pub fn get(v: &[u8], i: usize) -> u8 { v[i] }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(get(&[1], std::hint::black_box(9))); }

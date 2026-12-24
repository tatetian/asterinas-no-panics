// L8.1 / L3c: a derived `Default` on a struct with a refined field.
#[derive(Default)]
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
pub fn div(bytes: usize) -> usize { let c = Cfg::default(); bytes / c.block_size }
#[cfg(not(flux))]
pub fn bad() { let _ = div(std::hint::black_box(4096)); }

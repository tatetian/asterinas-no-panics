// L3a: a generic function produces a `T` through a trait method (`Default`), not by moving
// an input. No trusted item, no extern specification.
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
fn reset<T: Default>(dest: &mut T) { *dest = T::default(); }
pub fn div(cfg: &mut Cfg, bytes: usize) -> usize { reset(&mut cfg.block_size); bytes / cfg.block_size }
#[cfg(not(flux))]
pub fn bad() { let mut c = Cfg { block_size: 512 }; let _ = div(&mut c, std::hint::black_box(4096)); }

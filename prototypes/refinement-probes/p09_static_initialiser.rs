// L8.1: a static initialiser that violates a field refinement.
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
static CFG: Cfg = Cfg { block_size: 0 };
pub fn div(bytes: usize) -> usize { bytes / CFG.block_size }
#[cfg(not(flux))]
pub fn bad() { let _ = div(std::hint::black_box(4096)); }

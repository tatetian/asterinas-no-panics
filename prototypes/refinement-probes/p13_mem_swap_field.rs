// L8.1: a struct invariant attacked through `mem::swap` on a field (expected: rejected).
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
pub fn div(cfg: &mut Cfg, bytes: usize) -> usize { let mut z = 0usize; core::mem::swap(&mut cfg.block_size, &mut z); bytes / cfg.block_size }
#[cfg(not(flux))]
pub fn bad() { let mut c = Cfg { block_size: 512 }; let _ = div(&mut c, std::hint::black_box(4096)); }

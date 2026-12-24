// L3a: `core::mem::take` on a refined field (external generic code fabricating a `T`).
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
pub fn div(cfg: &mut Cfg, bytes: usize) -> usize { let _old = core::mem::take(&mut cfg.block_size); bytes / cfg.block_size }
#[cfg(not(flux))]
pub fn bad() { let mut c = Cfg { block_size: 512 }; let _ = div(&mut c, std::hint::black_box(4096)); }

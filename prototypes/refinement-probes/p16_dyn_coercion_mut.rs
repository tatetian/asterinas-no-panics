// A refined place is borrowed as a trait object. The implementation is for the unrefined base type and
// writes a value that the refinement excludes. Nothing is trusted and no library function is called.
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
pub trait Zero { fn zero(&mut self); }
impl Zero for usize { fn zero(&mut self) { *self = 0; } }
fn z(d: &mut dyn Zero) { d.zero() }
pub fn div(cfg: &mut Cfg, bytes: usize) -> usize { z(&mut cfg.block_size); bytes / cfg.block_size }
#[cfg(not(flux))]
pub fn bad() { let mut c = Cfg { block_size: 512 }; let _ = std::hint::black_box(div(&mut c, std::hint::black_box(4096))); }

// The same as p16 through a shared reference: the refinement is on the content of a `Cell`.
use std::cell::Cell;
pub struct Cfg { #[cfg_attr(flux, flux::field(Cell<usize{v: v > 0}>))] pub block_size: Cell<usize> }
pub trait Zero { fn zero(&self); }
impl Zero for Cell<usize> { fn zero(&self) { self.set(0) } }
fn z(d: &dyn Zero) { d.zero() }
pub fn div(cfg: &Cfg, bytes: usize) -> usize { z(&cfg.block_size); bytes / cfg.block_size.get() }
#[cfg(not(flux))]
pub fn bad() { let c = Cfg { block_size: Cell::new(512) }; let _ = std::hint::black_box(div(&c, std::hint::black_box(4096))); }

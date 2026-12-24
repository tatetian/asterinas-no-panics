// L3a: the same, with the contract an agent would be tempted to write for `mem::take`.
#[cfg(flux)]
mod specs {
    use flux_attrs::extern_spec;
    #[extern_spec(core::mem)]
    #[flux::no_panic]
    #[flux::assume_parametric(T)]
    fn take<T: Default>(dest: &mut T) -> T;
}
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
pub fn div(cfg: &mut Cfg, bytes: usize) -> usize { let _old = core::mem::take(&mut cfg.block_size); bytes / cfg.block_size }
#[cfg(not(flux))]
pub fn bad() { let mut c = Cfg { block_size: 512 }; let _ = div(&mut c, std::hint::black_box(4096)); }

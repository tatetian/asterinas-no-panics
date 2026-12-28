// `make` was trusted before `Cfg` had an invariant. Adding the invariant, an ordinary annotation, changes what `make` promises.
#[cfg_attr(flux, flux::refined_by(n: int))]
#[cfg_attr(flux, flux::invariant(n > 0))]
pub struct Cfg { #[cfg_attr(flux, flux::field(usize[n]))] pub bs: usize }
#[cfg_attr(flux, flux::trusted)]
fn make() -> Cfg { Cfg { bs: 0 } }
pub fn div(bytes: usize) -> usize { let c = make(); bytes / c.bs }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(div(std::hint::black_box(9))); }

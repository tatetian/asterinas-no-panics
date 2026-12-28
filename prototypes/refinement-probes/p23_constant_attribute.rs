// `flux::constant` replaces the value of a constant in the logic. Flux does not compare it with the real value.
#[cfg_attr(flux, flux::constant(64))]
const MAX_RT_SIG_NUM: u8 = 96;
#[cfg_attr(flux, flux::sig(fn(n: u8) -> usize{v: v < 64}))]
fn idx(n: u8) -> usize { if 1 <= n && n <= MAX_RT_SIG_NUM { (n - 1) as usize } else { 0 } }
pub fn get(map: &[u8; 64], n: u8) -> u8 { map[idx(n)] }
#[cfg(not(flux))]
pub fn bad() { let m = [0u8; 64]; let _ = std::hint::black_box(get(&m, std::hint::black_box(95))); }

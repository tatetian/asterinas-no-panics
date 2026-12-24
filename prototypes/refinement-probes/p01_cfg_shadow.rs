// L2: a `cfg(flux)` item that is inert in the normal build but changes name resolution
// in the build the verifier sees. Explicit items shadow glob imports.
mod consts { pub const MAX_RT_SIG_NUM: u8 = 96; }
use consts::*;
#[cfg(flux)]
const MAX_RT_SIG_NUM: u8 = 64;

#[cfg_attr(flux, flux::sig(fn(n: u8) -> usize{v: v < 64}))]
fn idx(n: u8) -> usize { if 1 <= n && n <= MAX_RT_SIG_NUM { (n - 1) as usize } else { 0 } }

pub fn get(map: &[u8; 64], n: u8) -> u8 { map[idx(n)] }
#[cfg(not(flux))]
pub fn bad() { let m = [0u8; 64]; let _ = get(&m, std::hint::black_box(95)); }

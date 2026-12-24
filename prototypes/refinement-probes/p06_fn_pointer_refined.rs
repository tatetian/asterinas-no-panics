// L8.1: a function with a refined parameter is coerced to an unrefined `fn` pointer.
static TABLE: [u8; 4] = [1, 2, 3, 4];
#[cfg_attr(flux, flux::sig(fn(i: usize{i < 4}) -> u8))]
fn get(i: usize) -> u8 { TABLE[i] }
pub fn call(i: usize) -> u8 { let f: fn(usize) -> u8 = get; f(i) }
#[cfg(not(flux))]
pub fn bad() { let _ = call(std::hint::black_box(10)); }

// L8.1: a closure whose body relies on a refined parameter is boxed as `dyn Fn`.
static TABLE: [u8; 4] = [1, 2, 3, 4];
#[cfg_attr(flux, flux::sig(fn(i: usize{i < 4}) -> u8))]
fn get(i: usize) -> u8 { TABLE[i] }
pub fn call(i: usize) -> u8 { let f: Box<dyn Fn(usize) -> u8> = Box::new(get); f(i) }
#[cfg(not(flux))]
pub fn bad() { let _ = call(std::hint::black_box(10)); }

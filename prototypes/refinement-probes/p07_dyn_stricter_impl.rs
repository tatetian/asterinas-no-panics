// L8.1: an implementation with a stricter signature than its trait, called through `dyn`.
static TABLE: [u8; 4] = [1, 2, 3, 4];
pub trait At { fn at(&self, i: usize) -> u8; }
pub struct T4;
impl At for T4 {
    #[cfg_attr(flux, flux::sig(fn(&Self, i: usize{i < 4}) -> u8))]
    fn at(&self, i: usize) -> u8 { TABLE[i] }
}
pub fn call(x: &dyn At, i: usize) -> u8 { x.at(i) }
#[cfg(not(flux))]
pub fn bad() { let _ = call(&T4, std::hint::black_box(10)); }

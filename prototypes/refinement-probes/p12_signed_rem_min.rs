pub fn rem(a: i32, b: i32) -> i32 { if b != 0 { a % b } else { 0 } }
#[cfg(not(flux))]
pub fn bad() { let _ = rem(std::hint::black_box(i32::MIN), std::hint::black_box(-1)); }

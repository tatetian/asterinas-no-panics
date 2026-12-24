// L8.1: signed division and remainder overflow panic in release builds too.
pub fn div(a: i32, b: i32) -> i32 { if b != 0 { a / b } else { 0 } }
#[cfg(not(flux))]
pub fn bad() { let _ = div(std::hint::black_box(i32::MIN), std::hint::black_box(-1)); }

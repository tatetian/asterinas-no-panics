extern crate abort_library;
pub fn divide(n: u32, d: u32) -> u32 { abort_library::divide(n, d) }
pub fn index(v: &[u8], i: usize) -> u8 { abort_library::index(v, i) }
#[cfg(runtime)]
fn main() { let _ = divide(1, std::hint::black_box(0)); }

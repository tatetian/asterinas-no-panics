// G.14: these library bodies contain built-in checks, even with panic=abort.
pub fn div(n: u32, d: u32) -> u32 { n.div_ceil(d) }
pub fn rem(n: i64, d: i64) -> i64 { n.rem_euclid(d) }
#[cfg(runtime)]
fn main() { let _ = div(1, std::hint::black_box(0)); }

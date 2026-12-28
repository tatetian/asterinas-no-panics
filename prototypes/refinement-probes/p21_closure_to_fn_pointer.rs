// A closure that is coerced to a function pointer, in one crate, with nothing trusted.
pub fn register(cb: fn(usize) -> u8) -> u8 { cb(7) }
pub fn f() -> u8 { register(|i| [1u8, 2, 3, 4][i]) }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(f()); }

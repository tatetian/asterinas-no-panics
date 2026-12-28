#![allow(unconditional_panic, unused)]
pub fn mk() -> impl Fn(usize) -> usize { |x| { let a = [0u8; 3]; a[x] as usize } }
pub fn bad_mk() -> usize { mk()(5) }

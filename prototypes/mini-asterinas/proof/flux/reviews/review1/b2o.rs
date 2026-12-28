#![allow(unconditional_panic, unused)]
pub fn ap<B, F: Fn(usize) -> B>(f: F) -> B { f(1) }
pub fn mk() -> impl Fn(usize) -> usize { |x| x % 50 + 100 }
pub fn bad_opaque() -> usize { let a = [0u8; 3]; a[ap(mk())] as usize }

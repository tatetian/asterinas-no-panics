#![allow(unconditional_panic, unused)]
// Function pointers
pub fn cast_closure() -> fn(usize) -> usize { |x| { let a = [0u8; 3]; a[x] as usize } }
pub fn hr(f: fn(usize) -> usize) -> usize { f(9) }
pub fn bad_ptr_body() -> usize { hr(|x| { let a = [0u8; 3]; a[x] as usize }) }
pub fn tb<T>(f: fn() -> T) -> T { f() }
pub fn big() -> usize { 100 }
pub fn bad_ptr_ret() -> usize { let a = [0u8; 3]; a[tb(big)] as usize }
pub fn bad_ptr_clo() -> usize { let a = [0u8; 3]; a[tb(|| 100usize)] as usize }

#![allow(unconditional_panic, unused)]
// Fn clause whose self type is not a closure, fn item, fn pointer or parameter.
pub fn ap<B, F: Fn(usize) -> B>(f: F) -> B { f(1) }
pub fn bad_ref_closure() -> usize { let a = [0u8; 3]; let f = |x: usize| x % 50 + 100; a[ap(&f)] as usize }
pub fn bad_dyn(f: &dyn Fn(usize) -> usize) -> usize { let a = [0u8; 3]; a[ap(f)] as usize }
pub fn bad_box(f: Box<dyn Fn(usize) -> usize>) -> usize { let a = [0u8; 3]; a[ap(f)] as usize }
pub fn bad_ptr(f: fn(usize) -> usize) -> usize { let a = [0u8; 3]; a[ap(f)] as usize }
pub fn bad_param<F: Fn(usize) -> usize>(f: F) -> usize { let a = [0u8; 3]; a[ap(f)] as usize }
pub fn bad_ref_param<F: Fn(usize) -> usize>(f: &F) -> usize { let a = [0u8; 3]; a[ap(f)] as usize }
pub fn bad_body_ref() -> usize { let a = [0u8; 3]; let f = |x: usize| a[x + 100] as usize; ap(&f) }

#![allow(unconditional_panic, unused)]
pub fn cb<'a, T>(f: &'a (dyn Fn(usize) -> T + 'a)) -> T { f(1) }
pub fn bad_dyn_out<'a>(f: &'a (dyn Fn(usize) -> usize + 'a)) -> usize { let a = [0u8; 3]; a[cb(f)] as usize }
pub fn bad_dyn_direct(f: &dyn Fn(usize) -> usize) -> usize { let a = [0u8; 3]; a[f(1)] as usize }
pub trait Src<T> { fn get(&self) -> T; }
pub fn sink<T>(x: &dyn Src<T>, y: T) -> T { y }
pub fn ok_other_source(x: &dyn Src<usize>) -> usize { let a = [0u8; 3]; a[sink(x, 1)] as usize }

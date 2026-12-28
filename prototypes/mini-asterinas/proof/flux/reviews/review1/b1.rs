#![allow(unconditional_panic, unused)]
// Trait as parent of the callee.
pub trait CallIt<B>: Fn(usize) -> B { fn call_it(&self, x: usize) -> B { self(x) } }
impl<B, F: Fn(usize) -> B> CallIt<B> for F {}
pub fn bad_default_method() -> usize { let a = [0u8; 3]; let f = |x: usize| x % 50 + 100; a[f.call_it(1)] as usize }
pub trait Run<B, F> where F: Fn(usize) -> B { fn run(&self, f: F) -> B { f(1) } }
pub struct U;
impl<B, F: Fn(usize) -> B> Run<B, F> for U {}
pub fn bad_trait_where() -> usize { let a = [0u8; 3]; a[U.run(|x: usize| x % 50 + 100)] as usize }

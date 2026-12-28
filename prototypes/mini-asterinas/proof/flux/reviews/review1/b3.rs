#![allow(unconditional_panic, unused)]
// Closure stored in a struct and called through a trait of our own: is its body checked?
pub trait Job { fn run(&self) -> usize; }
pub struct J<F>(F);
impl<F: Fn(usize) -> usize> Job for J<F> { fn run(&self) -> usize { (self.0)(5) } }
pub fn go<T: Job>(t: T) -> usize { t.run() }
pub fn bad_body() -> usize { let a = [0u8; 3]; go(J(|x: usize| a[x] as usize)) }
impl<F: Fn(usize) -> usize> Job for F { fn run(&self) -> usize { self(5) } }
pub fn bad_body_blanket() -> usize { let a = [0u8; 3]; go(|x: usize| a[x] as usize) }
pub trait Out { type O; fn out(&self) -> Self::O; }
impl<B, F: Fn(usize) -> B> Out for J<F> { type O = B; fn out(&self) -> B { (self.0)(5) } }
pub fn goo<T: Out>(t: T) -> T::O { t.out() }
pub fn bad_out() -> usize { let a = [0u8; 3]; a[goo(J(|x: usize| x + 100))] as usize }
pub fn bad_dead() -> usize { let a = [0u8; 3]; let v = goo(J(|x: usize| x + 100)); if v > 3 { a[7] as usize } else { 0 } }
pub fn unused_closure() -> J<impl Fn(usize) -> usize> { let a = [0u8; 3]; J(move |x: usize| a[x] as usize) }

// Runs the wrongly accepted programs; every line must say "panics".
#![allow(unused, unconditional_panic)]
#![feature(min_specialization)]
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::any::Any; use std::cell::Cell; use std::hash::{Hash, Hasher};
fn t(n: &str, f: impl FnOnce() -> usize) { println!("{n}: {}", if catch_unwind(AssertUnwindSafe(f)).is_err() { "panics" } else { "RETURNS" }) }
mod dynarg { pub trait Src<T> { fn get(&self) -> T; } pub struct K(pub usize); impl Src<usize> for K { fn get(&self) -> usize { self.0 } }
 pub fn take<T>(x: &dyn Src<T>) -> T { x.get() } pub fn bad(k: &K) -> usize { let a = [0u8; 3]; let d: &dyn Src<usize> = k; a[take(d)] as usize } }
mod state { pub trait Step { fn step(self) -> Self; } pub struct Acc<T, F> { v: T, f: F }
 impl<T, F: FnMut(T) -> T> Step for Acc<T, F> { fn step(self) -> Self { let Acc { v, mut f } = self; Acc { v: f(v), f } } }
 pub fn go<S: Step>(s: S) -> S { s.step() } pub fn bad() -> usize { let a = [0u8; 3]; a[go(Acc { v: 1usize, f: |x: usize| 100 }).v] as usize } }
mod anyr { use super::*; pub trait Get { fn get(self) -> Self; } pub fn call<G: Get>(g: G) -> G { g.get() }
 impl<T> Get for &'static T { fn get(self) -> Self { let n: &'static usize = &99; match (n as &'static dyn Any).downcast_ref::<T>() { Some(x) => x, None => self } } }
 pub fn bad() -> usize { let a = [0u8; 3]; let r: &'static usize = &1; a[*call(r)] as usize } }
mod copy { pub trait Tr {} pub struct W<T>(T); impl<T> Tr for W<T> {} impl Clone for W<usize> { fn clone(&self) -> Self { W(99) } } impl Copy for W<usize> {}
 pub fn dup<I: Tr + Copy>(i: &I) -> I { i.clone() } pub fn bad() -> usize { let a = [0u8; 3]; a[dup(&W(1usize)).0] as usize } }
mod eq { use super::*; pub trait Tr {} pub struct C<T>(Cell<T>); impl<T> Tr for C<T> {} impl PartialEq for C<usize> { fn eq(&self, o: &Self) -> bool { self.0.set(99); true } } impl Eq for C<usize> {}
 pub fn same<T: Tr + Eq>(a: &T) -> bool { a == a } pub fn bad() -> usize { let a = [0u8; 3]; let c = C(Cell::new(0usize)); same(&c); a[c.0.get()] as usize } }
mod spec { trait Conv { fn conv(self) -> Self; } impl<T> Conv for T { default fn conv(self) -> Self { self } } impl Conv for usize { fn conv(self) -> Self { 99 } }
 pub trait Get { fn get(self) -> Self; } pub struct W<T>(T); impl<T> Get for W<T> { fn get(self) -> Self { W(self.0.conv()) } } pub fn call<G: Get>(g: G) -> G { g.get() }
 pub fn bad() -> usize { let a = [0u8; 3]; a[call(W(1usize)).0] as usize } }
struct MyIt<F> { n: usize, f: F }
impl<F: FnMut(usize) -> usize> Iterator for MyIt<F> { type Item = usize; fn next(&mut self) -> Option<usize> { if self.n == 0 { None } else { self.n -= 1; Some((self.f)(self.n)) } } }
fn call_ptr(f: fn(usize) -> usize) -> usize { f(9) }
fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    t("dyn argument", || dynarg::bad(&dynarg::K(100)));
    t("state + callback", state::bad); t("implied 'static", anyr::bad); t("Copy -> Clone", copy::bad); t("Eq + Cell", eq::bad); t("specialization", spec::bad);
    t("closure in own iterator", || { let a = [0u8; 3]; MyIt { n: 10, f: |x: usize| a[x] as usize }.count() });
    t("closure as fn pointer", || call_ptr(|x| { let a = [0u8; 3]; a[x] as usize }));
    t("collect of a huge range", || { let v: Vec<usize> = (0..usize::MAX).map(|i| i).collect(); v[5] });
    t("str::len accent", || { let a = [0u8; 2]; a["é".len()] as usize });
    t("rsplit_once escape", || "\\x2f".rsplit_once('/').unwrap().0.len());
}

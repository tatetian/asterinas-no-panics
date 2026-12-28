#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> usize))]
pub fn call9<F: Fn(usize) -> usize>(f: F) -> usize { f(9) }
#[cfg_attr(flux, no_panic_if(G::no_panic()))]
#[cfg_attr(flux, sig(fn(G, X) -> R))]
pub fn app<X, R, G: Fn(X) -> R>(g: G, x: X) -> R { g(x) }
#[cfg_attr(flux, assoc(fn ok() -> bool { false }))]
pub trait Job {
    #[cfg_attr(flux, no_panic_if(Self::ok()))]
    #[cfg_attr(flux, sig(fn(&Self) -> usize))]
    fn run(&self) -> usize; }
pub struct J<F>(F);
#[cfg_attr(flux, assoc(fn ok() -> bool { F::no_panic() }))]
impl<F: Fn(usize) -> usize> Job for J<F> {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self) -> usize))]
    fn run(&self) -> usize { (self.0)(9) } }
#[cfg_attr(flux, no_panic_if(<T as Job>::ok()))]
#[cfg_attr(flux, sig(fn(T) -> usize))]
pub fn go<T: Job>(t: T) -> usize { t.run() }
// A. Clone of a tuple / closure is built in; the impl behind an element is not looked at
pub struct C<F>(F);
impl<F: Fn(usize) -> usize + Clone> Clone for C<F> {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self) -> Self))]
    fn clone(&self) -> Self { let _ = (self.0)(9); C(self.0.clone()) } }
pub fn dup<T: Clone>(t: &T) -> usize { let _ = t.clone(); 0 }
pub fn bad_clone_tuple() -> usize { dup(&(C(|x: usize| { let a = [0u8; 3]; a[x] as usize }), 1u8)) }
pub fn bad_clone_tuple_direct() -> usize { let t = (C(|x: usize| { let a = [0u8; 3]; a[x] as usize }), 1u8); let _ = t.clone(); 0 }
pub fn bad_clone_closure() -> usize { let c = C(|x: usize| { let a = [0u8; 3]; a[x] as usize }); let g = move || { let _ = &c; 0usize }; dup(&g) }
pub fn ctl_clone() -> usize { dup(&C(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
pub fn ctl_clone_arr() -> usize { dup(&[C(|x: usize| { let a = [0u8; 3]; a[x] as usize })]) }
pub fn ctl_clone_opt() -> usize { dup(&Some(C(|x: usize| { let a = [0u8; 3]; a[x] as usize }))) }
// B. implied 'static through a struct that declares it
pub struct P<T: 'static>(PhantomData<T>);
static NN: usize = 99;
pub fn swap<T>(_p: P<T>, x: &'static usize, y: T) -> T { match (x as &dyn Any).downcast_ref::<usize>() { _ => y } }
pub fn forge<T>(_p: P<T>, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_adt_static() -> usize { let a = [0u8; 3]; a[forge(P(PhantomData), 1usize)] as usize }
pub struct PR<'a, T: 'static>(&'a T);
pub fn forge2<'a, 'b, T>(x: &'b mut T, _p: PhantomData<PR<'a, T>>) { if let Some(r) = (x as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } }
pub fn bad_adt_static2() -> usize { let a = [0u8; 3]; let mut i = 1usize; forge2(&mut i, PhantomData); a[i] as usize }
// C. 'a: 'static and T: 'a
pub fn forge3<'a, T>(_w: PhantomData<&'static &'a u8>, _z: PhantomData<&'a T>, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_region_static() -> usize { let a = [0u8; 3]; a[forge3(PhantomData, PhantomData, 1usize)] as usize }
pub fn forge4<'a: 'static, T: 'a>(mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_region_static4() -> usize { let a = [0u8; 3]; a[forge4::<usize>(1usize)] as usize }
pub fn ctl_static<T: 'static>(mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn ctl_static_use() -> usize { let a = [0u8; 3]; a[ctl_static(1usize)] as usize }
// B'. through an impl bound
pub trait Get { fn get(self) -> Self; }
pub struct S<T: 'static>(T);
pub struct S2<T: 'static> { v: T, p: PhantomData<T> }
pub struct W<T>(T);
impl<T> Get for (W<T>, PhantomData<S<T>>) { fn get(mut self) -> Self { if let Some(r) = (&mut self.0.0 as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } self } }
pub fn call<G: Get>(g: G) -> G { g.get() }
pub fn bad_impl_static() -> usize { let a = [0u8; 3]; a[call((W(1usize), PhantomData)).0.0] as usize }
// D. extend
pub fn bad_extend() -> usize { let mut v: Vec<u8> = Vec::new(); v.extend((0..usize::MAX).map(|_| 0u8)); 0 }
pub fn bad_extend2() -> usize { let mut v: Vec<usize> = Vec::new(); v.extend(0..usize::MAX); 0 }
pub fn bad_big_item() -> usize { let v: Vec<[u8; 1 << 20]> = (0..1usize << 47).map(|_| [0u8; 1 << 20]).collect(); v.len() }
pub fn ctl_collect() -> usize { let v: Vec<u8> = (0..usize::MAX).map(|_| 0u8).collect(); v.len() }

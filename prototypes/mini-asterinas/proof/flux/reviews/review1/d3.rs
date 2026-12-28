#![allow(unconditional_panic, unused)]
pub trait Tr { type Out; fn out(&self) -> Self::Out; }
pub fn go<X: Tr>(x: &X) -> X::Out { x.out() }
pub fn big() -> usize { 100 }
#[cfg_attr(flux, flux::sig(fn() -> usize{v: v < 3}))]
pub fn small() -> usize { 1 }
pub struct FP<T>(fn() -> T);
impl<T> Tr for FP<T> { type Out = T; fn out(&self) -> T { (self.0)() } }
pub fn bad_fp() -> usize { let a = [0u8; 3]; a[go(&FP(big))] as usize }
pub fn bad_fp2(f: fn() -> usize) -> usize { let a = [0u8; 3]; a[go(&FP(f))] as usize }
pub struct Two<T>(T, T);
impl<T> Tr for Two<T> { type Out = T; fn out(&self) -> T { loop {} } }
pub fn bad_two() -> usize { let a = [0u8; 3]; a[go(&Two(1usize, 100))] as usize }
pub struct M<'a, T>(&'a mut T, T);
pub trait Sw { fn sw(&mut self); }
impl<'a, T> Sw for M<'a, T> { fn sw(&mut self) { std::mem::swap(self.0, &mut self.1) } }
pub fn dosw<X: Sw>(x: &mut X) { x.sw() }
pub fn bad_sw() -> usize { let a = [0u8; 3]; let mut z = 1usize; { let mut m = M(&mut z, 100); dosw(&mut m); } a[z] as usize }
impl<T, const N: usize> Tr for [T; N] { type Out = usize; fn out(&self) -> usize { N + 100 } }
pub fn bad_const() -> usize { let a = [0u8; 3]; a[go(&[1usize, 2])] as usize }
impl<A, B> Tr for (A, B) { type Out = usize; fn out(&self) -> usize { 100 } }
pub fn bad_tuple() -> usize { let a = [0u8; 3]; a[go(&(1usize, 2usize))] as usize }
impl<T: Tr> Tr for Option<T> { type Out = Option<T::Out>; fn out(&self) -> Self::Out { match self { Some(x) => Some(x.out()), None => None } } }
pub fn bad_nest() -> usize { let a = [0u8; 3]; match go(&Some(Two(100usize, 1))) { Some(v) => a[v] as usize, None => 0 } }
pub trait Bl { fn me(self) -> Self; }
impl<T> Bl for T { fn me(self) -> T { self } }
pub fn bl<X: Bl>(x: X) -> X { x.me() }
pub fn bad_bl() -> usize { let a = [0u8; 3]; a[bl(100usize)] as usize }

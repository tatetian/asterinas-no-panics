#![allow(unconditional_panic, unused)]
pub trait Run { fn run(&mut self); }
pub struct JM<F>(F);
impl<F: FnMut()> Run for JM<F> { fn run(&mut self) { (self.0)() } }
pub fn run<T: Run>(t: &mut T) { t.run() }
pub fn bad_upvar() -> usize { let a = [0u8; 3]; let mut z = 1usize; { let mut w = JM(|| { z = 100; }); run(&mut w); } a[z] as usize }
pub fn apit(f: impl Fn(usize) -> usize) -> usize { f(5) }
pub fn bad_apit() -> usize { let a = [0u8; 3]; apit(|x| a[x] as usize) }
pub fn apit_it<T>(i: impl Iterator<Item = T>) -> Option<T> { let mut i = i; i.next() }
pub fn bad_apit_it() -> usize { let a = [0u8; 3]; match apit_it([100usize].iter()) { Some(v) => a[*v] as usize, None => 0 } }
pub fn bad_apit_map() -> usize { let a = [0u8; 3]; match apit_it([1usize].iter().map(|x| *x + 100)) { Some(v) => a[v] as usize, None => 0 } }

#![allow(unconditional_panic, unused)]
// Closures whose body nobody checks.
pub trait Job { fn run(&self) -> usize; }
pub struct J<F>(F);
impl<F: Fn(usize) -> usize> Job for J<F> { fn run(&self) -> usize { (self.0)(5) } }
pub fn via_dyn(j: &dyn Job) -> usize { j.run() }
pub fn bad_dyn_job() -> usize { let a = [0u8; 3]; via_dyn(&J(|x: usize| a[x] as usize)) }
pub fn ok_method_is_reported() -> usize { let a = [0u8; 3]; J(|x: usize| a[x] as usize).run() }
pub struct JB<F: Fn(usize) -> usize>(F);
pub fn ok_struct_bound_is_reported() { let a = [0u8; 3]; let _j = JB(|x: usize| a[x] as usize); }
pub fn chain<F, G, B>(f: F) -> B where F: Fn() -> G, G: Fn(usize) -> B { f()(5) }
pub fn bad_chain() -> usize { let a = [0u8; 3]; a[chain(|| |x: usize| x + 100)] as usize }
pub fn bad_chain_body() -> usize { chain(|| |x: usize| { let a = [0u8; 3]; a[x] as usize }) }
pub fn wrap<F>(f: F) -> Option<F> { Some(f) }
pub fn call_opt<F: Fn(usize) -> usize>(f: Option<F>) -> usize { match f { Some(f) => f(5), None => 0 } }
pub fn ok_opt_is_reported() -> usize { let a = [0u8; 3]; call_opt(wrap(|x: usize| a[x] as usize)) }
pub fn call_m<F: FnMut() -> usize>(mut f: F) -> usize { f(); f(); f(); f() }
pub fn bad_state() -> usize { let a = [0u8; 3]; let mut c = 0usize; call_m(move || { let r = a[c] as usize; c += 1; r }) }

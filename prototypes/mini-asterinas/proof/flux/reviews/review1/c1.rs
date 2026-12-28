#![allow(unconditional_panic, unused)]
// B occurs in the type and in an ignored Fn clause of the impl; no associated type is involved.
pub trait Step { fn step(self) -> Self; }
pub struct Gen<B, F> { f: F, last: Option<B> }
impl<B, F: FnMut() -> B> Step for Gen<B, F> { fn step(mut self) -> Self { let v = (self.f)(); self.last = Some(v); self } }
pub fn go<G: Step>(g: G) -> G { g.step() }
pub fn bad_step() -> usize {
    let a = [0u8; 3];
    match go(Gen { f: || 100usize, last: Some(1) }).last { Some(v) => a[v] as usize, None => 0 }
}
pub fn bad_step_none() -> usize {
    let a = [0u8; 3];
    match go(Gen { f: || 100usize, last: None }).last { Some(v) => a[v] as usize, None => 0 }
}
pub fn bad_step_direct() -> usize {
    let a = [0u8; 3];
    match (Gen { f: || 100usize, last: Some(1) }).step().last { Some(v) => a[v] as usize, None => 0 }
}

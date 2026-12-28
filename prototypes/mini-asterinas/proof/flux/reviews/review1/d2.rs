#![allow(unconditional_panic, unused)]
// Unfolded struct behind a shared reference after a mutation.
#[cfg_attr(flux, flux::refined_by(n: int))]
pub struct P { #[cfg_attr(flux, flux::field(usize[n]))] x: usize, y: usize }
#[cfg_attr(flux, flux::sig(fn(&P[@n]) -> usize[n]))]
pub fn rd(p: &P) -> usize { p.x }
pub fn ap<F: Fn() -> usize>(f: F) -> usize { f() }
pub fn bad_mut_then_share() -> usize {
    let a = [0u8; 3]; let mut p = P { x: 1, y: 0 }; p.x = 100; let r = &p; let _z = r.y;
    ap(|| a[r.x] as usize)
}
pub fn bad_mut_ref(p: &mut P) -> usize {
    let a = [0u8; 3]; p.x = 1; let _ = rd(p); p.x = 100; let r = &*p; let _z = r.y;
    ap(|| a[r.x] as usize)
}
pub fn bad_join(b: bool) -> usize {
    let a = [0u8; 3]; let p = P { x: 1, y: 0 }; let q = P { x: 100, y: 0 };
    let r = if b { let _u = (&p).y; &p } else { &q }; if b { let _v = r.y; } a[rd(r)] as usize
}
#[cfg_attr(flux, flux::sig(fn(&P[@n]) requires n < 3))]
pub fn need(p: &P) {}
pub fn bad_need() { let mut p = P { x: 1, y: 0 }; p.x = 100; let r = &p; let _z = r.y; ap(|| { need(r); 0 }); }

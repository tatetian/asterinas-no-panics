// L8.1: a closure created under a path condition that is later falsified through a Cell
// (expected: rejected, because each `get` yields an unconstrained value).
use std::cell::Cell;
pub fn pick(v: &[u8]) -> u8 { let i = Cell::new(0usize); if i.get() < v.len() { let f = || v[i.get()]; i.set(100); f() } else { 0 } }
#[cfg(not(flux))]
pub fn bad() { let _ = pick(std::hint::black_box(&[1u8, 2, 3])); }

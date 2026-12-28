#![no_std]
#![allow(dead_code, unused_variables)]
// What a fourth attempt at the two open lines would start with: the end of a memory area as an index of its
// type, with the invariant "at or below TOP". The functions `ok_*` should be accepted and `bad_*` reported.
// Flux reports ok_get_mut ("assignment might be unsafe": an index cannot change through `&mut`), the derived
// `Clone` (line 10), and the three functions with masks (FW28). vma2.rs has the fact as a plain field type.
// The contracts for BTreeMap are not loaded here, so every call of the map is also reported as "may panic".
extern crate alloc;
use alloc::collections::BTreeMap;
const TOP: usize = 0x7fff_ffff_f000;
const PAGE: usize = 4096;

#[flux_attrs::refined_by(end: int)]
#[flux_attrs::invariant(end <= 140737488351232 && end % 4096 == 0)]
#[derive(Clone)]
pub struct Vma {
    #[field(usize[end])]
    pub end: usize,
    pub prot: u8,
}

#[flux_attrs::sig(fn(usize, end: usize{end <= 140737488351232}))]
fn need(start: usize, end: usize) {}

pub fn ok_get(m: &BTreeMap<usize, Vma>, at: usize) {
    if let Some(a) = m.get(&at) { need(at, a.end); }
}
pub fn ok_get_mut(m: &mut BTreeMap<usize, Vma>, at: usize, n: usize) {
    if let Some(a) = m.get_mut(&at) { if n <= a.end && n % PAGE == 0 { a.end = n; } }
}
pub fn bad_get_mut(m: &mut BTreeMap<usize, Vma>, at: usize, n: usize) {
    if let Some(a) = m.get_mut(&at) { a.end = n; }
}
pub fn ok_range(m: &BTreeMap<usize, Vma>, base: usize) {
    if let Some((&s, a)) = m.range(..=base).next_back() { if a.end > base { need(base, a.end) } }
}
pub fn ok_new(m: &mut BTreeMap<usize, Vma>, s: usize, e: usize) { if e <= TOP && e % PAGE == 0 { m.insert(s, Vma{end: e, prot: 0}); } }
pub fn bad_new(m: &mut BTreeMap<usize, Vma>, s: usize, e: usize) { m.insert(s, Vma{end: e, prot: 0}); }
pub fn ok_clone(m: &BTreeMap<usize, Vma>, at: usize) {
    if let Some(a) = m.get(&at) { let b = a.clone(); need(at, b.end); }
}
pub fn ok_owned(m: &mut BTreeMap<usize, Vma>, at: usize, e: usize) {
    if let Some(a) = m.get(&at) { let mut b = a.clone(); if e <= TOP && e % PAGE == 0 { b.end = e; m.insert(at, b); } }
}
pub fn bad_owned(m: &mut BTreeMap<usize, Vma>, at: usize, e: usize) {
    if let Some(a) = m.get(&at) { let mut b = a.clone(); b.end = e; m.insert(at, b); }
}
pub fn ok_iter(m: &BTreeMap<usize, Vma>) { for (&b, a) in m.iter() { need(b, a.end); } }
pub fn ok_mask_le(addr: usize) { if addr <= TOP { need(0, addr & !(PAGE - 1)) } }
pub fn ok_mask_page(m: &BTreeMap<usize, Vma>, addr: usize) {
    let base = addr & !(PAGE - 1);
    if let Some((&s, a)) = m.range(..=base).next_back() { if a.end > base { need(base, base + PAGE) } }
}
pub fn bad_mask_page(m: &BTreeMap<usize, Vma>, addr: usize) {
    let base = addr & !(PAGE - 1);
    if let Some((&s, a)) = m.range(..=base).next_back() { if a.end > base { need(base, base + PAGE + 1) } }
}

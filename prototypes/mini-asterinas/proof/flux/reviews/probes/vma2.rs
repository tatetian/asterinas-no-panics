#![no_std]
#![allow(dead_code, unused_variables)]
// The same as vma.rs, but the fact is a plain type of the field and not an index of the struct.
extern crate alloc;
use alloc::collections::BTreeMap;
const TOP: usize = 0x7fff_ffff_f000;
const PAGE: usize = 4096;

#[flux_attrs::refined_by()]
pub struct Vma {
    #[field(usize{v: v <= 140737488351232})]
    pub end: usize,
    pub prot: u8,
}

#[flux_attrs::sig(fn(usize, end: usize{end <= 140737488351232}))]
fn need(start: usize, end: usize) {}

pub fn ok_get(m: &BTreeMap<usize, Vma>, at: usize) {
    if let Some(a) = m.get(&at) { need(at, a.end); }
}
pub fn ok_get_mut(m: &mut BTreeMap<usize, Vma>, at: usize, n: usize) {
    if let Some(a) = m.get_mut(&at) { if a.end > n { a.end = n; } }
}
pub fn bad_get_mut(m: &mut BTreeMap<usize, Vma>, at: usize, n: usize) {
    if let Some(a) = m.get_mut(&at) { a.end = n; }
}
pub fn ok_range(m: &BTreeMap<usize, Vma>, base: usize) {
    if let Some((&s, a)) = m.range(..=base).next_back() { if a.end > base { need(base, base + 1) } }
}
pub fn ok_range_filter(m: &BTreeMap<usize, Vma>, base: usize) {
    if let Some((&s, a)) = m.range(..=base).next_back().filter(|(_, a)| a.end > base) { need(base, base + 1) }
}
pub fn ok_new(m: &mut BTreeMap<usize, Vma>, s: usize, e: usize) { if e <= TOP { m.insert(s, Vma{end: e, prot: 0}); } }
pub fn bad_new(m: &mut BTreeMap<usize, Vma>, s: usize, e: usize) { m.insert(s, Vma{end: e, prot: 0}); }
pub fn ok_iter(m: &BTreeMap<usize, Vma>) { for (&b, a) in m.iter() { need(b, a.end); } }

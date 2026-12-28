#![allow(unused)]
extern crate alloc;
const TOP: usize = 0x7fff_ffff_f000;
const PAGE: usize = 4096;

#[flux::sig(fn[hrn q: T -> bool](Option<T>, P) -> Option<T{v: q(v)}> where P: FnOnce(&T[@x]) -> bool{b: b => q(x)})]
pub fn filt<T, P>(o: Option<T>, p: P) -> Option<T> where P: FnOnce(&T) -> bool {
    match o { Some(x) => if p(&x) { Some(x) } else { None }, None => None }
}

#[flux::sig(fn(end: usize{end <= 140737488351232}))]
fn need(end: usize) {}

pub fn ok_filt(a: usize, b: usize) -> Option<()> {
    let end = filt(a.checked_add(b), |e| *e <= TOP)?;
    need(end);
    Some(())
}
pub fn bad_filt(a: usize, b: usize) -> Option<()> {
    let end = filt(a.checked_add(b), |e| *e <= TOP + 1)?;
    need(end);
    Some(())
}
pub fn ok_std(a: usize, b: usize) -> Option<()> {
    let end = a.checked_add(b).filter(|e| *e <= TOP)?;
    need(end);
    Some(())
}
pub fn ok_mask(addr: usize) {
    if addr < TOP {
        let base = addr & !(PAGE - 1);
        need(base + PAGE);
    }
}

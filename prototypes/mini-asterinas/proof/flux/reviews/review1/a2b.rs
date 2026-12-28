#![allow(unconditional_panic, unused)]
pub fn nxt<T>(x: &mut dyn Iterator<Item = T>) -> Option<T> { x.next() }
pub fn bad_dyn_iter(x: &mut dyn Iterator<Item = usize>) -> usize {
    let a = [0u8; 3];
    match nxt(x) { Some(v) => a[v] as usize, None => 0 }
}

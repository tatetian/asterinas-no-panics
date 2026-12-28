extern crate flux_core;
use std::ops::Deref;
pub struct Guard<'a>(&'a [u8]);
impl Deref for Guard<'_> {
    type Target = [u8];
    fn deref(&self) -> &[u8] { self.0 }
}
#[cfg(repeated)]
pub fn first(g: &Guard<'_>) -> u8 {
    if g.len() > 0 { g[0] } else { 0 }
}
#[cfg(rebound)]
pub fn first(g: &Guard<'_>) -> u8 {
    let v = &**g;
    if v.len() > 0 { v[0] } else { 0 }
}

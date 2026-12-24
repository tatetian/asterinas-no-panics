extern crate bomb;
#[cfg(flux)]
extern crate flux_alloc;
#[cfg(flux)]
extern crate flux_core;
pub fn bad() {
    let _bomb = bomb::Bomb;
}
#[allow(dead_code)]
fn main() {
    bad();
}

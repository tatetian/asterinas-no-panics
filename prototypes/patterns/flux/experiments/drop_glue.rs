extern crate flux_alloc;
extern crate flux_core;
struct Bomb;
impl Drop for Bomb {
    fn drop(&mut self) {
        panic!("drop bomb");
    }
}
pub fn implicit_drop() {
    let _bomb = Bomb;
}
pub fn explicit_drop() {
    drop(Bomb);
}
fn main() {
    implicit_drop();
}

pub struct Bomb;
impl Drop for Bomb {
    fn drop(&mut self) {
        panic!("external Drop panic");
    }
}

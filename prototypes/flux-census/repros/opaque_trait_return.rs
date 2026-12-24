pub trait Driver {
    fn callback(&self) -> impl FnMut(&[u8]) + '_;
}
pub struct T;
impl Driver for T {
    fn callback(&self) -> impl FnMut(&[u8]) + '_ { |_| {} }
}
pub fn invoke(t: &T) { t.callback()(&[]); }

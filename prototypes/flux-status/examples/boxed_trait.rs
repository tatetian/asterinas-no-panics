// Isolate the unsizing conversion from the subsequent dyn Fn call in p08.
pub trait Device {}
impl Device for u8 {}
pub fn coerce(x: Box<u8>) -> Box<dyn Device> { x }

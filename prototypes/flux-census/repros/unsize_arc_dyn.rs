use std::sync::Arc;
pub trait Device {}
impl Device for u8 {}
pub fn coerce(x: Arc<u8>) -> Arc<dyn Device> { x }

extern crate external;
mod probe { include!("overflow_add.rs"); }
fn main() { probe::bad(u8::MAX); }

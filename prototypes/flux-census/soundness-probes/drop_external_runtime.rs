extern crate external;
mod probe { include!("drop_external.rs"); }
fn main() { let b = external::Bomb; probe::bad(b); }

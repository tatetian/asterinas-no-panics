extern crate external;
mod probe { include!("overflow_mul.rs"); }
fn main() { probe::bad(128); }

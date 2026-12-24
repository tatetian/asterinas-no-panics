extern crate external;
mod probe { include!("overflow_sub.rs"); }
fn main() { probe::bad(0); }

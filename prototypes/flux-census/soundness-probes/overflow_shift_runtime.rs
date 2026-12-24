extern crate external;
mod probe { include!("overflow_shift.rs"); }
fn main() { probe::bad(128); }

extern crate external;
mod probe { include!("overflow_neg.rs"); }
fn main() { probe::bad(i8::MIN); }

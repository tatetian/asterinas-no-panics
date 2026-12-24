extern crate external;
mod probe { include!("cast_truncation.rs"); }
fn main() { probe::bad(256); }

extern crate external;
mod probe { include!("closure_external.rs"); }
fn main() { probe::bad(&[], 0); }

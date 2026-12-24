extern crate external;
mod probe { include!("operator_index.rs"); }
fn main() { probe::bad(&[], 0); }

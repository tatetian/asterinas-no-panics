extern crate external;
mod probe { include!("closure_iterator_map.rs"); }
fn main() { probe::bad(&[], &[0]); }

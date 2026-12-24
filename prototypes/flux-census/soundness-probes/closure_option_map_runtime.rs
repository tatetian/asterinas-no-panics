extern crate external;
mod probe { include!("closure_option_map.rs"); }
fn main() { probe::bad(&[], 0); }

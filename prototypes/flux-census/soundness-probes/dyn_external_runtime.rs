extern crate external;
mod probe { include!("dyn_external.rs"); }
fn main() { probe::bad(&external::Actor); }

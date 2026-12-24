extern crate external;
mod probe { include!("closure_external_panic.rs"); }
fn main() { probe::bad(); }

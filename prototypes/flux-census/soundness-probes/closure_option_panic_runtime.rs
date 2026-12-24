extern crate external;
mod probe { include!("closure_option_panic.rs"); }
fn main() { probe::bad(); }

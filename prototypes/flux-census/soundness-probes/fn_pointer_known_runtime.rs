extern crate external;
mod probe { include!("fn_pointer_known.rs"); }
fn main() { probe::bad(); }

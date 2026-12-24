extern crate external;
mod probe { include!("fn_pointer_external.rs"); }
fn main() { probe::bad(external::explode); }

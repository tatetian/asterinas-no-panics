extern crate external;
mod probe { include!("operator_duration_add.rs"); }
fn main() { probe::bad(std::time::Duration::MAX); }

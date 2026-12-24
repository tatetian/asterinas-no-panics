extern crate external;
mod probe { include!("operator_duration_sub.rs"); }
fn main() { probe::bad(std::time::Duration::ZERO); }

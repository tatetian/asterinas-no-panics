extern crate external;
mod probe { include!("drop_local.rs"); }
fn main() { probe::bad(probe::Bomb); }

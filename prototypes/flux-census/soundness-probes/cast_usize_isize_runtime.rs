extern crate external;
mod probe { include!("cast_usize_isize.rs"); }
fn main() { probe::bad(usize::MAX); }

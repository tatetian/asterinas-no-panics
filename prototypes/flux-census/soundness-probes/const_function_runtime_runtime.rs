extern crate external;
mod probe { include!("const_function_runtime.rs"); }
fn main() { probe::bad(1); }

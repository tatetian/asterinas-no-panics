#[path = "/root/no-panic-tools/aster-exp2-negative/kernel/libs/jhash/src/lib.rs"] mod j;
fn main() { assert!(std::panic::catch_unwind(|| { j::jhash_slice(&[0; 25], 0); }).is_err()); }

#![allow(unconditional_panic, unused)]
static TABLE: [fn(usize) -> usize; 1] = [|x| { let a = [0u8; 3]; a[x] as usize }];
pub fn bad_table() -> usize { TABLE[0](9) }

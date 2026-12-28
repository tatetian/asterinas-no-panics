#![allow(unconditional_panic, unused)]
use flux_rs::attrs::*;
#[extern_spec(core::str)]
impl str {
    #[no_panic]
    #[sig(fn(&str[@s]) -> usize[str_len(s)])]
    fn len(&self) -> usize;
}
pub fn bad_backslash_n() -> usize { let a = [0u8; 2]; a["\\n".len()] as usize }
pub fn bad_backslash() -> usize { let a = [0u8; 2]; a["\\\\".len()] as usize }
pub fn bad_accent() -> usize { let a = [0u8; 2]; a["é".len()] as usize }

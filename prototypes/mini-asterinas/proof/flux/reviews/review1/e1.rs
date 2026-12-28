#![allow(unconditional_panic, unused)]
use flux_rs::attrs::*;
// The contracts of stage5 for str, copied.
#[extern_spec(core::str)]
impl str {
    #[no_panic]
    #[sig(fn(&str[@s]) -> usize[str_len(s)])]
    fn len(&self) -> usize;
    #[no_panic]
    #[sig(fn(&str[@s]) -> &[u8][str_len(s)])]
    fn as_bytes(&self) -> &[u8];
}
pub fn ok_ascii() -> usize { let a = [0u8; 3]; a["ab".len()] as usize }
pub fn bad_ascii() -> usize { let a = [0u8; 3]; a["abc".len()] as usize }
pub fn bad_accent() -> usize { let a = [0u8; 2]; a["é".len()] as usize }
pub fn bad_kanji() -> usize { let a = [0u8; 3]; a["漢字".len()] as usize }
pub fn probe_newline_is_1() -> usize { let a = [0u8; 2]; a["\n".len()] as usize }
pub fn bad_newline_is_2() -> usize { let a = [0u8; 1]; a["\n\n".len() - 2] as usize }
pub fn bad_backslash_u() -> usize { let a = [0u8; 2]; a["\\u{2f}".len()] as usize }
pub fn bad_quote() -> usize { let a = [0u8; 2]; a["\"\"".len()] as usize }

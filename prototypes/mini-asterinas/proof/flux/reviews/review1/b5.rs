pub fn call_ptr(f: fn(usize) -> usize) -> usize { f(9) }
pub fn bad() -> usize { call_ptr(|x| { let a = [0u8; 3]; a[x] as usize }) }
pub fn thru(f: fn(Option<usize>) -> usize) -> usize { f(None) }
pub fn bad_unwrap() -> usize { thru(Option::unwrap) }

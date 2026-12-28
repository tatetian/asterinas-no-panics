#![allow(unconditional_panic, unused)]
use flux_rs::attrs::*;
#[extern_spec(core::option)] #[refined_by(b: bool)]
enum Option<T> { #[variant(Option<T>[false])] None, #[variant((T) -> Option<T>[true])] Some(T) }
#[trusted] #[sig(fn(&str[@s]) -> Option<usize>[str_contains(s, "/")])]
pub fn find_slash(s: &str) -> Option<usize> { s.rfind('/') }
#[no_panic] #[trusted] #[sig(fn(Option<usize>[true]) -> usize)]
pub fn must(o: Option<usize>) -> usize { o.unwrap() }
pub fn ok_slash() -> usize { must(find_slash("a/b")) }
pub fn bad_none() -> usize { must(find_slash("ab")) }

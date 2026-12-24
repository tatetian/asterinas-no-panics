#![flux::defs { fn boundary(s: str, n: int) -> bool; }]
// P19: Strings, UTF-8, and formatting contracts.
// Sources: kernel/core/src/fs/fs_impls/procfs/thread_self.rs:25-29;
// kernel/core/src/fs/fs_impls/procfs/pid/task/mounts.rs:42-56.
// Procfs formatting uses primitive/string Display implementations which propagate
// only formatter errors; formatting into a String has an infallible write sink.
// Formatted strings are UTF-8, but substring offsets still need char boundaries.
// Verification needs transitive Display contracts plus byte/boundary provenance;
// prefix and UTF-8 roundtrip below extend the formatting site as library examples.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::fmt;

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    struct ThreadPath {
        pid: u64,
        tid: u64,
    }
    impl fmt::Display for ThreadPath {
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            write!(f, "{}/task/{}", self.pid, self.tid)
        }
    }
    fn prefix(text: &str, end: usize) -> Option<&str> {
        if !text.is_char_boundary(end) {
            return None;
        }
        Some(&text[..end])
    }
    pub fn client(pid: u64, tid: u64, label: &str, end: usize) -> Option<String> {
        let path = format!("{}:{}", ThreadPath { pid, tid }, label);
        let text = std::str::from_utf8(path.as_bytes()).unwrap();
        Some(prefix(text, end)?.to_owned())
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    struct FailingDisplay;
    impl fmt::Display for FailingDisplay {
        fn fmt(&self, _f: &mut fmt::Formatter<'_>) -> fmt::Result {
            Err(fmt::Error)
        }
    }
    // BAD: format! panics if Display returns Err despite the infallible String sink.
    #[cfg(any(not(flux_one_bad), flux_bad_failing_display))]
    pub fn failing_display() -> String {
        format!("{}", FailingDisplay)
    }
    // BAD: a byte length guard does not imply a UTF-8 character boundary.
    #[cfg(any(not(flux_one_bad), flux_bad_byte_prefix))]
    pub fn byte_prefix(text: &str, end: usize) -> Option<&str> {
        if end > text.len() {
            return None;
        }
        Some(&text[..end])
    }
    // BAD: arbitrary bytes are not necessarily valid UTF-8.
    #[cfg(any(not(flux_one_bad), flux_bad_unchecked_utf8))]
    pub fn unchecked_utf8(bytes: &[u8]) -> &str {
        std::str::from_utf8(bytes).unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn valid_formatting_and_boundaries() {
        assert_eq!(good::client(1, 2, "é", 9), Some("1/task/2:".to_owned()));
        assert_eq!(good::client(1, 2, "é", 10), None);
        assert_eq!(good::client(u64::MAX, 0, "", usize::MAX), None);
    }
    #[test]
    #[should_panic]
    fn formatter_error() {
        bad::failing_display();
    }
    #[test]
    #[should_panic]
    fn split_character() {
        bad::byte_prefix("é", 1);
    }
    #[test]
    #[should_panic]
    fn invalid_encoding() {
        bad::unchecked_utf8(&[255]);
    }
}

extern crate flux_attrs;
use std::{
    ops::{Index, RangeTo},
    slice::SliceIndex,
};

use flux_attrs::extern_spec;
// ASSUMPTION: boundary(s,n) denotes a valid UTF-8 byte boundary within s.
#[extern_spec]
impl str {
    #[flux::no_panic]
    #[flux::sig(fn(&str[@s], n: usize) -> bool[boundary(s,n)])]
    fn is_char_boundary(&self, index: usize) -> bool;
}
#[extern_spec]
#[flux::assoc(fn in_bounds(r: Self, s: str) -> bool { boundary(s, r.end) })]
impl SliceIndex<str> for RangeTo<usize> {}
#[extern_spec]
#[flux::assoc(fn in_bounds(s: str, i: I) -> bool { <I as SliceIndex<str>>::in_bounds(i,s) })]
impl<I: SliceIndex<str>> Index<I> for str {
    #[flux::no_panic]
    #[flux::sig(fn(&str[@s], i: I{<I as SliceIndex<str>>::in_bounds(i,s)}) -> &I::Output)]
    fn index(&self, index: I) -> &I::Output;
}

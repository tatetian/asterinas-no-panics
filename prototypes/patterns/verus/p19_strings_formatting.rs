// P19: Strings, UTF-8, and formatting contracts.
// Sources: kernel/core/src/fs/fs_impls/procfs/thread_self.rs:25-29;
// kernel/core/src/fs/fs_impls/procfs/pid/task/mounts.rs:42-56.
// Procfs formatting uses primitive/string Display implementations which propagate
// only formatter errors; formatting into a String has an infallible write sink.
// Formatted strings are UTF-8, but substring offsets still need char boundaries.
// Verification needs transitive Display contracts plus byte/boundary provenance;
// prefix and UTF-8 roundtrip below extend the formatting site as library examples.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::fmt;

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    struct ThreadPath {
        pid: u64,
        tid: u64,
    }
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    impl fmt::Display for ThreadPath {
        #[cfg_attr(verus_keep_ghost, verus_spec)]
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            write!(f, "{}/task/{}", self.pid, self.tid)
        }
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn prefix(text: &str, end: usize) -> Option<&str> {
        if !text.is_char_boundary(end) {
            return None;
        }
        Some(&text[..end])
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(pid: u64, tid: u64, label: &str, end: usize) -> Option<String> {
        let path = format!("{}:{}", ThreadPath { pid, tid }, label);
        let text = std::str::from_utf8(path.as_bytes()).unwrap();
        Some(prefix(text, end)?.to_owned())
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    #[cfg(any(test, bad_all, bad_failing_display))]
    struct FailingDisplay;
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    #[cfg(any(test, bad_all, bad_failing_display))]
    impl fmt::Display for FailingDisplay {
        #[cfg_attr(verus_keep_ghost, verus_spec)]
        fn fmt(&self, _f: &mut fmt::Formatter<'_>) -> fmt::Result {
            Err(fmt::Error)
        }
    }
    // BAD: format! panics if Display returns Err despite the infallible String sink.
    #[cfg(any(test, bad_all, bad_failing_display))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn failing_display() -> String {
        format!("{}", FailingDisplay)
    }
    // BAD: a byte length guard does not imply a UTF-8 character boundary.
    #[cfg(any(test, bad_all, bad_byte_prefix))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn byte_prefix(text: &str, end: usize) -> Option<&str> {
        if end > text.len() {
            return None;
        }
        Some(&text[..end])
    }
    // BAD: arbitrary bytes are not necessarily valid UTF-8.
    #[cfg(any(test, bad_all, bad_unchecked_utf8))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn unchecked_utf8(bytes: &[u8]) -> &str {
        std::str::from_utf8(bytes).unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn valid_formatting_and_boundaries() {
        assert_eq!(good::client(1, 2, "é", 9), Some("1/task/2:".to_owned()));
        assert_eq!(good::client(1, 2, "é", 10), None);
        assert_eq!(good::client(u64::MAX, 0, "", usize::MAX), None);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn formatter_error() {
        bad::failing_display();
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn split_character() {
        bad::byte_prefix("é", 1);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn invalid_encoding() {
        bad::unchecked_utf8(&[255]);
    }
}

// P01: Guarded index / slice.
// Sources: kernel/core/src/syscall/mod.rs:219-299;
// kernel/core/src/fs/initramfs.rs:51,259-276 (unguarded counterexample).
// Syscall arguments have exactly six slots, and dispatch uses constant indices
// below six. A variable-length input needs a length guard before the same access;
// the gzip parser instead relies on trusted boot data and can panic on bad data.
// Verification needs branch-sensitive bounds and subtraction-before-addition facts.
#![allow(dead_code, unused)]
#![crate_type = "lib"]

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    pub fn client(args: [u64; 6], bytes: &[u8], offset: usize) -> Option<(u64, &[u8])> {
        let arg = dispatch(&args);
        let tail = window(bytes, offset, 4)?;
        Some((arg, tail))
    }

    fn dispatch(args: &[u64; 6]) -> u64 {
        args[0] ^ args[5]
    }

    // The guard models a validated input boundary, absent in the gzip parser.
    fn window(buf: &[u8], offset: usize, count: usize) -> Option<&[u8]> {
        if offset > buf.len() || count > buf.len() - offset {
            return None;
        }
        Some(&buf[offset..offset + count])
    }
}

#[cfg(not(flux_good))]
mod bad {
    // BAD: equality admits the first out-of-bounds index, even for an empty slice.
    #[cfg(any(not(flux_one_bad), flux_bad_off_by_one))]
    pub fn off_by_one(bytes: &[u8], index: usize) -> Option<u8> {
        if index <= bytes.len() {
            Some(bytes[index])
        } else {
            None
        }
    }

    // BAD: wrapped addition passes the guard; subtraction then yields usize::MAX.
    #[cfg(any(not(flux_one_bad), flux_bad_wrapped_guard))]
    pub fn wrapped_guard(bytes: &[u8], index: usize) -> Option<u8> {
        let next = index.wrapping_add(1);
        if next < bytes.len() {
            Some(bytes[next.wrapping_sub(1)])
        } else {
            None
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn guarded_inputs() {
        assert_eq!(good::client([1; 6], b"abcde", 1), Some((0, &b"bcde"[..])));
        assert_eq!(good::client([0; 6], b"", usize::MAX), None);
        assert_eq!(good::client([0; 6], b"abc", 0), None);
    }

    #[test]
    #[should_panic]
    fn equal_to_length() {
        bad::off_by_one(&[], 0);
    }

    #[test]
    #[should_panic]
    fn wraparound() {
        bad::wrapped_guard(&[1], usize::MAX);
    }
}

// P14: Bounded conversion and unreachable match arms.
// Sources: kernel/core/src/device/tty/vt/mod.rs:49-65;
// kernel/core/src/device/tty/vt/manager/mod.rs:307-310;
// kernel/core/src/util/ioctl/sealed.rs:65-67.
// The VT loop produces indices 2..=63, which fit u8 and satisfy VtIndex::new.
// Extracting two ioctl bits similarly produces only four possible values.
// Verification needs integer range, cast, and exhaustive bit-mask reasoning.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::num::NonZeroU8;

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;
#[cfg_attr(verus_keep_ghost, verus_verify)]
const MAX_CONSOLES: usize = 63;
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct VtIndex(NonZeroU8);
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl VtIndex {
    #[cfg_attr(verus_keep_ghost, verus_spec(r => ensures r is Some <==> 0 < value <= 63))]
    fn new(value: u8) -> Option<Self> {
        if value == 0 || value as usize > MAX_CONSOLES {
            return None;
        }
        Some(Self(NonZeroU8::new(value).unwrap()))
    }
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn disallocate_all() -> usize {
        let mut count = 0;
        #[cfg_attr(verus_keep_ghost, verus_spec(invariant count == i - 1))]
        for i in 1..MAX_CONSOLES {
            let index = VtIndex::new((i + 1) as u8).unwrap();
            let _ = index.0.get();
            count += 1;
        }
        count
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn direction(raw: u32) -> u8 {
        #[cfg(verus_keep_ghost)]
        proof! { assert(raw >> 30 <= 3) by(bit_vector); }
        match raw >> 30 {
            0 => 0,
            1 => 1,
            2 => 2,
            3 => 3,
            _ => unreachable!("two-bit direction"),
        }
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(raw: u32) -> (usize, u8) {
        (disallocate_all(), direction(raw))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: the inclusive loop creates index 64, which VtIndex rejects.
    #[cfg(any(test, bad_all, bad_extra_console))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn extra_console() {
        for i in 1..=MAX_CONSOLES {
            VtIndex::new((i + 1) as u8).unwrap();
        }
    }
    // BAD: extracting three bits admits values four through seven.
    #[cfg(any(test, bad_all, bad_extra_bit))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn extra_bit(raw: u32) -> u8 {
        match raw >> 29 {
            0 => 0,
            1 => 1,
            2 => 2,
            3 => 3,
            _ => unreachable!("incorrectly assumed two-bit direction"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn bounded_values() {
        assert_eq!(good::client(0), (62, 0));
        assert_eq!(good::client(u32::MAX), (62, 3));
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn loop_end() {
        bad::extra_console();
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn impossible_arm_reached() {
        bad::extra_bit(u32::MAX);
    }
}

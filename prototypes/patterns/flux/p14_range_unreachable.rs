// P14: Bounded conversion and unreachable match arms.
// Sources: kernel/core/src/device/tty/vt/mod.rs:49-65;
// kernel/core/src/device/tty/vt/manager/mod.rs:307-310;
// kernel/core/src/util/ioctl/sealed.rs:65-67.
// The VT loop produces indices 2..=63, which fit u8 and satisfy VtIndex::new.
// Extracting two ioctl bits similarly produces only four possible values.
// Verification needs integer range, cast, and exhaustive bit-mask reasoning.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::num::NonZeroU8;
const MAX_CONSOLES: usize = 63;
#[cfg(not(flux_good))]
mod legacy {
    use super::*;
    pub(super) struct VtIndex(NonZeroU8);
    impl VtIndex {
        pub(super) fn new(value: u8) -> Option<Self> {
            if value == 0 || value as usize > MAX_CONSOLES {
                return None;
            }
            Some(Self(NonZeroU8::new(value).unwrap()))
        }
    }
}
#[cfg(not(flux_good))]
use legacy::*;

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    struct VtIndex(#[flux::field(u8{v: 0 < v && v <= 63})] u8);
    impl VtIndex {
        #[flux::sig(fn(value: u8) -> Option<Self>[0 < value && value <= 63])]
        fn new(value: u8) -> Option<Self> {
            if value == 0 || value as usize > MAX_CONSOLES {
                return None;
            }
            Some(Self(value))
        }
    }
    fn disallocate_all() -> usize {
        let mut count = 0;
        let mut i = 1;
        while i < MAX_CONSOLES {
            let index = VtIndex::new((i + 1) as u8).unwrap();
            let _ = index.0;
            count += 1;
            i += 1;
        }
        count
    }
    fn direction(raw: u32) -> u8 {
        // For unsigned u32 this is exactly raw >> 30.
        match raw / 1_073_741_824 {
            0 => 0,
            1 => 1,
            2 => 2,
            3 => 3,
            _ => unreachable!("two-bit direction"),
        }
    }
    pub fn client(raw: u32) -> (usize, u8) {
        (disallocate_all(), direction(raw))
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: the inclusive loop creates index 64, which VtIndex rejects.
    #[cfg(any(not(flux_one_bad), flux_bad_extra_console))]
    pub fn extra_console() {
        for i in 1..=MAX_CONSOLES {
            VtIndex::new((i + 1) as u8).unwrap();
        }
    }
    // BAD: extracting three bits admits values four through seven.
    #[cfg(any(not(flux_one_bad), flux_bad_extra_bit))]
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
    fn bounded_values() {
        assert_eq!(good::client(0), (62, 0));
        assert_eq!(good::client(u32::MAX), (62, 3));
    }
    #[test]
    #[should_panic]
    fn loop_end() {
        bad::extra_console();
    }
    #[test]
    #[should_panic]
    fn impossible_arm_reached() {
        bad::extra_bit(u32::MAX);
    }
}

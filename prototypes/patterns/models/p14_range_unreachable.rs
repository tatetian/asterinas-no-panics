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
struct VtIndex(NonZeroU8);
impl VtIndex {
    fn new(value: u8) -> Option<Self> {
        if value == 0 || value as usize > MAX_CONSOLES {
            return None;
        }
        Some(Self(NonZeroU8::new(value).unwrap()))
    }
}

mod good {
    use super::*;
    fn disallocate_all() -> usize {
        let mut count = 0;
        for i in 1..MAX_CONSOLES {
            let index = VtIndex::new((i + 1) as u8).unwrap();
            let _ = index.0.get();
            count += 1;
        }
        count
    }
    fn direction(raw: u32) -> u8 {
        match raw >> 30 {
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

mod bad {
    use super::*;
    // BAD: the inclusive loop creates index 64, which VtIndex rejects.
    pub fn extra_console() {
        for i in 1..=MAX_CONSOLES {
            VtIndex::new((i + 1) as u8).unwrap();
        }
    }
    // BAD: extracting three bits admits values four through seven.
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

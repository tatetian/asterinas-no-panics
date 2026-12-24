// P17: Integer and slice-to-array conversions.
// Sources: kernel/core/src/arch/x86/ptrace.rs:135-143,647-656;
// kernel/core/src/syscall/set_priority.rs:24-29.
// Ptrace reads machine words from ranges whose length equals size_of::<usize>();
// setpriority clamps values before converting them to its bounded nice type.
// The model keeps exact-size try_into().unwrap() and a bounded integer narrowing.
// Verification needs slice-length equalities, cast ranges, and overflow-safe ends.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::mem::size_of;

mod good {
    use super::*;
    fn read_word(bytes: &[u8], offset: usize) -> usize {
        usize::from_ne_bytes(
            bytes[offset..offset + size_of::<usize>()]
                .try_into()
                .unwrap(),
        )
    }
    fn narrow(priority: i64) -> i8 {
        i8::try_from(priority.clamp(-20, 19)).unwrap()
    }
    pub fn client(bytes: &[u8], offset: usize, priority: i64) -> Option<(usize, i8)> {
        if offset > bytes.len() || size_of::<usize>() > bytes.len() - offset {
            return None;
        }
        Some((read_word(bytes, offset), narrow(priority)))
    }
}

mod bad {
    // BAD: the slice bounds are valid but its length is three, not four.
    pub fn wrong_length(bytes: &[u8]) -> Option<u32> {
        if bytes.len() < 3 {
            return None;
        }
        Some(u32::from_ne_bytes(bytes[..3].try_into().unwrap()))
    }
    // BAD: arbitrary wide integers do not fit in the narrow integer type.
    pub fn unchecked_narrow(priority: i64) -> i8 {
        i8::try_from(priority).unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_words_and_clamps() {
        let bytes = usize::MAX.to_ne_bytes();
        assert_eq!(good::client(&bytes, 0, i64::MAX), Some((usize::MAX, 19)));
        assert_eq!(good::client(&bytes, 0, i64::MIN), Some((usize::MAX, -20)));
        assert_eq!(good::client(&bytes, usize::MAX, 0), None);
        assert_eq!(good::client(&[], 0, 0), None);
    }
    #[test]
    #[should_panic]
    fn wrong_array_length() {
        bad::wrong_length(&[0; 3]);
    }
    #[test]
    #[should_panic]
    fn out_of_integer_range() {
        bad::unchecked_narrow(128);
    }
}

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

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    #[flux::sig(fn(bytes: &[u8][@n], offset: usize{offset <= n && usize::BITS / 8 <= n - offset}) -> usize)]
    #[flux::no_panic]
    fn read_word(bytes: &[u8], offset: usize) -> usize {
        usize::from_ne_bytes(
            <[u8; size_of::<usize>()]>::try_from(&bytes[offset..offset + size_of::<usize>()])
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

#[cfg(not(flux_good))]
mod bad {
    // BAD: the slice bounds are valid but its length is three, not four.
    #[cfg(any(not(flux_one_bad), flux_bad_wrong_length))]
    pub fn wrong_length(bytes: &[u8]) -> Option<u32> {
        if bytes.len() < 3 {
            return None;
        }
        Some(u32::from_ne_bytes(bytes[..3].try_into().unwrap()))
    }
    // BAD: arbitrary wide integers do not fit in the narrow integer type.
    #[cfg(any(not(flux_one_bad), flux_bad_unchecked_narrow))]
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

extern crate flux_attrs;
// ASSUMPTION: primitive clamp returns the bounded value and panics only for min > max.
#[flux_attrs::extern_spec]
impl Ord for i64 {
    #[flux::no_panic]
    #[flux::sig(fn(x: i64, lo: i64, hi: i64{lo <= hi}) -> i64{v: lo <= v && v <= hi})]
    fn clamp(self, min: i64, max: i64) -> i64;
}
// ASSUMPTION: Copy slice-to-array conversion is Ok exactly when lengths match.
#[flux_attrs::extern_spec]
impl<'a, T: Copy + 'a, const N: usize> TryFrom<&'a [T]> for [T; N] {
    #[flux::no_panic]
    #[flux::sig(fn(&[T][@n]) -> Result<[T; N], _>[n == N])]
    fn try_from(slice: &'a [T]) -> Result<[T; N], std::array::TryFromSliceError>;
}

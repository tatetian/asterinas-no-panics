// P17: Integer and slice-to-array conversions.
// Sources: kernel/core/src/arch/x86/ptrace.rs:135-143,647-656;
// kernel/core/src/syscall/set_priority.rs:24-29.
// Ptrace reads machine words from ranges whose length equals size_of::<usize>();
// setpriority clamps values before converting them to its bounded nice type.
// The model keeps exact-size try_into().unwrap() and a bounded integer narrowing.
// Verification needs slice-length equalities, cast ranges, and overflow-safe ends.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::mem::size_of;

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

// TRUST: native-byte conversion is total; slice-to-array succeeds iff lengths match.
// Numeric byte order is irrelevant to panic-freedom. These are std contracts, not proved here.
#[cfg(verus_keep_ghost)]
verus! {
    #[verifier::external_body]
    #[verifier::external_type_specification]
    pub struct ExTryFromSliceError(core::array::TryFromSliceError);
    pub assume_specification [usize::from_ne_bytes](bytes: [u8; 8]) -> usize;
    pub assume_specification [u32::from_ne_bytes](bytes: [u8; 4]) -> u32;
    pub assume_specification<'a, T: Copy, const N: usize>
        [<[T; N] as TryFrom<&'a [T]>>::try_from](bytes: &[T])
        -> (r: Result<[T; N], core::array::TryFromSliceError>)
        ensures r is Ok <==> bytes.len() == N;
    global size_of usize == 8;
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec(requires
        offset <= bytes.len(), size_of::<usize>() <= bytes.len() - offset,
    ))]
    fn read_word(bytes: &[u8], offset: usize) -> usize {
        usize::from_ne_bytes(
            <[u8; size_of::<usize>()]>::try_from(&bytes[offset..offset + size_of::<usize>()])
                .unwrap(),
        )
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn narrow(priority: i64) -> i8 {
        i8::try_from(priority.clamp(-20, 19)).unwrap()
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(bytes: &[u8], offset: usize, priority: i64) -> Option<(usize, i8)> {
        if offset > bytes.len() || size_of::<usize>() > bytes.len() - offset {
            return None;
        }
        Some((read_word(bytes, offset), narrow(priority)))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;
    // BAD: the slice bounds are valid but its length is three, not four.
    #[cfg(any(test, bad_all, bad_wrong_length))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn wrong_length(bytes: &[u8]) -> Option<u32> {
        if bytes.len() < 3 {
            return None;
        }
        Some(u32::from_ne_bytes(
            <[u8; 4]>::try_from(&bytes[..3]).unwrap(),
        ))
    }
    // BAD: arbitrary wide integers do not fit in the narrow integer type.
    #[cfg(any(test, bad_all, bad_unchecked_narrow))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn unchecked_narrow(priority: i64) -> i8 {
        i8::try_from(priority).unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn exact_words_and_clamps() {
        let bytes = usize::MAX.to_ne_bytes();
        assert_eq!(good::client(&bytes, 0, i64::MAX), Some((usize::MAX, 19)));
        assert_eq!(good::client(&bytes, 0, i64::MIN), Some((usize::MAX, -20)));
        assert_eq!(good::client(&bytes, usize::MAX, 0), None);
        assert_eq!(good::client(&[], 0, 0), None);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn wrong_array_length() {
        bad::wrong_length(&[0; 3]);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn out_of_integer_range() {
        bad::unchecked_narrow(128);
    }
}

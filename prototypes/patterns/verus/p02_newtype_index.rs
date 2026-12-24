// P02: Newtype range invariant -> array index.
// Sources: kernel/core/src/process/signal/sig_num.rs:11-40;
// kernel/core/src/process/signal/sig_disposition.rs:22-30,67-69.
// SigNum's private field is constrained to 1..=64 by every constructor.
// Subtracting the first signal number therefore produces an index in 0..64.
// Verification needs a persistent type invariant, including the panicking
// constant constructor, and validation of arbitrary client signal numbers.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;
    #[derive(Clone, Copy)]
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    struct SigNum(u8);

    #[cfg_attr(verus_keep_ghost, verus_verify)]
    impl TryFrom<u8> for SigNum {
        type Error = ();
        #[cfg_attr(verus_keep_ghost, verus_spec)]
        fn try_from(raw: u8) -> Result<Self, ()> {
            if !(1..=64).contains(&raw) {
                return Err(());
            }
            Ok(Self(raw))
        }
    }

    #[cfg(verus_keep_ghost)]
    verus! {
        impl vstd::std_specs::convert::TryFromSpecImpl<u8> for SigNum {
            open spec fn obeys_try_from_spec() -> bool { true }
            closed spec fn try_from_spec(raw: u8) -> Result<Self, ()> {
                if 1 <= raw <= 64 { Ok(SigNum(raw)) } else { Err(()) }
            }
        }
    }
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    impl SigNum {
        #[cfg_attr(verus_keep_ghost, verus_spec(r => requires 1 <= raw <= 64 ensures r.0 == raw))]
        const fn from_u8(raw: u8) -> Self {
            if raw < 1 || raw > 64 {
                panic!("invalid signal number");
            }
            Self(raw)
        }
    }

    #[cfg_attr(verus_keep_ghost, verus_spec(requires 1 <= num.0 <= 64))]
    fn get(map: &[u64; 64], num: SigNum) -> u64 {
        map[(num.0 - 1) as usize]
    }

    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(raw: u8, action: u64) -> Result<u64, ()> {
        let num = SigNum::try_from(raw)?;
        let mut map = [0; 64];
        map[(num.0 - 1) as usize] = action;
        let _ = get(&map, SigNum::from_u8(9));
        Ok(get(&map, num))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;
    // BAD: a one-based number is used directly as a zero-based index.
    #[cfg(any(test, bad_all, bad_wrong_base))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn wrong_base(raw: u8) -> Option<u64> {
        if !(1..=64).contains(&raw) {
            return None;
        }
        Some([0; 64][raw as usize])
    }

    // BAD: a constructor admits 65, violating the disposition array invariant.
    #[cfg(any(test, bad_all, bad_weakened_constructor))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn weakened_constructor(raw: u8) -> Option<u64> {
        if !(1..=65).contains(&raw) {
            return None;
        }
        Some([0; 64][(raw - 1) as usize])
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn all_signal_numbers() {
        for raw in 0..=u8::MAX {
            assert_eq!(
                good::client(raw, 42),
                if (1..=64).contains(&raw) {
                    Ok(42)
                } else {
                    Err(())
                }
            );
        }
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn one_based_index() {
        bad::wrong_base(64);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn invalid_newtype() {
        bad::weakened_constructor(65);
    }
}

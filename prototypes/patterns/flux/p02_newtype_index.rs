// P02: Newtype range invariant -> array index.
// Sources: kernel/core/src/process/signal/sig_num.rs:11-40;
// kernel/core/src/process/signal/sig_disposition.rs:22-30,67-69.
// SigNum's private field is constrained to 1..=64 by every constructor.
// Subtracting the first signal number therefore produces an index in 0..64.
// Verification needs a persistent type invariant, including the panicking
// constant constructor, and validation of arbitrary client signal numbers.
#![allow(dead_code, unused)]
#![crate_type = "lib"]

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    #[derive(Clone, Copy)]
    struct SigNum(#[flux::field(u8{v: 1 <= v && v <= 64})] u8);

    impl TryFrom<u8> for SigNum {
        type Error = ();
        fn try_from(raw: u8) -> Result<Self, ()> {
            if raw < 1 || raw > 64 {
                return Err(());
            }
            Ok(Self(raw))
        }
    }

    impl SigNum {
        #[flux::sig(fn(raw: u8{1 <= raw && raw <= 64}) -> Self)]
        #[flux::no_panic]
        const fn from_u8(raw: u8) -> Self {
            if raw < 1 || raw > 64 {
                panic!("invalid signal number");
            }
            Self(raw)
        }
    }

    fn get(map: &[u64; 64], num: SigNum) -> u64 {
        map[(num.0 - 1) as usize]
    }

    pub fn client(raw: u8, action: u64) -> Result<u64, ()> {
        let num = SigNum::try_from(raw)?;
        let mut map = [0; 64];
        map[(num.0 - 1) as usize] = action;
        let _ = get(&map, SigNum::from_u8(9));
        Ok(get(&map, num))
    }
}

#[cfg(not(flux_good))]
mod bad {
    // BAD: a one-based number is used directly as a zero-based index.
    #[cfg(any(not(flux_one_bad), flux_bad_wrong_base))]
    pub fn wrong_base(raw: u8) -> Option<u64> {
        if !(1..=64).contains(&raw) {
            return None;
        }
        Some([0; 64][raw as usize])
    }

    // BAD: a constructor admits 65, violating the disposition array invariant.
    #[cfg(any(not(flux_one_bad), flux_bad_weakened_constructor))]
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
    fn one_based_index() {
        bad::wrong_base(64);
    }
    #[test]
    #[should_panic]
    fn invalid_newtype() {
        bad::weakened_constructor(65);
    }
}

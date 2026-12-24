// P08: Init-once global and boot phase.
// Sources: kernel/core/src/device/misc/mod.rs:19-22;
// kernel/core/src/device/misc/hwrng.rs:38-43;
// kernel/core/src/time/clocks/system_wide.rs:280-289.
// Boot initializes MISC_MAJOR before constructing devices, and initializes the
// coarse clock before registering its callback. Once initialized, shared access
// cannot empty the cell. Verification needs a monotonic initialization fact and
// callback ordering; OnceLock models Once with non-panicking initializers here.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::sync::OnceLock;

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    static MAJOR: OnceLock<u32> = OnceLock::new();

    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn init() {
        MAJOR.get_or_init(|| 10);
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn device_id(minor: u32) -> u64 {
        ((*MAJOR.get().unwrap() as u64) << 32) | minor as u64
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(minor: u32) -> u64 {
        init();
        device_id(minor)
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn callback_client(seed: u64) -> u64 {
        let clock = OnceLock::new();
        clock.get_or_init(|| seed);
        let callback = || *clock.get().unwrap();
        callback()
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: a fresh cell is read before boot initializes it.
    #[cfg(any(test, bad_all, bad_before_boot))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn before_boot() -> u64 {
        let clock: OnceLock<u64> = OnceLock::new();
        *clock.get().unwrap()
    }
    // BAD: publishing/invoking the callback before initialization exposes None.
    #[cfg(any(test, bad_all, bad_early_callback))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn early_callback(seed: u64) -> u64 {
        let clock = OnceLock::new();
        let callback = || *clock.get().unwrap();
        let value = callback();
        clock.get_or_init(|| seed);
        value
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn boot_and_reentry() {
        assert_eq!(good::client(183), (10u64 << 32) | 183);
        assert_eq!(good::client(u32::MAX), (10u64 << 32) | u32::MAX as u64);
        assert_eq!(good::callback_client(u64::MAX), u64::MAX);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn missing_init() {
        bad::before_boot();
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn callback_order() {
        bad::early_callback(1);
    }
}

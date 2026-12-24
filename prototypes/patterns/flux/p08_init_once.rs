// P08: Init-once global and boot phase.
// Sources: kernel/core/src/device/misc/mod.rs:19-22;
// kernel/core/src/device/misc/hwrng.rs:38-43;
// kernel/core/src/time/clocks/system_wide.rs:280-289.
// Boot initializes MISC_MAJOR before constructing devices, and initializes the
// coarse clock before registering its callback. Once initialized, shared access
// cannot empty the cell. Verification needs a monotonic initialization fact and
// callback ordering; OnceLock models Once with non-panicking initializers here.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::sync::OnceLock;

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    static MAJOR: OnceLock<u32> = OnceLock::new();
    // ASSUMPTION: get_or_init calls the non-panicking constant initializer once,
    // never clears the value, and returns a stable reference. No reentrancy.
    #[flux::trusted]
    #[flux::no_panic]
    fn init() -> &'static u32 {
        MAJOR.get_or_init(|| 10)
    }
    fn device_id(major: &u32, minor: u32) -> u64 {
        ((*major as u64) << 32) | minor as u64
    }
    pub fn client(minor: u32) -> u64 {
        device_id(init(), minor)
    }
    // ASSUMPTION: same get_or_init contract for a fresh local cell, initializer
    // captures only a u64 and cannot panic or reenter the cell.
    #[flux::trusted]
    #[flux::no_panic]
    fn init_clock(clock: &OnceLock<u64>, seed: u64) -> &u64 {
        clock.get_or_init(|| seed)
    }
    pub fn callback_client(seed: u64) -> u64 {
        let clock = OnceLock::new();
        let initialized = init_clock(&clock, seed);
        let callback = || *initialized;
        callback()
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: a fresh cell is read before boot initializes it.
    #[cfg(any(not(flux_one_bad), flux_bad_before_boot))]
    pub fn before_boot() -> u64 {
        let clock: OnceLock<u64> = OnceLock::new();
        *clock.get().unwrap()
    }
    // BAD: publishing/invoking the callback before initialization exposes None.
    #[cfg(any(not(flux_one_bad), flux_bad_early_callback))]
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
    fn boot_and_reentry() {
        assert_eq!(good::client(183), (10u64 << 32) | 183);
        assert_eq!(good::client(u32::MAX), (10u64 << 32) | u32::MAX as u64);
        assert_eq!(good::callback_client(u64::MAX), u64::MAX);
    }
    #[test]
    #[should_panic]
    fn missing_init() {
        bad::before_boot();
    }
    #[test]
    #[should_panic]
    fn callback_order() {
        bad::early_callback(1);
    }
}

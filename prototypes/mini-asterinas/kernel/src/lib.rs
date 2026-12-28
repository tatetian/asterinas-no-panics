// SPDX-License-Identifier: MPL-2.0
//! A small safe-Rust Linux ABI kernel built on OSTD.
#![no_std]
#![deny(unsafe_code)]
extern crate alloc;

mod abi;

mod error;

mod fs;

mod futex;

mod prelude;

mod process;

mod sched;

mod signal;

mod syscall;

mod time;

mod vm;

mod wait;

/// Hints for the verifier: the shapes of invariants that it does not guess by itself.
/// "A counter stays within a small array" (2, 3, 6), "the list has its three fixed entries",
/// "a field number of the archive header is at most 12", "a time stamp of `statx` lies at
/// offset 112 at most", and "a name of `uname` has at most 64 bytes". A function names the
/// hints that it needs. They add no assumption; an invariant built from them is still checked.
#[cfg_attr(flux, flux::defs {
    local qualifier AtMost2(x: int) { x <= 2 }
    local qualifier AtMost3(x: int) { x <= 3 }
    local qualifier AtLeast3(x: int) { x >= 3 }
    local qualifier AtMost12(x: int) { x <= 12 }
    local qualifier AtMost112(x: int) { x <= 112 }
    local qualifier AtMost6(x: int) { x <= 6 }
    local qualifier ShortText(s: str) { str_len(s) <= 64 }
})]
mod hints {}

use prelude::*;

/// The entry point that OSTD calls.
///
/// Not verified: the macro adds an assertion that the boot context, which is not a task, is still
/// not a task after `start` returns, and the verifier has no model of the current task.
#[cfg(not(flux))]
#[ostd::main]
fn main() {
    start();
}

fn start() {
    ostd::log::set_max_level(ostd::log::LevelFilter::Warning);
    println!("MiniAsterinas: booting");
    sched::init();
    process::init();
    let boot = ostd::task::TaskOptions::new(|| {
        if let Err(error) = boot() {
            fail(error);
        }
    })
    .spawn();
    if let Err(error) = boot {
        fail(error.into());
    }
}

/// Starts the workers, unpacks the file system and runs the first program.
fn boot() -> Result<()> {
    sched::start_idle()?;
    time::init()?;
    fs::init()?;
    process::boot()
}

fn fail(error: Error) -> ! {
    println!("MiniAsterinas: boot failed: {:?}", error);
    ostd::power::poweroff(ostd::power::ExitCode::Failure)
}

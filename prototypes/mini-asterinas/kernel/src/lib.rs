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
    println!("MiniAsterinas: boot failed: error {}", error.0 as i32);
    ostd::power::poweroff(ostd::power::ExitCode::Failure)
}

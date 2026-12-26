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

#[ostd::main]
fn main() {
    ostd::log::set_max_level(ostd::log::LevelFilter::Warning);
    println!("MiniAsterinas: booting");
    sched::init();
    process::init();
    ostd::task::TaskOptions::new(|| {
        sched::start_idle();
        time::init();
        if let Err(error) = fs::init().and_then(|_| process::boot()) {
            println!("MiniAsterinas: boot failed: {:?}", error);
            ostd::power::poweroff(ostd::power::ExitCode::Failure);
        }
    })
    .spawn()
    .expect("cannot create boot task");
}

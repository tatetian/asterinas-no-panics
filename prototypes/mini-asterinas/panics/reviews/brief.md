# Task: find every way to make this kernel panic

You are a senior Rust kernel engineer. `kernel/src` is MiniAsterinas, a small Linux-compatible kernel in
safe Rust on OSTD (`asterinas/ostd`). In a release build a panic stops the whole machine. Find every panic that can
happen. This is a review: **do not change any file** except your report. Do not read `panics/`, `NOTES-phase1.md`, or anything outside this directory other than
the Rust library sources and the crates the kernel uses.

Assumptions: no undefined behaviour, a correct compiler, no stack overflow, abundant memory (a failed allocation of a reasonable size does not count, but
an allocation whose *size* an attacker chooses, such as `Vec::with_capacity(user_value)` with a capacity overflow, does).
Release build: integer overflow wraps silently, and the wrapped value may cause a panic later. `debug_assert!` is off.

Go through **every line** of `kernel/src`, file by file. For each function ask how it can reach a panic:

1. compiler checks: indexing, division or remainder by zero, `MIN / -1`;
2. explicit: `unwrap`, `expect`, `assert!`, `unreachable!`, `panic!`;
3. library calls with a panicking path: slicing `a[x..y]`, `copy_from_slice` with different lengths, `split_at`, `Vec::remove/drain/insert/swap_remove`,
   `BTreeMap::range` with an inverted range (or equal excluded bounds), string slicing off a character boundary, `Duration`/`Instant` arithmetic,
   capacity overflow, `RefCell`, `chunks(0)`, `step_by(0)`, `clamp(min > max)`, shifts and `pow` in library code, `Iterator::sum` is fine in release;
4. OSTD calls with a panicking path. Read OSTD's source for each call the kernel makes: `VmSpace::cursor_mut`, `map`, `unmap`,
   `VmReader`/`VmWriter` `skip`/`limit`, `Task::current().unwrap()`, `TaskOptions`, frame and segment allocation, timers, waiters;
5. **sleeping in atomic mode**: `Mutex::lock`, `RwMutex`, `WaitQueue::wait_until`, `Task::yield_now` or anything that may sleep, called while a spin lock or a preemption
   or interrupt guard is held, or from an interrupt handler or timer callback (OSTD's `might_sleep` panics). Include **destructors**: which values
   are dropped while a spin lock is held or in interrupt context, and do their destructors take a mutex?
6. destructors that can panic, and panics while a lock is held;
7. counters that can underflow or overflow and are used as sizes later; invariants between data structures that are updated in several steps with the lock released in between;
8. races: two threads of a process, a process being killed while another inspects it, file-table changes during a blocking call, `execve` in a multi-threaded process.

User space is hostile: every register, every user buffer (which another thread may change while the kernel reads it twice), every ELF file is attacker-controlled.
Also list the panics that need a malformed initramfs or command line, marked as such.

For each finding write a record. Be exact and do not pad the list; a site that cannot panic is not a finding. Check each one by reading
the code it depends on. Where a user program can trigger it, write the program: a short, self-contained C `main` that uses raw system calls
or libc and is linked statically. You may build and boot the kernel (commands below) and test programs in a scratch directory
outside the source tree; software emulation only, no KVM.

```
export PATH=$PWD/.osdk/bin:/nix/store/45vw46wrjpz3nnq4vcr2am24caydwls0-qemu-10.2.1/bin:$PATH
export VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true
qemu-system-x86_64 -machine q35,kernel-irqchip=split -cpu max -accel tcg -m 2G -smp 1 -nic none -display none -monitor none \
  -serial file:LOG -no-reboot -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
  -kernel target/osdk/mini-asterinas/mini-asterinas-osdk-bin.elf -initrd YOUR.cpio -append "init=/init"
```

Write the report to the path given at the end of this brief, as a JSON array of objects:
`{"title", "file", "line", "function", "sink" (S1 compiler check | S2 explicit | S3 library | S4 OSTD | S6 destructor), "cause", "trigger" (steps),
"class": "user" | "race" | "boot-input" | "latent", "confidence": "demonstrated" | "certain" | "likely" | "unsure", "repro": C source or null, "suggested_fix"}`.
`latent` means: cannot happen with the present callers, but nothing in the function prevents it.
Then add a second file next to it, `<report>.coverage.txt`, listing every function of `kernel/src` with one word: `clean` or the title of its finding.

Write the report to `/root/no-panic-tools/mini-review1/report.json`. Suggested order: start from the system-call entry points and follow the data.

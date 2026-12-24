# What “unwind and continue” would recover from

This is a read-only source review of `/root/no-panic-tools/aster-pu`; no build, kernel execution, or fault injection was performed. Paths below are relative to that tree unless an external-source prefix is given. “Inference” identifies a conclusion about execution rather than a statement directly implemented in the cited source. Conditional examples identify an interruption point, not a demonstrated way to trigger it from valid state.

External source prefixes, used to keep checkable `path:line` citations readable:

- `UNW/` = `/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/unwinding-0.2.11/` (the locked version: `Cargo.lock:2101`).
- `RUST/` = `/root/.rustup/toolchains/nightly-2026-11-16-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/`.
- `RUSTC/` = `/root/.rustup/toolchains/nightly-2026-11-16-x86_64-unknown-linux-gnu/lib/rustlib/rustc-src/rust/compiler/` (matches `rust-toolchain.toml:7`).
- `SPIN/` = `/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/spin-0.9.9/` (the locked version: `Cargo.lock:1817`).

**Assessment:** enabling the branch would permit some panics to end the executing task instead of powering off. It would not implement normal POSIX termination for panicking user tasks, recover through non-unwinding trap entry functions, or repair interrupted shared-state updates. Kernel-thread termination and several resource guards do provide useful recovery mechanisms. These conclusions follow from the two wrappers, the trap ABI, and the guard implementations discussed below (`kernel/core/src/thread/task.rs:127`, `kernel/core/src/thread/kernel_thread.rs:101`, `ostd/src/arch/x86/trap/mod.rs:155`, `ostd/src/sync/spin.rs:164`, `kernel/core/src/vm/page_cache/cache_page.rs:436`).

## 1. Catch boundaries and what happens afterward

### The catch itself

There are **two production call sites** of `catch_panics_as_oops`: the user-task closure and the kernel-thread closure. The helper contains the actual `panic::catch_unwind`; OSTD re-exports the `unwinding` crate implementation, which uses the compiler's catch intrinsic. There is no per-syscall, per-interrupt, per-work-item, or per-timer catch in the dispatch paths examined below (`kernel/core/src/thread/task.rs:130`, `kernel/core/src/thread/kernel_thread.rs:102`, `kernel/core/src/thread/oops.rs:48`, `ostd/src/panic.rs:77`, `UNW/src/panicking.rs:42`).

The caught payload must downcast to `OopsInfo`, or the helper itself panics. It then logs, increments a global counter, and returns `Err(*info)`. Both callers discard the result. Because `fetch_add` returns the previous count, the first 10,000 caught oopses pass this check; the **10,001st** aborts, assuming the counter starts at zero and counting completes. This counting/logging code is **after** the catch intrinsic and is not protected by that same catch (`kernel/core/src/thread/oops.rs:50-74`; inference for the off-by-one and catch scope).

### User tasks: execution stops, but POSIX exit is not performed

The catch encompasses the whole `user_task_entry`, including initial task/thread lookups, first-process startup, user execution, syscall dispatch, user-exception handling, and signal processing. After it returns, the task closure does nothing else. Its TODO says the entire process should be killed; the implementation does not call even `Thread::exit`, let alone `do_exit` or `do_exit_group` (`kernel/core/src/thread/task.rs:32-130`).

Returning reaches OSTD's `kernel_task_entry`, which invokes `scheduler::exit_current()`. That removes the executing task from its scheduler run queue and switches away. It is **scheduler termination**, not POSIX termination. The previous-task processor reference is later released by the next task's `after_switching_to`; this does not remove other owners, notably `Process::TaskSet`'s `Vec<Arc<Task>>` (`ostd/src/task/mod.rs:201-223`, `ostd/src/task/scheduler/mod.rs:525-545`, `ostd/src/task/processor.rs:123-150`, `kernel/core/src/process/task_set.rs:13-18`).

The normal path does substantially more:

| Normal exit action | Where it actually happens, and what the catch omits |
|---|---|
| Thread/process exit status; group killing; exited flag; task-set removal | `exit_internal` sets statuses, optionally signals other threads, calls `current_thread.exit()`, and calls `tasks.remove_exited` (`kernel/core/src/process/posix_thread/exit.rs:63-88`). None is called by the user catch wrapper (`kernel/core/src/thread/task.rs:127-131`). |
| Ptrace and thread wait notifications | Exit ptrace event, tracee cleanup, and tracer wake occur in normal exit (`kernel/core/src/process/posix_thread/exit.rs:53-55`, `kernel/core/src/process/posix_thread/exit.rs:91-99`). Task-set removal also wakes an execve waiter (`kernel/core/src/process/task_set.rs:56-74`). |
| `clear_child_tid`, robust futex owner death and wakeup | Normal exit calls both helpers (`kernel/core/src/process/posix_thread/exit.rs:101-103`); their implementations clear/wake the TID futex and walk the robust list (`kernel/core/src/process/posix_thread/exit.rs:146-179`). |
| Files, filesystem context, namespaces, thread-local address-space ownership | Explicit `take`/drop operations in `exit_internal`, not a catch epilogue (`kernel/core/src/process/posix_thread/exit.rs:111-120`). |
| Last-thread process cleanup | Normal exit calls `exit_process` only after task-set accounting says this is the last thread (`kernel/core/src/process/posix_thread/exit.rs:122-124`). That releases process VMAR ownership, reparents children, makes a zombie, notifies pidfd, sends the configured child-death signal, wakes the parent, and moves cgroup membership (`kernel/core/src/process/exit.rs:18-45`, `kernel/core/src/process/exit.rs:178-186`). |
| `vfork` completion | Process exit clears the child flag; parent wake accompanies child death (`kernel/core/src/process/exit.rs:19`, `kernel/core/src/process/exit.rs:186`). Successful exec also resets it (`kernel/core/src/process/execve.rs:224-225`, `kernel/core/src/process/execve.rs:354-361`). The parent explicitly waits for the flag to clear (`kernel/core/src/process/clone.rs:342-357`). |

**Inference — user-visible outcome:** if an otherwise-live user task panics before normal exit, its current syscall does not return an errno or success value and the task stops executing. No oops-specific signal or exit status is synthesized. Other process threads are not automatically killed. A waiting parent need not see a zombie or receive the exit notification; a TID-futex joiner, robust-futex waiter, or `vfork` parent can remain waiting. The task set can retain task-local memory and POSIX resources because the omitted exit path normally removes/releases them. A panic *during* exit may leave a partly completed subset instead; it is not accurate to say every caught panic leaks every resource (`kernel/core/src/thread/task.rs:71-130`, `kernel/core/src/process/posix_thread/exit.rs:63-124`, `kernel/core/src/process/task_set.rs:13`, `kernel/core/src/process/wait.rs:301-317`, `kernel/core/src/process/clone.rs:354-357`).

**Inference — signal state:** the retained `PosixThread` also owns its signal queue, mask, and optional signalled waker; the catch does not explicitly clear them or process further pending signals. This differs from delivering a terminating signal and running the normal exit machinery (`kernel/core/src/process/posix_thread/mod.rs:72-79`, `kernel/core/src/thread/task.rs:104-130`).

Dropping a `Process` is not an alternate full exit implementation: its explicit destructor only notifies pidfd hangup. Ordinary field destruction, when ownership actually ends, is different from executing the exit protocol above (`kernel/core/src/process/process/mod.rs:159-162`; inference).

### Kernel threads: a real, but narrow, thread-termination path

After either success or caught panic, the kernel-thread wrapper calls `current_thread!().exit()`. That stores `is_exited = true`; a `Thread::join()` loop can then finish. The closure returns to the same OSTD task-entry/scheduler-exit sequence. There is no POSIX status or parent protocol for these threads, and no worker restart in this wrapper (`kernel/core/src/thread/kernel_thread.rs:99-120`, `kernel/core/src/thread/mod.rs:138-139`, `kernel/core/src/thread/mod.rs:159-167`, `ostd/src/task/mod.rs:215-223`).

**Inference:** this is a satisfactory outcome for a disposable kernel thread whose stack owns all its unfinished work and whose destructors successfully release it. It is not sufficient for every service thread: a work-queue worker, for example, has a separate worker-state protocol that a panic bypasses (§4). Failure in `current_thread!().exit()` or in scheduler exit is outside the just-finished catch (`kernel/core/src/thread/kernel_thread.rs:102-104`, `kernel/core/src/thread/work_queue/worker.rs:81-103`).

## 2. Code without a usable catch beneath it

### Classification rule and ABI distinction

Here **“caught” means control can reach the catch**, not that the system is consistent afterward. “Abort” means the source directs execution toward termination; logging or power-off can itself fail (§5). For ordinary Rust panics, reaching a non-unwinding ABI boundary is supposed to terminate, not silently cross it. The pinned compiler rewrites escaping unwinds to `UnwindTerminate(Abi)`, which selects `panic_cannot_unwind`; the kernel respects `can_unwind = false` (`RUSTC/rustc_mir_transform/src/abort_unwinding_calls.rs:78-83`, `RUSTC/rustc_mir_transform/src/abort_unwinding_calls.rs:124-134`, `RUSTC/rustc_middle/src/mir/terminator.rs:162-165`, `RUST/library/core/src/panicking.rs:346-350`, `kernel/core/src/thread/oops.rs:80-90`, `kernel/core/src/thread/oops.rs:117-123`). This agrees with the [Rust Reference's ABI/unwinding table](https://doc.rust-lang.org/reference/items/functions.html#unwinding).

`#[unsafe(no_mangle)]` alone is **not** a non-unwinding ABI. The generated main and panic entry points are explicitly `extern "Rust"`; the task trampoline is explicitly `extern "C"`; x86 kernel traps are `extern "sysv64"` without an unwind suffix (`ostd/libs/ostd-macros/src/lib.rs:85-86`, `ostd/libs/ostd-macros/src/lib.rs:315-317`, `ostd/src/task/mod.rs:200-201`, `ostd/src/arch/x86/trap/mod.rs:154-155`).

| Execution region and code path | Outcome under the proposal |
|---|---|
| **BSP early boot and bootstrap:** architecture boot → `start_kernel` → `ostd::init` → `__ostd_main` → component/bootstrap initialization | **Fatal path intended; earliest reporting may itself fail (§5).** No task/thread catch is installed here, and `Task::current` returns `None` in bootstrap. The handler's recovery branch requires `Thread::current() = Some`. OSTD initialization and bootstrap component initialization precede the idle-thread spawn (`ostd/src/boot/mod.rs:183-195`, `ostd/src/task/mod.rs:84-91`, `kernel/core/src/thread/mod.rs:113-118`, `kernel/core/src/init.rs:23-39`, `kernel/core/src/thread/oops.rs:80-94`). |
| **AP initialization:** assembly entry → `extern "C" ap_early_entry` → per-CPU setup → registered `ap_init` | **Abort** before its new idle thread is executing: no current caught thread, and a C ABI entry in any event. The late entry and `yield_now` are called directly (`ostd/src/boot/smp.rs:137-184`, `kernel/core/src/init.rs:69-77`). |
| **Late init in a thread:** first non-idle kernel thread and first-user-process startup | **Caught, conditionally.** `first_kthread` is spawned using `ThreadOptions`, while process startup runs inside `user_task_entry`. Recovery does not finish initialization: e.g. a failure before publishing `INIT_PROCESS` leaves the BSP idle loop waiting for it (inference; `kernel/core/src/init.rs:101-113`, `kernel/core/src/init.rs:143-160`, `kernel/core/src/thread/task.rs:66-69`). |
| **Idle loops and halt/yield calls** | **Not categorically outside a catch.** Both idle loops are `ThreadOptions` threads. An ordinary Rust panic in their bodies is caught and terminates the idle thread, subject to §3/§5. This includes the deliberate panic when init exits. Losing the idle thread is not a repaired idle service: the code explicitly relies on the idle task remaining runnable (inference; `kernel/core/src/init.rs:36-39`, `kernel/core/src/init.rs:73-77`, `kernel/core/src/init.rs:84-91`, `kernel/core/src/init.rs:115-135`, `kernel/core/src/sched/sched_class/mod.rs:424-426`). |
| **Task startup and final scheduler exit** | **Abort on an escaping panic.** `after_switching_to`, current-task/function extraction, and `exit_current` are outside the task closure's catch, inside the C ABI `kernel_task_entry` (`ostd/src/task/mod.rs:201-223`). The assembly wrapper marks the end of the call stack (`ostd/src/arch/x86/task/switch.S:39-46`). |
| **Ordinary synchronous scheduler calls, wakeups, yielding** | **Context-dependent.** Rust scheduler functions called by a caught thread can unwind to that thread's wrapper; bootstrap/task-entry/final-exit invocations cannot. `reschedule` invokes injected run-queue methods and then `switch_to_task`; no scheduler-local catch repairs partial run-queue changes (`ostd/src/task/scheduler/mod.rs:488-506`, `ostd/src/task/scheduler/mod.rs:567-600`, `kernel/core/src/sched/sched_class/mod.rs:255-258`). |
| **Context switch itself** | **Not a cross-task recovery boundary.** x86 `context_switch`/`first_context_switch` are declared `extern "C"` and implemented in assembly by changing stack/register state; the switch bodies have no CFI of their own. They contain no Rust `panic!`. Rust pre/post-switch code can be caught only on the currently executing Rust stack when a catch exists; a returned assembly call is not a permanently intervening frame. An unwind through the stack-switch assembly is unsupported, not evidence of defined recovery; a hardware fault there enters the kernel-trap route. The raw current/previous pointers and forgotten IRQ guard make this a particularly sensitive region (§4) (`ostd/src/arch/x86/task/mod.rs:63-66`, `ostd/src/arch/x86/task/switch.S:8-35`, `ostd/src/task/processor.rs:40-90`; inference). |
| **IRQ top half interrupting kernel execution:** hardware → kernel trap assembly → trap handler → IRQ dispatch | **Abort on escaping panic**, even if the interrupted thread has a catch lower on its stack. x86 assembly calls `extern "sysv64" trap_handler`, which calls `call_irq_callback_functions`; top-half dispatch calls callbacks, then acknowledges the interrupt. An IRQ does not get an independent worker catch (`ostd/src/arch/x86/trap/trap.S:104-154`, `ostd/src/arch/x86/trap/mod.rs:155`, `ostd/src/arch/x86/trap/mod.rs:199-203`, `ostd/src/irq/mod.rs:89-100`, `ostd/src/irq/top_half.rs:196-201`). |
| **IRQ received while in user mode, x86** | **Can be caught, but leaves interrupt bookkeeping unfinished.** `RawUserContext::run` returns first, then Rust `UserContext::execute` calls IRQ dispatch. Thus it need not unwind through the kernel-mode trap handler. The enclosing IRQ guard is droppable, but `InterruptLevel::enter` increments a CPU-local level, calls the callback, and decrements only on normal return. A top-half panic also skips `ack()`. Inference: the catch can be reached while leaving a false interrupt level and possibly an unacknowledged interrupt; later `CurrentTask::local_data` asserts task context (`ostd/src/arch/x86/cpu/context/mod.rs:368-405`, `ostd/src/irq/level.rs:83-96`, `ostd/src/irq/top_half.rs:199-201`, `ostd/src/task/mod.rs:300`). |
| **Softirq bottom halves** | **Same invocation-dependent distinction.** IRQ dispatch performs top then bottom halves; bottom-half L1 invokes the registered softirq handler, L2 the nested-handler callback. Kernel-interrupted calls are behind the trap ABI; user-return dispatch can reach the thread catch but has the bookkeeping problem above. There is no separate catch in bottom-half dispatch (`ostd/src/irq/mod.rs:94-98`, `ostd/src/irq/bottom_half.rs:42-79`, `kernel/core/comps/softirq/src/lib.rs:150-151`, `kernel/core/comps/softirq/src/lib.rs:172-179`). |
| **Softirq daemon, and softirq execution on guard drop** | **Daemon: caught and daemon terminates. Guard drop: first panic can be caught; a panic escaping a destructor already running as cleanup aborts (§3).** Daemons are `ThreadOptions` threads, and `run_callbacks` is invoked directly. `DisableLocalBottomHalfGuard::drop` itself runs pending softirqs before decrementing its CPU-local disable count (`kernel/core/src/thread/softirqd.rs:5-10`, `kernel/core/comps/softirq/src/lib.rs:239-283`, `kernel/core/comps/softirq/src/lock.rs:38-58`). |
| **Taskless jobs** | **Inherit the softirq invocation's outcome.** They have no task of their own and no local catch: the softirq handler sets `is_running`, invokes the callback, then clears it. A caught unwind skips that clear (inference; `kernel/core/comps/softirq/src/taskless.rs:143-187`). |
| **Work queues** | **Caught at the worker-thread level**, not at each item. `Worker::new` uses `ThreadOptions`; the worker loop directly invokes `call_work_func`. An item panic loses the worker's remaining loop/exit protocol (§4), even though the enclosing kernel thread sets its exited flag (`kernel/core/src/thread/work_queue/worker.rs:47-62`, `kernel/core/src/thread/work_queue/worker.rs:87-103`, `kernel/core/src/thread/work_queue/work_item.rs:63-64`). |
| **Hardware timer callbacks, scheduler tick hooks** | **Inherit the IRQ distinction.** Timer callbacks run directly under an IRQ guard and a `RefCell` borrow. The scheduler tick is one such callback. Therefore a kernel-mode timer interruption cannot escape the trap ABI; an IRQ dispatched after returning from user mode can reach a catch with the previously described residual state (`ostd/src/timer/mod.rs:50-61`, `ostd/src/task/scheduler/mod.rs:112-120`). |
| **Higher-level timers** | **Inherit softirq/daemon/guard-drop context.** Hardware time raises the timer softirq; its callback list invokes clock managers, which directly invoke timer callbacks without a catch. These are not independent protected timer tasks (`kernel/core/src/time/softirq.rs:11-16`, `kernel/core/src/time/softirq.rs:47-52`, `kernel/core/src/time/clocks/system_wide.rs:233-236`, `kernel/core/src/time/core/timer.rs:249-250`, `kernel/core/src/time/core/timer.rs:288`). |
| **Kernel-mode exceptions and page faults, including faults during user-memory access** | **Abort if fault handling panics.** The kernel trap handler calls `handle_user_page_fault` for page faults and explicitly panics for other unsupported kernel exceptions. The page-fault module calls the injected Rust handler through this same trap boundary. A normal `Err` may instead use the exception table and resume a fallible copy; that is existing non-panic recovery, not oops recovery (`ostd/src/arch/x86/trap/mod.rs:186-196`, `ostd/src/mm/fault/mod.rs:58-81`, `kernel/core/src/thread/exception.rs:70-89`). |
| **User exceptions and syscall implementations** | **Ordinary Rust panics can be caught.** User exceptions/syscalls return to the user-task loop, which calls `handle_exception`/`handle_syscall`. Merely having entered via assembly earlier does not make the subsequent Rust dispatch non-unwinding. A nested *kernel* fault or IRQ during the syscall still follows the non-unwinding trap route. Caught user-task panics have the incomplete termination behavior of §1 (`ostd/src/arch/x86/cpu/context/mod.rs:383-405`, `kernel/core/src/thread/task.rs:73-105`). |
| **Injected pre/post-schedule hooks** | **Context-dependent, not separately protected.** These Rust function hooks run in `before_switching_to`/`after_switching_to`. A resumed task may have its own catch; first entry runs `after_switching_to` before its catch; final exit has already left the catch. The actual post-hook unwraps current task/statistics and borrows thread-local VMAR (`ostd/src/task/processor.rs:93-99`, `ostd/src/task/processor.rs:118-150`, `ostd/src/task/mod.rs:201-215`, `kernel/core/src/thread/mod.rs:32-68`). |
| **Injected logger, RCU and other callbacks** | **Inherit their caller; injection alone supplies no catch.** Logger dispatch directly calls `logger.log`. RCU grace-period completion directly calls collected callbacks; switching invokes grace-period completion before the context switch. Catch-result logging is outside the catch it reports. Thus these can be caught during ordinary task work, abort at an ABI/cleanup boundary, or fail before recovery can complete (`ostd/src/log/logger.rs:35-45`, `ostd/src/sync/rcu/monitor.rs:67-70`, `ostd/src/task/processor.rs:41-44`, `kernel/core/src/thread/oops.rs:48-55`). |

The other implemented kernel-trap entry functions are also explicitly non-unwinding C ABI functions: RISC-V `ostd/src/arch/riscv/trap/mod.rs:42`, LoongArch `ostd/src/arch/loongarch/trap/mod.rs:47`, ARM `ostd/src/arch/arm/trap/mod.rs:37`. The detailed user-return and assembly analysis above is for x86; it is not a claim to have verified every architecture's unwind metadata.

There is also a genuine **undefined-behavior category**, distinct from the ordinary trap-boundary abort: Rust forbids unwinding out of `GlobalAlloc`. OSTD's `AllocDispatch` invokes the supplied allocator and explicitly has a TODO about restricting unwinds from it. Inference: allowing a panic there to unwind through the global-allocation operation is not supported recovery even if a thread catch exists (`ostd/src/mm/heap/mod.rs:98-108`, `RUST/library/core/src/alloc/global.rs:158`). Missing assembly unwind information is not, by itself, proof of UB: this unwinder can fail its frame search and return an end-of-stack error (§5).

## 3. A second panic during unwinding, and destructor inventory

### Compiler, runtime, and handler together

1. rustc's cleanup-drop construction gives a destructor's escaping unwind `UnwindAction::Terminate(InCleanup)`. The reason maps to the `PanicInCleanup` language item. Thus a second panic **escaping the destructor being run by cleanup** does not simply become another successful return from the outer catch (`RUSTC/rustc_mir_build/src/builder/scope.rs:418-430`, `RUSTC/rustc_middle/src/mir/terminator.rs:162-165`).
2. `panic_in_cleanup` calls `panic_nounwind_nobacktrace`; this reaches `panic_nounwind_fmt`, which constructs `PanicInfo` with `can_unwind = false`. The parallel ABI case calls `panic_cannot_unwind` → `panic_nounwind` → the same non-unwinding handler path (`RUST/library/core/src/panicking.rs:95-122`, `RUST/library/core/src/panicking.rs:224-233`, `RUST/library/core/src/panicking.rs:346-366`).
3. Asterinas tests `info.can_unwind()`. For these non-unwinding panics it skips `begin_panic`, logs “Uncaught panic” and “Backtrace is disabled,” and calls `panic::abort()` → poweroff with failure. Inference: provided the reporting/termination path works, the outcome is system termination, not another counted oops (`kernel/core/src/thread/oops.rs:80-90`, `kernel/core/src/thread/oops.rs:94-123`, `ostd/src/panic.rs:39-43`).
4. This does **not** depend on the `unwinding` crate's optional panic-handler recursion counter. The workspace disables default features and selects `hide-trace`, `panic`, `personality`, `unwinder`, plus architecture-specific FDE finders; it does not select `panic-handler`. That optional module owns `PANIC_COUNT`, but is gated out. The active `begin_panic` allocates an exception and raises it, and the active catch uses the compiler intrinsic (`Cargo.toml:287`, `ostd/Cargo.toml:52-72`, `UNW/src/panic.rs:6-8`, `UNW/src/panic.rs:38-43`, `UNW/src/panic.rs:62-87`, `UNW/src/panicking.rs:12-25`, `UNW/src/panicking.rs:42`, `UNW/src/panic_handler.rs:10-11`, `UNW/src/panic_handler.rs:76-88`).

**Inference:** a destructor panic during ordinary scope exit can be the *first* catchable panic. A destructor could also internally catch its own nested panic, so the precise fatal condition is an unwind escaping a cleanup destructor. The listed destructor bodies do not install such catches. Conversely, recursion while *formatting the first panic*, before cleanup unwinding starts, is not automatically covered by cleanup's double-panic rule; the custom handler has no recursion counter (§5) (`kernel/core/src/thread/oops.rs:77-123`, `RUSTC/rustc_mir_build/src/builder/scope.rs:425`, `UNW/src/panicking.rs:42`).

### Count, scope, and ten especially relevant destructors

A textual sweep found **111 explicit `impl Drop` blocks** in Rust files under `kernel/` and `ostd/`, including libraries, architecture alternatives, and test-only code. This is a source-site inventory, not a count in any one compiled kernel. The tables below identify **44 review sites containing panic-capable operations or traced callees: 24 direct-body candidates and 20 additional indirect candidates**. There is also **one separate abort-on-drop guard**, `PanicGuard`. This is a conservative, reproducible lower bound for indirect behavior, **not** an exhaustive whole-program count of reachable destructor panics. The direct-body and indirect tables provide the individual `path:line` evidence; the full explicit-Drop inventory is included at the end of this section.

“Candidate” matters: an `unwrap` on a maintained invariant may never fail in correct execution; debug assertions and integer overflow checks depend on build options. For example, `RssDelta` iterates exactly the two defined RSS variants, so its conversion unwrap is not evidence of an independently reachable fault (`kernel/core/src/vm/vmar/vmar_impls/mod.rs:133-139`, `kernel/core/src/vm/vmar/vmar_impls/mod.rs:163-169`). Ordinary OOM is an abort here, so mere allocation is not counted as a catchable panic (`ostd/src/mm/heap/mod.rs:88-90`).

The ten most relevant to this proposal are:

| Destructor | Operation and relevance |
|---|---|
| `DisableLocalBottomHalfGuard` | Runs `process_all_pending` before decrementing the softirq-disable count. Arbitrary pending callbacks can panic during cleanup; on first-panic scope exit the counter can remain elevated (`kernel/core/comps/softirq/src/lock.rs:38-58`, `kernel/core/comps/softirq/src/lib.rs:219-225`). |
| `VmarHandle` | Decrements ownership, asserts nonzero old count, and on the last handle clears mappings. Clearing takes locks and unwraps a page-table cursor; this is directly relevant to unwinding address-space owners (`kernel/core/src/vm/vmar/handle.rs:23-25`, `kernel/core/src/vm/vmar/vmar_impls/mod.rs:112-118`, `kernel/core/src/vm/vmar/vmar_impls/unmap.rs:17-34`). |
| `InodeHandle` | Unlocks flock via a sleeping `Mutex`; debug builds check atomic mode on acquisition, and contention can enter scheduling in any build (`kernel/core/src/fs/file/inode_handle.rs:649-651`, `kernel/core/src/fs/file/flock.rs:164-166`, `ostd/src/sync/mutex.rs:40-46`, `ostd/src/task/atomic_mode.rs:38-45`). |
| `FileTable` | Releases each file's range locks through a sleeping `RwMutex`; also iterates via a descriptor-conversion unwrap. Dropping files is not necessarily a trivial nonblocking cleanup (`kernel/core/src/fs/file/file_table.rs:273-286`, `kernel/core/src/fs/file/inode_handle.rs:262-269`, `kernel/core/src/fs/vfs/range_lock/mod.rs:436-438`). |
| `StreamSocket` | May actively poll the interface and wait for a TCP close with nonzero linger. Waiting during atomic-mode cleanup can itself panic; normal task-context waiting is not inherently forbidden merely because unwinding is in progress (`kernel/core/src/net/socket/ip/stream/mod.rs:981-998`, `kernel/core/src/net/socket/ip/stream/connected.rs:219-248`, `ostd/src/task/atomic_mode.rs:38-45`; inference). |
| `Tx` (mlsdisk) | Explicitly asserts that the transaction is not ongoing: the contract requires explicit commit or abort. Inference: unwinding across an ongoing transaction, without arranging its state first, encounters another panic (`kernel/core/comps/mlsdisk/src/tx/mod.rs:239-244`). |
| `RcuDrop<T>` | Takes its `ManuallyDrop` value, unwraps the global monitor, and schedules deferred destruction. Initialization and callback-registration machinery are required even during unwinding (`ostd/src/sync/rcu/mod.rs:513-520`, `ostd/src/sync/rcu/monitor.rs:73-87`). |
| `Frame<M>` | Debug-asserts the decremented reference count; last-reference destruction invokes arbitrary metadata `on_drop` and destructor code before marking the slot unused and freeing the frame (`ostd/src/mm/frame/mod.rs:259-272`, `ostd/src/mm/frame/meta.rs:392-401`, `ostd/src/mm/frame/meta.rs:433-437`). |
| `KVirtArea` | Unwraps the global kernel page table and cursor, removes mappings, drops fragments, and frees the area under an IRQ guard (`ostd/src/mm/kspace/kvirt_area.rs:205-225`). |
| `CapabilityMsixData` | Performs MMIO writes/readbacks with `unwrap`, disables MSI-X, clears IRQ handles, and only then releases its acquisition flag. A hardware-access error during destruction can therefore produce a second panic (`kernel/core/comps/pci/src/capability/msix.rs:224-248`; inference). |

### Direct-body inventory: 24 sites

These are operations visibly present in the destructor body. “Checked arithmetic” means conditional on overflow checks and on invalid accounting, not a claim of overflow in valid execution.

| Destructor | Evidence |
|---|---|
| `RegisteredInputDevice` | `unregister_device(...).unwrap()` — `kernel/core/comps/input/src/input_dev.rs:471-473`. |
| `RegisteredInputHandlerClass` | `unregister_handler_class(...).unwrap()` — `kernel/core/comps/input/src/input_handler.rs:68-70`. |
| `Tx` | `assert!` on transaction status — `kernel/core/comps/mlsdisk/src/tx/mod.rs:239-244`. |
| `LazyDelete<T>` | `take().unwrap()` and caller-provided deletion function — `kernel/core/comps/mlsdisk/src/util/lazy_delete.rs:97-101`. |
| `CapabilityMsixData` | MMIO/accessor unwraps — `kernel/core/comps/pci/src/capability/msix.rs:224-248`. |
| `PtySlaveFile` | `*opened_slaves -= 1` — `kernel/core/src/device/pty/file.rs:44-49`. |
| `PtyMaster` | `devpts().unwrap()` — `kernel/core/src/device/pty/master.rs:246-250`. |
| `InuseGuard` | Claim-slot `expect` — `kernel/core/src/fs/fs_impls/overlayfs/fs/mount/inuse.rs:124-134`. |
| `InotifyFile` | `fs_event_publisher().unwrap()` — `kernel/core/src/fs/vfs/notify/inotify.rs:62-81`. |
| Netlink `BoundHandle<Message>` | Multicast vector indexing — `kernel/core/src/net/socket/netlink/table/mod.rs:256-264`. |
| Vsock `Connection` | `debug_assert_eq!` on closing phase — `kernel/core/src/net/socket/vsock/transport/connection/shutdown.rs:36-63`. |
| Vsock `BoundPort` | Usage decrement with checked arithmetic when enabled — `kernel/core/src/net/socket/vsock/transport/port.rs:157-168`. |
| `RssDelta` | Conversion `unwrap` (bounded by the current enum) — `kernel/core/src/vm/vmar/vmar_impls/mod.rs:163-168`. |
| `DmaSegment<D>` | Weak-upgrade unwrap, debug assertions, division, bitmap get/set — `kernel/libs/dma-pool/src/lib.rs:277-298`. |
| ARM `MappedIrqLine` | `IRQ_CHIP.get().unwrap()` — `ostd/src/arch/arm/irq/chip/mod.rs:109-111`. |
| RISC-V `MappedIrqLine` | Same initialized-chip unwrap — `ostd/src/arch/riscv/irq/chip/mod.rs:186-188`. |
| `DynamicStorage<T>` | Unconditional `panic!` against direct destruction — `ostd/src/cpu/local/dyn_cpu_local.rs:56-61`. |
| `DynCpuLocalChunk` | Explicit panic if live CPU-local objects remain — `ostd/src/cpu/local/dyn_cpu_local.rs:245-254`. |
| `IoPort<T,A>` | Allocator unwrap, address arithmetic — `ostd/src/io/io_port/mod.rs:110-120`. |
| IRQ `InnerHandle` | Global allocator unwrap — `ostd/src/irq/top_half.rs:162-164`. |
| IRQ `CallbackHandle` | Array indexing, position unwrap, `swap_remove` — `ostd/src/irq/top_half.rs:178-190`. |
| `Frame<M>` | Debug assertion on refcount — `ostd/src/mm/frame/mod.rs:259-262`. |
| `KVirtArea` | Page-table/cursor unwraps — `ostd/src/mm/kspace/kvirt_area.rs:205-218`. |
| `RcuDrop<T>` | Monitor unwrap — `ostd/src/sync/rcu/mod.rs:513-520`. |

The lexical scan also flagged `CpioEntry`'s slice and subtraction. Its `chunk = min(buffer.len(), unread_data)` establishes both bounds locally, so I excluded that as a demonstrated direct risk. Its generic reader can still supply arbitrary behavior; that is a separate transitive question (`kernel/libs/cpio-decoder/src/lib.rs:188-200`).

### Additional traced inventory: 20 sites

These are **inferences about call chains**, not claims that their immediate bodies contain `panic!`.

| Destructor(s), individually counted | Traced operation |
|---|---|
| `DisableLocalBottomHalfGuard` (1) | Pending callbacks from Drop — `kernel/core/comps/softirq/src/lock.rs:38-48`, `kernel/core/comps/softirq/src/lib.rs:223`. |
| `DisabledPreemptGuard` (1) | Calls decrement with debug assertion — `ostd/src/task/preempt/guard.rs:37-39`, `ostd/src/task/preempt/cpu_local.rs:50-52`. |
| `DmaCoherent`, `DmaStream<D>` (2) | `unprepare_dma` → conditional debug/TDX teardown; alignment assertions and TDX conversion panic — `ostd/src/mm/dma/dma_coherent.rs:139-142`, `ostd/src/mm/dma/dma_stream.rs:369-372`, `ostd/src/mm/dma/util.rs:175-181`, `ostd/src/mm/dma/util.rs:231-264`. |
| `UniqueFrame<M>` (1) | Metadata assertion/custom `on_drop` and destructor — `ostd/src/mm/frame/unique.rs:160-167`, `ostd/src/mm/frame/meta.rs:392-437`. |
| `VmarHandle` (1) | Refcount assertion, locking and cursor unwrap — `kernel/core/src/vm/vmar/handle.rs:23-25`, `kernel/core/src/vm/vmar/vmar_impls/mod.rs:112-118`, `kernel/core/src/vm/vmar/vmar_impls/unmap.rs:17-34`. |
| `FileTable`, `ClosedFile` (2) | Range-lock release → sleeping write lock — `kernel/core/src/fs/file/file_table.rs:281-286`, `kernel/core/src/fs/file/file_table.rs:362-365`, `kernel/core/src/fs/file/inode_handle.rs:262-269`, `kernel/core/src/fs/vfs/range_lock/mod.rs:436-438`. |
| `InodeHandle` (1) | Flock release → sleeping mutex — `kernel/core/src/fs/file/inode_handle.rs:649-651`, `kernel/core/src/fs/file/flock.rs:164-166`. |
| `MountNamespace` (1) | Topology `RwMutex` acquisition and propagation operations with `expect` — `kernel/core/src/fs/vfs/path/mount_namespace.rs:313-332`, `kernel/core/src/fs/vfs/path/mount_propagation.rs:289-296`, `kernel/core/src/fs/vfs/path/mount_propagation.rs:503-514`. |
| `StreamSocket` (1) | Close/linger may sleep — `kernel/core/src/net/socket/ip/stream/mod.rs:981-998`, `kernel/core/src/net/socket/ip/stream/connected.rs:241-248`. |
| `VirtioFsFile`, `VirtioFsOpenHandle` (2) | Immediate work submission can unwrap an uninitialized global queue; the deferred closure is not itself executed in this Drop — `kernel/core/src/fs/fs_impls/virtiofs/file.rs:71-98`, `kernel/core/src/fs/fs_impls/virtiofs/open_handle.rs:69-96`, `kernel/core/src/thread/work_queue/mod.rs:90-104`. |
| `MountId`, `PeerGroup`, `DrmDeviceIndex` (3) | Sparse ID allocator `free`: explicit panic for an unallocated ID and an internal unwrap; the DRM allocator additionally uses a sleeping mutex — `kernel/core/src/fs/vfs/path/mount.rs:965-967`, `kernel/core/src/fs/vfs/path/mount_propagation.rs:668-670`, `kernel/comps/drm/src/device.rs:22`, `kernel/comps/drm/src/device.rs:238-240`, `kernel/libs/sparse-id-alloc/src/lib.rs:84-106`. |
| `MutexGuard`, `RwMutexReadGuard`, `RwMutexWriteGuard`, `RwMutexUpgradeableGuard` (4) | Unlock wakes waiters, which can invoke injected scheduler code with indexing/assertions. Thus their full destructors are not just stores — `ostd/src/sync/mutex.rs:71-74`, `ostd/src/sync/mutex.rs:140-143`, `ostd/src/sync/rwmutex.rs:257-262`, `ostd/src/sync/rwmutex.rs:325-333`, `ostd/src/sync/rwmutex.rs:403-407`, `ostd/src/sync/wait.rs:89-120`, `ostd/src/sync/wait.rs:249-253`, `ostd/src/task/scheduler/mod.rs:489-492`, `kernel/core/src/sched/sched_class/mod.rs:227-250`. |

For sleeping-lock cases, an uncontended `RwMutex` does not eagerly check atomic mode: that check is a TODO. A contended path can enter the scheduler's `might_sleep` check. `Mutex::lock` checks eagerly only with debug assertions. This distinction prevents overstating every lock-acquiring Drop as an unconditional second panic (`ostd/src/sync/rwmutex.rs:133-155`, `ostd/src/sync/mutex.rs:40-46`, `ostd/src/sync/wait.rs:69-84`, `ostd/src/task/processor.rs:40-41`).

### Deliberate abort guards

`PanicGuard::drop` prints and calls `abort`, without trying to throw a second unwind exception. Its successful completion operation is `forget`. It deliberately prevents recovery through an unfinished ownership transfer (`ostd/src/panic.rs:46-74`). All construction/transfer sites found are:

- Huge-page splitting creates a guard while distributing ownership to small PTEs and forgets it after publishing the replacement PTE; the comment explicitly mentions preventing double dropping on panic (`ostd/src/mm/page_table/node/entry.rs:180-201`).
- `RcuDrop::into_inner` creates and returns a guard because early destruction before a grace period is unsound (`ostd/src/sync/rcu/mod.rs:484-501`). Its callers are mapped-PTE conversion (`ostd/src/mm/page_table/node/pte_state.rs:43-51`), userspace unmap (`ostd/src/mm/vm_space.rs:492-511`), TLB frame retention (`ostd/src/mm/tlb.rs:303-310`), frame type erasure (`ostd/src/mm/frame/mod.rs:315-320`), and guest-physical unmap (`ostd/src/vm/gpm_space.rs:292-298`).

**Inference:** even with a perfectly functioning outer catch, an unwind that drops one of these live guards is intended to terminate the system. This is a safety mechanism, not a missing catch. The `unwinding` crate additionally has its own exception-payload `DropGuard`: it aborts if the exception is destroyed unexpectedly, while successful catch explicitly forgets it. That runtime guard is separate from OSTD's ownership guards (`UNW/src/panic.rs:13-24`, `UNW/src/panic.rs:77-83`).

<details>
<summary>Full inventory of 111 explicit Drop implementations (includes tests and architecture alternatives)</summary>

This inventory establishes the sweep scope; presence here alone is not a claim that a destructor can panic.

| Implementation | Source |
|---|---|
| `impl Drop for DrmDeviceIndex` | `kernel/comps/drm/src/device.rs:238` |
| `impl Drop for DrmFile` | `kernel/comps/drm/src/file.rs:352` |
| `impl Drop for DrmFramebuffer` | `kernel/comps/drm/src/kms/objects/framebuffer.rs:117` |
| `impl Drop for OwnedKmsObjectId` | `kernel/comps/drm/src/kms/objects/mod.rs:302` |
| `impl Drop for DrmPropertyBlob` | `kernel/comps/drm/src/kms/objects/property/blob.rs:61` |
| `impl Drop for MajorIdOwner` | `kernel/core/comps/block/src/device_id.rs:68` |
| `impl Drop for RegisteredInputDevice` | `kernel/core/comps/input/src/input_dev.rs:471` |
| `impl Drop for RegisteredInputHandlerClass` | `kernel/core/comps/input/src/input_handler.rs:68` |
| `impl<D> Drop for RawLog<D>` | `kernel/core/comps/mlsdisk/src/layers/3-log/raw_log.rs:479` |
| `impl<K: RecordKey<K>, V, D> Drop for TreeInner<K, V, D>` | `kernel/core/comps/mlsdisk/src/layers/4-lsm/tx_lsm_tree.rs:762` |
| `impl<D: BlockSet> Drop for MlsDisk<D>` | `kernel/core/comps/mlsdisk/src/layers/5-disk/mlsdisk.rs:628` |
| `impl Drop for Tx` | `kernel/core/comps/mlsdisk/src/tx/mod.rs:239` |
| `impl<T> Drop for LazyDelete<T>` | `kernel/core/comps/mlsdisk/src/util/lazy_delete.rs:97` |
| `impl Drop for CapabilityMsixData` | `kernel/core/comps/pci/src/capability/msix.rs:224` |
| `impl Drop for DisableLocalBottomHalfGuard` | `kernel/core/comps/softirq/src/lock.rs:38` |
| `impl<'a> Drop for DisableLocalBottomHalfGuardInPreempt<'a>` | `kernel/core/comps/softirq/src/lock.rs:101` |
| `impl Drop for DeviceTransport` | `kernel/core/comps/virtio/src/transport/mod.rs:301` |
| `impl Drop for EvdevFile` | `kernel/core/src/device/evdev/file.rs:513` |
| `impl Drop for PtySlaveFile` | `kernel/core/src/device/pty/file.rs:44` |
| `impl Drop for PtyMaster` | `kernel/core/src/device/pty/master.rs:246` |
| `impl Drop for MajorIdOwner` | `kernel/core/src/device/registry/char.rs:120` |
| `impl Drop for VtFile` | `kernel/core/src/device/tty/vt/file.rs:76` |
| `impl Drop for EntryHolder` | `kernel/core/src/events/epoll/file.rs:344` |
| `impl Drop for FileCommon` | `kernel/core/src/fs/file/file_common.rs:91` |
| `impl Drop for FileTable` | `kernel/core/src/fs/file/file_table.rs:281` |
| `impl Drop for ClosedFile` | `kernel/core/src/fs/file/file_table.rs:362` |
| `impl Drop for FlockItem` | `kernel/core/src/fs/file/flock.rs:79` |
| `impl Drop for InodeHandle` | `kernel/core/src/fs/file/inode_handle.rs:649` |
| `impl Drop for PidsPreCharge<'_>` | `kernel/core/src/fs/fs_impls/cgroupfs/controller/mod.rs:538` |
| `impl Drop for BlockAllocGuard<'_>` | `kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs:1151` |
| `impl Drop for Inode` | `kernel/core/src/fs/fs_impls/ext2/inode/mod.rs:222` |
| `impl<T: Debug> Drop for Dirty<T>` | `kernel/core/src/fs/fs_impls/ext2/utils.rs:91` |
| `impl Drop for InuseGuard` | `kernel/core/src/fs/fs_impls/overlayfs/fs/mount/inuse.rs:124` |
| `impl Drop for WorkdirTemp` | `kernel/core/src/fs/fs_impls/overlayfs/inode/copyup/workdir.rs:87` |
| `impl Drop for AnonDeviceId` | `kernel/core/src/fs/fs_impls/pseudofs/allocator.rs:28` |
| `impl Drop for VirtioFsFile` | `kernel/core/src/fs/fs_impls/virtiofs/file.rs:71` |
| `impl Drop for VirtioFsInode` | `kernel/core/src/fs/fs_impls/virtiofs/inode/ops.rs:618` |
| `impl Drop for VirtioFsOpenHandle` | `kernel/core/src/fs/fs_impls/virtiofs/open_handle.rs:69` |
| `impl Drop for PipeHandle` | `kernel/core/src/fs/pipe/common.rs:82` |
| `impl Drop for InotifyFile` | `kernel/core/src/fs/vfs/notify/inotify.rs:62` |
| `impl Drop for DentryChildren` | `kernel/core/src/fs/vfs/path/dentry.rs:1219` |
| `impl Drop for Mount` | `kernel/core/src/fs/vfs/path/mount.rs:843` |
| `impl Drop for MountId` | `kernel/core/src/fs/vfs/path/mount.rs:965` |
| `impl Drop for MountNamespace` | `kernel/core/src/fs/vfs/path/mount_namespace.rs:313` |
| `impl Drop for PeerGroup` | `kernel/core/src/fs/vfs/path/mount_propagation.rs:668` |
| `impl Drop for RangeLockItem` | `kernel/core/src/fs/vfs/range_lock/mod.rs:176` |
| `impl Drop for SemaphoreSet` | `kernel/core/src/ipc/semaphore/system_v/sem_set.rs:288` |
| `impl Drop for StreamSocket` | `kernel/core/src/net/socket/ip/stream/mod.rs:981` |
| `impl<Message: 'static> Drop for BoundHandle<Message>` | `kernel/core/src/net/socket/netlink/table/mod.rs:256` |
| `impl Drop for MessageReceiver` | `kernel/core/src/net/socket/unix/datagram/message.rs:267` |
| `impl Drop for AbstractHandle` | `kernel/core/src/net/socket/unix/ns/abs.rs:22` |
| `impl Drop for Connected` | `kernel/core/src/net/socket/unix/stream/connected.rs:415` |
| `impl Drop for Listener` | `kernel/core/src/net/socket/unix/stream/listener.rs:119` |
| `impl Drop for Connection` | `kernel/core/src/net/socket/vsock/transport/connection/shutdown.rs:36` |
| `impl Drop for Listener` | `kernel/core/src/net/socket/vsock/transport/listener.rs:50` |
| `impl Drop for BoundPort` | `kernel/core/src/net/socket/vsock/transport/port.rs:157` |
| `impl Drop for Process` | `kernel/core/src/process/process/mod.rs:159` |
| `impl Drop for RestoreSigMaskGuard<'_>` | `kernel/core/src/process/signal/mod.rs:230` |
| `impl Drop for PollHandle` | `kernel/core/src/process/signal/poll.rs:239` |
| `impl Drop for WorkQueue` | `kernel/core/src/thread/work_queue/mod.rs:205` |
| `impl Drop for WorkerPool` | `kernel/core/src/thread/work_queue/worker_pool.rs:249` |
| `impl<PageRef: Borrow<CachePage>> Drop for LockedCachePage<PageRef>` | `kernel/core/src/vm/page_cache/cache_page.rs:436` |
| `impl Drop for VmarHandle` | `kernel/core/src/vm/vmar/handle.rs:23` |
| `impl Drop for MappedVmo` | `kernel/core/src/vm/vmar/vm_mapping.rs:1069` |
| `impl Drop for RssDelta<'_>` | `kernel/core/src/vm/vmar/vmar_impls/mod.rs:163` |
| `impl<E: Ext> Drop for BoundPort<E>` | `kernel/libs/aster-bigtcp/src/iface/common.rs:361` |
| `impl<T: Inner<E>, E: Ext> Drop for Socket<T, E>` | `kernel/libs/aster-bigtcp/src/socket/bound/common.rs:51` |
| `impl<R: Read> Drop for CpioEntry<'_, R>` | `kernel/libs/cpio-decoder/src/lib.rs:188` |
| `impl<D: DmaDirection> Drop for DmaArena<D>` | `kernel/libs/dma-pool/src/arena.rs:145` |
| `impl<D: DmaDirection> Drop for DmaSegment<D>` | `kernel/libs/dma-pool/src/lib.rs:277` |
| `impl<P: NonNullPtr + Sync + Send, M> Drop for XArray<P, M>` | `kernel/libs/xarray/src/lib.rs:186` |
| `impl<P: NonNullPtr + Send + Sync> Drop for node::XNode<P>` | `kernel/libs/xarray/src/test.rs:401` |
| `impl Drop for MappedIrqLine` | `ostd/src/arch/arm/irq/chip/mod.rs:109` |
| `impl Drop for MappedIrqLine` | `ostd/src/arch/riscv/irq/chip/mod.rs:186` |
| `impl Drop for MappedIrqLine` | `ostd/src/arch/x86/irq/chip/mod.rs:156` |
| `impl Drop for GuestContext` | `ostd/src/arch/x86/vm/context.rs:82` |
| `impl<'a> Drop for KernelGsBaseRestorer<'a>` | `ostd/src/arch/x86/vm/guest_mode.rs:169` |
| `impl<'a> Drop for SyscallMsrsRestorer<'a>` | `ostd/src/arch/x86/vm/guest_mode.rs:185` |
| `impl Drop for VmxGuard` | `ostd/src/arch/x86/vm/vmx/mod.rs:108` |
| `impl<T> Drop for DynamicStorage<T>` | `ostd/src/cpu/local/dyn_cpu_local.rs:56` |
| `impl<const ITEM_SIZE: usize> Drop for DynCpuLocalChunk<ITEM_SIZE>` | `ostd/src/cpu/local/dyn_cpu_local.rs:245` |
| `impl<SecuritySensitivity> Drop for IoMem<SecuritySensitivity>` | `ostd/src/io/io_mem/mod.rs:430` |
| `impl<T, A> Drop for IoPort<T, A>` | `ostd/src/io/io_port/mod.rs:110` |
| `impl Drop for DisabledLocalIrqGuard` | `ostd/src/irq/guard.rs:85` |
| `impl Drop for InnerHandle` | `ostd/src/irq/top_half.rs:162` |
| `impl Drop for CallbackHandle` | `ostd/src/irq/top_half.rs:178` |
| `impl Drop for DmaCoherent` | `ostd/src/mm/dma/dma_coherent.rs:139` |
| `impl<D: DmaDirection> Drop for DmaStream<D>` | `ostd/src/mm/dma/dma_stream.rs:369` |
| `impl<M> Drop for LinkedList<M> where Link<M>: AnyFrameMeta,` | `ostd/src/mm/frame/linked_list.rs:400` |
| `impl<M: AnyFrameMeta + ?Sized> Drop for Frame<M>` | `ostd/src/mm/frame/mod.rs:259` |
| `impl<M: AnyFrameMeta + ?Sized> Drop for Segment<M>` | `ostd/src/mm/frame/segment.rs:52` |
| `impl<M: AnyFrameMeta + ?Sized> Drop for IntoIter<M>` | `ostd/src/mm/frame/segment.rs:383` |
| `impl<M: AnyFrameMeta + ?Sized> Drop for UniqueFrame<M>` | `ostd/src/mm/frame/unique.rs:160` |
| `impl Drop for KVirtArea` | `ostd/src/mm/kspace/kvirt_area.rs:205` |
| `impl<C: PageTableConfig> Drop for Cursor<'_, C>` | `ostd/src/mm/page_table/cursor/mod.rs:344` |
| `impl<C: PageTableConfig> Drop for PageTableGuard<'_, C>` | `ostd/src/mm/page_table/node/mod.rs:256` |
| `impl Drop for OpsStack` | `ostd/src/mm/tlb.rs:380` |
| `impl Drop for PanicGuard` | `ostd/src/panic.rs:55` |
| `impl<T: ?Sized> Drop for MutexGuard<'_, T>` | `ostd/src/sync/mutex.rs:140` |
| `impl<P: NonNullPtr> Drop for RcuInner<P>` | `ostd/src/sync/rcu/mod.rs:192` |
| `impl<T: Send + 'static> Drop for RcuDrop<T>` | `ostd/src/sync/rcu/mod.rs:513` |
| `impl<T> Drop for RwArc<T>` | `ostd/src/sync/rwarc.rs:100` |
| `impl<T: ?Sized, G: SpinGuardian> Drop for RwLockReadGuard<'_, T, G>` | `ostd/src/sync/rwlock.rs:300` |
| `impl<T: ?Sized, G: SpinGuardian> Drop for RwLockWriteGuard<'_, T, G>` | `ostd/src/sync/rwlock.rs:340` |
| `impl<T: ?Sized, G: SpinGuardian> Drop for RwLockUpgradeableGuard<'_, T, G>` | `ostd/src/sync/rwlock.rs:414` |
| `impl<T: ?Sized> Drop for RwMutexReadGuard<'_, T>` | `ostd/src/sync/rwmutex.rs:257` |
| `impl<T: ?Sized> Drop for RwMutexWriteGuard<'_, T>` | `ostd/src/sync/rwmutex.rs:325` |
| `impl<T: ?Sized> Drop for RwMutexUpgradeableGuard<'_, T>` | `ostd/src/sync/rwmutex.rs:403` |
| `impl<T: ?Sized, G: SpinGuardian> Drop for SpinLockGuard<'_, T, G>` | `ostd/src/sync/spin.rs:164` |
| `impl Drop for Waiter` | `ostd/src/sync/wait.rs:231` |
| `impl Drop for DisabledPreemptGuard` | `ostd/src/task/preempt/guard.rs:37` |

</details>

## 4. State left behind

### Locks release exclusion, not incomplete transactions

| Primitive | Behavior after a successfully unwound guard |
|---|---|
| `SpinLock` | Its state contains only a lock flag and value. Drop releases the flag; the associated guard then restores preemption/IRQ state. Lock returns a guard, not a poison result (`ostd/src/sync/spin.rs:37-39`, `ostd/src/sync/spin.rs:70-92`, `ostd/src/sync/spin.rs:119-120`, `ostd/src/sync/spin.rs:164-167`). |
| `Mutex` | Drop clears the flag and wakes one waiter. There is no panic/poison field or poison-bearing acquire result (`ostd/src/sync/mutex.rs:14-17`, `ostd/src/sync/mutex.rs:40-55`, `ostd/src/sync/mutex.rs:71-87`, `ostd/src/sync/mutex.rs:140-143`). |
| `RwLock` | State tracks writer/upgrader/readers; guard drops decrement or clear their corresponding bits, without recording holder failure (`ostd/src/sync/rwlock.rs:99-107`, `ostd/src/sync/rwlock.rs:300-303`, `ostd/src/sync/rwlock.rs:340-343`, `ostd/src/sync/rwlock.rs:414-417`). |
| `RwMutex` | Same ownership-state design with a wait queue. Drops release counts/bits and may wake waiters, without a poison state (`ostd/src/sync/rwmutex.rs:88-98`, `ostd/src/sync/rwmutex.rs:257-262`, `ostd/src/sync/rwmutex.rs:325-333`, `ostd/src/sync/rwmutex.rs:403-407`). |
| RCU | Readers hold an atomic-mode/preemption guard; writers swap pointers and defer disposal of the previous pointer. There is no failed-writer flag or automatic rollback of published pointers (`ostd/src/sync/rcu/mod.rs:116-121`, `ostd/src/sync/rcu/mod.rs:150-175`). |
| Page-table and cache-page locks | Page-table guard Drop releases its lock bit, and cursor Drop unlocks a range. Cache-page Drop additionally performs writeback rollback before unlocking; that is an explicit local repair mechanism, not general poisoning (`ostd/src/mm/page_table/node/mod.rs:256-259`, `ostd/src/mm/page_table/cursor/mod.rs:344-346`, `kernel/core/src/vm/page_cache/cache_page.rs:359-365`, `kernel/core/src/vm/page_cache/cache_page.rs:436-440`). |
| `RwArc` | Its destructor only decrements a count of mutable owners; it does not record a panic (`ostd/src/sync/rwarc.rs:100-103`). |

**Inference:** later users of these released locks see whatever partial value was left, through their ordinary acquire interface. Successful RAII unlock prevents a permanently held lock, but does not restore a multi-field invariant. A destructor or wakeup that fails can prevent even that complete release sequence (§3; `ostd/src/sync/mutex.rs:71-74`, `ostd/src/sync/rwmutex.rs:327-333`).

The catch API also imposes only `FnOnce`, not an `UnwindSafe` bound. Inference: it does not provide a compile-time claim that captured/shared state is safe to reuse after a panic (`kernel/core/src/thread/oops.rs:44-48`, `UNW/src/panic.rs:66`).

There is an important exception to “nothing poisons”: the `spin::Once` used throughout initialization has a `Panicked` state. Its temporary `Finish` guard stores that state on unwind; later initialization/polling paths panic instead of retrying normally. That is initialization poisoning, not poisoning of OSTD's ordinary locks (`SPIN/src/once.rs:235`, `SPIN/src/once.rs:256-285`, `SPIN/src/once.rs:339`, `SPIN/src/once.rs:520-528`; use example: `kernel/core/src/init.rs:153-160`).

### Concrete interrupted updates in `kernel/core/src`

The following are **conditional failure analyses (inference)**: if the identified operation panics and unwinding reaches the catch, the subsequent step is skipped. For invariant-check examples, the source does not establish a valid-input trigger. Callback examples require only that the callback panics. No ordinary `Err` return or allocation failure is being silently treated as an unwind.

| Place | First step → panic-capable operation → missing second step | Consequence for later callers |
|---|---|---|
| **PID registration** | Under the global PID-table mutex, `insert_process` increments `process_count`, then calls `set_process`/`process.main_thread()`/`set_thread`. `set_process` and `set_thread` debug-assert slot invariants; `main_thread` locks the task set, indexes its main task, and unwraps its thread type. Only afterward is the process/thread pair fully installed (`kernel/core/src/process/pid_table.rs:133-140`, `kernel/core/src/process/pid_table.rs:375-395`, `kernel/core/src/process/process/mod.rs:321-322`, `kernel/core/src/process/task_set.rs:142-143`). | An assertion before publication leaves excess accounting; a failure after `set_process` can leave the process slot installed without the matching thread update. The count/slots have no rollback in this method. These are invariant-dependent failure points, not demonstrated duplicate-PID bugs. |
| **Exec thread identity replacement** | With PID table locked, `make_current_main_thread` swaps the task-set main thread, changes its TID, and updates tracer indexing. It then executes `pid_table.take_thread(old_tid).unwrap()` before replacing the PID's thread entry (`kernel/core/src/process/execve.rs:289-315`). | If the unwrap fails, task/TID/tracer changes already happened while PID-table replacement did not. Later PID and main-thread lookups can disagree. Independently, `start_execve` at line 78 is paired with `finish_execve` at line 106, with this code in between; an unwind also leaves `in_execve` set and skips the `Err`-based SIGKILL path (`kernel/core/src/process/execve.rs:78-106`, `kernel/core/src/process/execve.rs:204-205`, `kernel/core/src/process/task_set.rs:35-43`). |
| **Mount propagation change** | While holding the topology write lock, `replace_mount_propagation` removes the old master's slave relation, may remove the old peer relation, then `expect`s the new master/peer groups before insertion. Only after return does `publish_propagation` store the mount's new propagation snapshot (`kernel/core/src/fs/vfs/path/mount_propagation.rs:441-496`, `kernel/core/src/fs/vfs/path/mount.rs:497-508`, `kernel/core/src/fs/vfs/path/mount_propagation.rs:289-296`). | A missing-group panic leaves old relations removed but the mount's own propagation value unchanged. Subsequent enumeration misses relationships; later operations with group `expect`s can panic again. This presupposes a violated topology invariant; the lock alone does not repair it. |
| **Expired timer batch** | Under the timer-list spin lock, all expired callbacks are popped into a local vector. The subsequent loop invokes them one at a time; callback dispatch is a trait/function call without a catch (`kernel/core/src/time/core/timer.rs:230-250`, `kernel/core/src/time/core/timer.rs:267-288`). | A callback panic drops the remaining vector entries, so later callbacks in that extracted batch are neither run nor put back. Their timers can retain an expiry value with no corresponding queued callback; waiters depending on those callbacks can miss their wakeup. The currently executing periodic timer is rearmed *before* its callback, so it is wrong to claim that this timer invariably loses its next tick (`kernel/core/src/time/core/timer.rs:279-288`). |
| **Worker service/accounting** | Worker state starts `Running`; the loop fetches an item, clears its pending flag, invokes arbitrary work, then updates heartbeat and eventually performs the worker-specific `exit()` state change. Panic in `call_work_func` skips that remainder (`kernel/core/src/thread/work_queue/worker.rs:67-69`, `kernel/core/src/thread/work_queue/worker.rs:87-103`, `kernel/core/src/thread/work_queue/worker.rs:121-126`, `kernel/core/src/thread/work_queue/work_item.rs:45-64`). | The enclosing kernel-thread wrapper marks only `Thread` exited. The pool still retains/counts the `Worker`, whose state is not `Exited`. Pool size is list length and replacement creation stops at 16; the monitor can mitigate some losses by adding workers but does not remove the stale entry here. Repeated losses can exhaust the counted capacity (`kernel/core/src/thread/kernel_thread.rs:102-104`, `kernel/core/src/thread/work_queue/worker_pool.rs:82-85`, `kernel/core/src/thread/work_queue/worker_pool.rs:174-175`, `kernel/core/src/thread/work_queue/simple_scheduler.rs:21-35`, `kernel/core/src/thread/work_queue/worker_pool.rs:285-297`). |
| **VMAR clear: software mappings versus page tables** | Under `inner.write()`, clear removes reverse-map records and clears `vm_mappings`, then unwraps a mutable page-table cursor before unmapping PTEs and synchronizing TLBs (`kernel/core/src/vm/vmar/vmar_impls/unmap.rs:17-34`). | If cursor acquisition/unwrap panics, software mappings have been removed but PTE unmap/TLB completion has not occurred. There is no rollback in this function. This is an invariant-dependent failure point; it does not establish that the full-range cursor normally fails. If reached through a cleanup destructor, §3 can terminate the system rather than allow this residual state to be used. |
| **Signal-aware wait registration** | `pause_until_or_timeout_impl` stores the thread's signalled waker, calls the timeout/wait routine with a caller-provided condition, then clears the waker. The inner wait invokes that condition directly (`kernel/core/src/process/signal/pause.rs:164-166`, `ostd/src/sync/wait.rs:205-216`). | A condition panic leaves a stale registration in the shared `PosixThread`; dropping the `Waiter` closes its waker but does not clear this separate slot. It retains an `Arc<Waker>`/task reference; a subsequent registration on the same thread would assert the slot is empty. The current outer catch ends task execution, so such a later registration is conditional on reuse/resumption, while the retained reference is the immediate consequence (`kernel/core/src/process/posix_thread/mod.rs:179-187`, `ostd/src/sync/wait.rs:161-164`, `ostd/src/sync/wait.rs:231-235`). |

The PID table's lock declaration/accessors confirm the first example is shared serialized state, not an isolated local counter (`kernel/core/src/process/pid_table.rs:19-27`, `kernel/core/src/process/pid_table.rs:472-474`). All examples remain conditional on destructors and handler requirements permitting the catch to complete; deliberate `PanicGuard` regions can turn would-be continuation into termination (§3).

### State outside ordinary lock guards

- **Interrupt nesting:** `InterruptLevel::enter` uses manual increment/callback/decrement, without a restoration guard. This is an especially concrete CPU-local leftover for an IRQ caught through the user-return path. `CurrentTask::local_data` subsequently requires task context; stale nesting can therefore cause another panic rather than remain harmless bookkeeping (`ostd/src/irq/level.rs:83-96`, `ostd/src/task/mod.rs:300`; inference).
- **Softirq/taskless state:** softirq processing clears the pending mask before dispatching all selected callbacks. Taskless execution sets `is_running = true` before calling the job and clears it only afterward. An unwind can discard not-yet-run work, or leave a taskless job permanently marked running; future dispatch then requeues it instead of invoking it (`kernel/core/comps/softirq/src/lib.rs:219-225`, `kernel/core/comps/softirq/src/taskless.rs:162-187`; inference).
- **Softirq-disable count:** `DisableLocalBottomHalfGuard::drop` invokes callbacks before its decrement. If this is the first panic, the destructor's own remaining body is not restarted during unwinding, so the count can remain elevated even though its contained preemption guard is subsequently dropped. If it is a second panic escaping cleanup, the system aborts instead (`kernel/core/comps/softirq/src/lock.rs:38-58`, `ostd/src/task/preempt/guard.rs:37-39`, `RUSTC/rustc_mir_build/src/builder/scope.rs:425`; inference).
- **Preemption and IRQ guards:** ordinary `DisabledPreemptGuard` Drop decrements the CPU-local guard count; ordinary `DisabledLocalIrqGuard` Drop restores the saved enabled state. Their existence is positive evidence for local unwind cleanup, not grounds to say all disable counters leak. IRQ disabling is represented here by a saved flag rather than the same kind of counter as preemption (`ostd/src/task/preempt/guard.rs:24-39`, `ostd/src/task/preempt/cpu_local.rs:46-52`, `ostd/src/irq/guard.rs:85-89`).
- **Current task and switch handoff:** switching sets the next task's running flag, installs `CURRENT_TASK_PTR`, stores `PREVIOUS_TASK_PTR`, and forgets the IRQ guard; the successor reconstructs a guard and clears/releases the previous task later. These steps are not a single RAII transaction. In particular, a debug assertion follows the current-pointer change. Inference: an exceptional interruption during an unfinished handoff must not be assumed to leave `Thread::current()` describing the stack that is actually unwinding (`ostd/src/task/processor.rs:48-86`, `ostd/src/task/processor.rs:101-109`, `ostd/src/task/processor.rs:118-150`).
- **Frame references:** `Frame` decrements the count before metadata cleanup and physical deallocation. A panic in metadata destruction can leave the slot at zero without reaching `REF_COUNT_UNUSED` or the allocator. Reference-count overflow itself explicitly aborts, so unwinding does not recover that case (`ostd/src/mm/frame/mod.rs:259-272`, `ostd/src/mm/frame/meta.rs:392-401`, `ostd/src/mm/frame/meta.rs:433-437`, `ostd/src/mm/frame/meta.rs:310-318`; inference for the interrupted cleanup).
- **Thread-local page-fault suppression:** `with_page_fault_disabled` saves a Boolean, sets it, calls an arbitrary closure, then restores it without a guard. A closure unwind skips restoration. The normal fault hook consults that flag; this state belongs to the affected thread, not a global poisoning mechanism (`kernel/core/src/process/posix_thread/thread_local.rs:116-139`, `kernel/core/src/thread/exception.rs:74-82`; inference).

## 5. Requirements of the recovery path itself

**A valid current thread.** `Thread::current` obtains the CPU's current task and downcasts task data. Bootstrap or a raw OSTD task without an Asterinas `Thread` gets `None` and falls through to fatal handling. This is not a general “any stack can unwind” policy (`kernel/core/src/thread/mod.rs:113-118`, `ostd/src/task/processor.rs:14-27`, `kernel/core/src/thread/oops.rs:80-94`). Inference: current-pointer corruption or the interrupted switch handoff described above also invalidates the recovery handler's assumptions.

**Initialized CPU-local storage and enough stack.** The handler calls `Thread::current` before testing anything else, and later disables preemption using CPU-local state. On x86 these loads depend on GS pointing at valid CPU-local storage; OSTD initialization expressly establishes that storage only at `cpu::init_on_bsp`. Inference: a panic before that point is not guaranteed even to obtain a clean `None`/fatal report. The handler does not switch to an emergency stack. Task stacks have unmapped guard space; a stack-exhaustion fault follows the kernel-fault route, and the source does not establish that there is enough stack left to format, unwind, or report it (`kernel/core/src/thread/oops.rs:80-96`, `ostd/src/task/processor.rs:26-27`, `ostd/src/cpu/local/cell.rs:244-248`, `ostd/src/arch/x86/cpu/local.rs:24-26`, `ostd/src/arch/x86/cpu/local.rs:98-108`, `ostd/src/lib.rs:101-105`, `ostd/src/task/kernel_stack.rs:63-79`, `ostd/src/arch/x86/trap/mod.rs:186-196`).

**Working allocation and formatting.** The handler creates a formatted `String`, boxes `OopsInfo`, and `unwinding` boxes its exception wrapper. It is not heapless and can call formatting implementations before raising the exception. Allocation error explicitly logs and aborts; the proposal does not convert OOM into an oops. Inference: heap exhaustion can prevent recovery, and a panic while holding allocator-internal resources can encounter recursive allocation or deadlock before any stack unwinds; whether a particular allocator path does so requires examining that exact path (`kernel/core/src/thread/oops.rs:83-90`, `UNW/src/panic.rs:38-43`, `ostd/src/mm/heap/mod.rs:81-90`, `ostd/src/mm/heap/mod.rs:101-108`).

**Recursion tolerance is limited.** The weak default OSTD panic handler has an `IN_PANIC` flag, but the macro replaces it with the kernel handler. That kernel handler has no analogous recursion guard. The optional `unwinding` panic-handler counter is not enabled either. Inference: a formatter or allocation-path panic during construction of the initial payload may recursively re-enter this handler rather than immediately take rustc's “panic in cleanup” path (`ostd/src/panic.rs:13-33`, `ostd/libs/ostd-macros/src/lib.rs:313-317`, `kernel/core/src/thread/oops.rs:77-123`, `Cargo.toml:287`, `UNW/src/panic_handler.rs:76-88`).

**Valid unwinding metadata and stack.** x86/LoongArch select the GNU `.eh_frame_hdr` finder; RISC-V/ARM select static `.eh_frame`. The finders read linker symbols and parse FDEs to walk frames. OSDK requests unwind tables, and linker templates retain the sections. This is evidence that unwinding is intentionally supported, not proof that every assembly/exception frame is traversable (`ostd/Cargo.toml:52-72`, `UNW/src/unwinder/find_fde/gnu_eh_frame_hdr.rs:12-60`, `UNW/src/unwinder/find_fde/fixed.rs:12-41`, `osdk/src/commands/build/mod.rs:227`, `osdk/src/base_crate/x86_64.ld.template:143-149`, `osdk/src/base_crate/riscv64.ld.template:57-64`).

If an FDE is missing, `Frame::from_context` returns no frame; phase-one search returns `END_OF_STACK`, and parse errors become `FATAL_PHASE1_ERROR`. `begin_panic` returns a reason code rather than being typed `!`; if it returns to Asterinas, the handler falls through to uncaught-panic reporting and abort. Inference: missing metadata is not another successful catch, while a bad stack or memory fault encountered by the unwinder may take the kernel-fault path and prevent even orderly reporting (`UNW/src/unwinder/frame.rs:47-72`, `UNW/src/unwinder/mod.rs:136-192`, `UNW/src/panic.rs:62-64`, `kernel/core/src/thread/oops.rs:90-123`, `ostd/src/arch/x86/trap/mod.rs:186-196`).

**Working logger and console locks.** The successful recovery branch does not log before `begin_panic`; the oops is logged *after* the catch. The fatal branch logs before poweroff and may take `BACKTRACE_PRINT_LOCK`. The installed logger obtains the console-device spin lock, invokes each console's `send`, and unwraps formatting; early printing takes the serial lock. Inference: a successful first unwind may release the lock that was held when it panicked, allowing later oops logging to work. Conversely, recursive fatal reporting while a console/serial/backtrace lock remains held can deadlock before poweroff; a panic in post-catch logging has no protection from the catch just completed (`kernel/core/src/thread/oops.rs:55`, `kernel/core/src/thread/oops.rs:94-123`, `ostd/src/panic.rs:95-103`, `ostd/src/log/logger.rs:35-45`, `kernel/core/comps/logger/src/aster_logger.rs:15-18`, `kernel/core/comps/logger/src/console.rs:15-39`, `ostd/src/console/mod.rs:12-26`).

**Correct build configuration and a usable termination mechanism.** The checkout already sets dev/release panic strategy to unwind, while `release-lto` overrides it to abort. The runtime switch is nevertheless initialized true. Inference: the exact effective build/profile matters; changing only the Boolean is insufficient for abort-compiled code, and bypassing the compiler's non-unwind assumptions would not be supported. `ostd::panic::abort` attempts failure poweroff; the power layer documents halting all CPUs if poweroff fails (`Cargo.toml:302-319`, `kernel/core/src/thread/oops.rs:25`, `ostd/src/panic.rs:36-43`, `ostd/src/power.rs:98-110`).

## 6. Evidence in favor of the proposal

**Real catch coverage exists.** Ordinary synchronous Rust work in both kinds of thread, including syscall implementation code and user-fault dispatch, is inside the wrapper. A panic before publishing shared changes, with functioning allocation, metadata and destructors, can unwind locks/owned locals and allow other tasks to continue. Kernel threads then execute their intended exited-flag/scheduler-exit sequence. These are conditional, useful recovery properties, not merely comments promising recovery (`kernel/core/src/thread/task.rs:32-130`, `kernel/core/src/thread/kernel_thread.rs:99-104`, `ostd/src/task/mod.rs:215-223`, `ostd/src/sync/spin.rs:164-167`; inference).

**Several guards repair more than lock ownership.** `LockedCachePage` rolls back incomplete writeback state and unlocks the page. `PidsPreCharge` undoes an unapplied cgroup PID charge; successful application explicitly forgets the guard. `BlockAllocGuard` frees uncommitted indirect/data blocks on drop. Guest-physical unmap explicitly retains removed frames with `ManuallyDrop` if unwinding occurs before invalidation dispatch, preferring retention to premature reuse. These mechanisms make particular interruption points more resilient, subject to their cleanup itself succeeding (`kernel/core/src/vm/page_cache/cache_page.rs:359-365`, `kernel/core/src/vm/page_cache/cache_page.rs:436-440`, `kernel/core/src/fs/fs_impls/cgroupfs/controller/mod.rs:496-540`, `kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs:1151-1174`, `ostd/src/vm/gpm_space.rs:278-298`; inference for the resilience assessment).

**Construct-then-publish patterns help.** Timer callback registration clones and updates a private vector before atomically publishing it through RCU compare-exchange; a pre-publication unwind need not mutate the old published vector. Exec loads a new VMAR before setting the shared `in_execve` flag. These are examples of relatively favorable phases, distinct from the later multi-step updates in §4 (`kernel/core/src/time/softirq.rs:20-40`, `kernel/core/src/process/execve.rs:62-78`; inference).

**Killing an isolated kernel thread can be enough.** If its resources are represented by owners/guards, it has made no unfinished external commitment, and no service depends on it remaining alive, the implemented kernel-thread exit path is an appropriate end to the failed computation. A surviving joiner can observe completion. This is an inference about the supported pattern, not a claim that the work-queue/softirq/idle services satisfy those assumptions (`kernel/core/src/thread/kernel_thread.rs:99-104`, `kernel/core/src/thread/mod.rs:159-167`, `kernel/core/src/thread/work_queue/worker.rs:81-103`, `kernel/core/src/thread/softirqd.rs:5-10`, `kernel/core/src/init.rs:84-91`).

**How common?** Structurally, catch *coverage* is broad because it surrounds the normal user-task loop and kernel-thread bodies. Successful *semantic recovery* cannot be assigned a frequency from this tree. The source contains both effective local RAII repair and important unguarded protocols; it supplies no panic-location distribution or evidence that most panics happen before shared changes. For user tasks in particular, even a locally clean unwind does not become clean process death under this proposal alone (`kernel/core/src/thread/task.rs:127-131`, `kernel/core/src/thread/kernel_thread.rs:101-104`, `kernel/core/src/vm/page_cache/cache_page.rs:436-440`, `kernel/core/src/process/execve.rs:78-106`; inference).

## What I could not determine

- **Runtime reachability and frequency.** No valid-input trigger is established for the invariant-dependent `unwrap`/assert examples, and no probability of successful recovery is measured. The identified operations are source-level interruption points, not reproduced bugs (`kernel/core/src/process/pid_table.rs:133-140`, `kernel/core/src/process/execve.rs:314`, `kernel/core/src/fs/vfs/path/mount_propagation.rs:479`).
- **The effective binary.** I did not build or inspect a final kernel image, so cannot verify the selected profile, all dependency panic settings, generated cleanup blocks, exact FDE coverage, or every architecture's assembly behavior. The checked source supplies profile settings, unwind-table requests, and linker templates, not a completed binary (`Cargo.toml:302-319`, `osdk/src/commands/build/mod.rs:227`, `osdk/src/base_crate/x86_64.ld.template:143-149`).
- **A complete transitive destructor count.** The 111 explicit implementations and 44 selected review sites are source counts, not monomorphized call-graph proofs. Generic metadata destructors, trait callbacks, custom formatting, generated drop glue, and dependencies can add behavior; some listed syntactic operations are protected by invariants. In particular, no claim that the other explicit destructors are all panic-free follows from this inventory (`ostd/src/mm/frame/meta.rs:433-437`, `kernel/libs/aster-bigtcp/src/socket/bound/common.rs:51-55`, `kernel/core/src/fs/fs_impls/ext2/utils.rs:91-95`).
- **The eventual failure mode after residual state or handler failure.** A stale interrupt level, incomplete switch handoff, or reentrant logger can cause later panics or nontermination; the exact schedule/device state and generated code are needed to distinguish every case. The report does not assume that every fatal path successfully powers off (`ostd/src/irq/level.rs:83-96`, `ostd/src/task/processor.rs:54-60`, `kernel/core/comps/logger/src/console.rs:21-39`, `ostd/src/power.rs:98-110`).
- **Complete process-wide repair after an oops.** The user-task TODO does not specify an implementation for reconstructing a context, assigning an exit status, completing robust-futex/vfork/ptrace cleanup, or handling an oops during that cleanup. Those outcomes cannot be attributed to simply enabling the branch (`kernel/core/src/thread/task.rs:127-131`, `kernel/core/src/process/posix_thread/exit.rs:47-124`).

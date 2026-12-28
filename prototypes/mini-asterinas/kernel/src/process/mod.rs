// SPDX-License-Identifier: MPL-2.0
//! Tasks own threads; the PID table owns processes until they are reaped.
pub mod elf;

use core::sync::atomic::{AtomicBool, AtomicI32, AtomicU32, AtomicU64, AtomicUsize, Ordering};

use ostd::{
    arch::cpu::context::{CpuException, FpuContext, FsBase, GsBase, UserContext},
    irq::DisabledLocalIrqGuard,
    task::{Task, TaskOptions},
    user::{ReturnReason, UserMode, UserModeHooks},
};

use crate::{fs::file::FileTable, prelude::*, vm::AddressSpace};

pub static THREADS: Mutex<BTreeMap<u32, Arc<Thread>>> = Mutex::new(BTreeMap::new());

pub static PROCESSES: Mutex<BTreeMap<u32, Arc<Process>>> = Mutex::new(BTreeMap::new());

static NEXT_PID: AtomicU32 = AtomicU32::new(2);

/// Cwd identity and umask can be shared independently through CLONE_FS.
#[derive(Clone)]
pub struct FsContext {
    pub cwd: String,
    pub node: Arc<crate::fs::Node>,
    pub umask: u32,
}

/// Process-wide resources retained in the PID table until reaping.
#[cfg_attr(flux, flux::refined_by())]
pub struct Process {
    pub pid: u32,
    pub cpu: [AtomicU64; 2],
    pub children_cpu: [AtomicU64; 2],
    pub parent: AtomicU32,
    pub state: Mutex<ProcessState>,
    pub vm: SpinLock<Arc<AddressSpace>>,
    pub files: SpinLock<Arc<Mutex<FileTable>>>,
    pub execing: AtomicU32,
    pub actions: Arc<Mutex<[[usize; 4]; 64]>>,
    pub killed: AtomicI32,
    pub stopped: AtomicBool,
    /// The three interval timers (real, virtual, profiling), then the POSIX timers.
    /// The verifier checks that the first three are always there.
    #[cfg_attr(flux, flux::field(SpinLock<Vec<crate::time::Timer>{n: n >= 3}>))]
    pub timer: SpinLock<Vec<crate::time::Timer>>,
    pub fs: Arc<Mutex<FsContext>>,
    pub subreaper: AtomicBool,
    pub groups: Mutex<Vec<u32>>,
    pub limits: Mutex<[[u64; 2]; 16]>,
}

/// Mutable process metadata serialized independently of signal queues.
#[derive(Clone)]
pub struct ProcessState {
    pub status: Option<i32>,
    pub pgid: u32,
    pub sid: u32,
    pub event: Option<i32>,
    pub uid: [u32; 3],
    pub gid: [u32; 3],
    pub exit_signal: u32,
    pub personality: u32,
}

/// User execution state owned by an OSTD task.
pub struct Thread {
    tid: AtomicU32,
    pub cpu: [AtomicU64; 2],
    pub in_user: AtomicBool,
    pub blocked: AtomicBool,
    pub process: Arc<Process>,
    pub arch: SpinLock<Arch>,
    pub clear_tid: AtomicUsize,
    pub robust: AtomicUsize,
    pub pdeath: AtomicU32,
    pub exited: AtomicBool,
    pub signals: SpinLock<crate::signal::Signals>,
    pub name: Mutex<[u8; 16]>,
}

/// Architecture state saved across scheduling and signal delivery.
///
/// The verifier checks that `fpu` always holds an image that the processor accepts.
#[cfg_attr(flux, flux::refined_by())]
pub struct Arch {
    pub fs: FsBase,
    pub gs: GsBase,
    #[cfg_attr(flux, flux::field(FpuContext[true]))]
    pub fpu: FpuContext,
}

impl Arch {
    fn new() -> Self {
        Self {
            fs: FsBase::default(),
            gs: GsBase::default(),
            fpu: FpuContext::new(),
        }
    }
}

impl Process {
    pub fn files(&self) -> Arc<Mutex<FileTable>> {
        self.files.lock().clone()
    }
}

impl Thread {
    pub fn tid(&self) -> u32 {
        self.tid.load(Ordering::Relaxed)
    }

    pub fn files(&self) -> Arc<Mutex<FileTable>> {
        self.process.files()
    }

    pub fn cwd(&self) -> String {
        let mut fs = self.process.fs.lock();
        if let Some((path, _)) = crate::fs::namespace()
            .lock()
            .iter()
            .find(|(_, node)| Arc::ptr_eq(node, &fs.node))
        {
            fs.cwd = path.clone();
        }
        fs.cwd.clone()
    }

    pub fn vm(&self) -> Arc<AddressSpace> {
        self.process.vm.lock().clone()
    }
}

/// The thread behind a task, or `None` for a task that is not a thread (boot and the workers).
pub fn thread_of(task: &Task) -> Option<&Arc<Thread>> {
    task.data().downcast_ref::<Arc<Thread>>()
}

/// The running thread, or `None` in a task that is not a thread (boot and the workers).
///
/// Code that runs on behalf of a thread does not ask: it is given the thread as a parameter.
pub fn try_current() -> Option<Arc<Thread>> {
    let task = Task::current()?;
    thread_of(&task).cloned()
}

pub fn save(guard: &DisabledLocalIrqGuard) {
    if let Some(task) = Task::current()
        && let Some(thread) = thread_of(&task)
    {
        let mut arch = thread.arch.disable_irq().lock();
        arch.fs.save();
        arch.gs.save(guard);
        arch.fpu.save();
    }
}

pub fn restore(guard: &DisabledLocalIrqGuard) {
    if let Some(task) = Task::current()
        && let Some(thread) = thread_of(&task)
    {
        thread.vm().space.activate(guard);
        let arch = thread.arch.disable_irq().lock();
        arch.fs.load();
        arch.gs.load(guard);
        arch.fpu.load();
    }
}

impl UserModeHooks for Thread {
    fn has_kernel_event(&self) -> bool {
        crate::signal::pending(self)
    }

    fn pre_user_run(&self, guard: &DisabledLocalIrqGuard) {
        self.vm().space.activate(guard);
    }
}

pub fn init() {
    ostd::task::inject_pre_schedule_handler(save);
    ostd::task::inject_post_schedule_handler(restore);
}

/// Publishes a thread before making its OSTD task runnable.
fn spawn(thread: Arc<Thread>, context: UserContext) -> Result<()> {
    if *thread.name.lock() == [0; 16] {
        let exe = thread.vm().inner.lock().exe.clone();
        let name = exe.rsplit('/').next().unwrap_or("").as_bytes();
        thread.name.lock()[..name.len().min(15)].copy_from_slice(&name[..name.len().min(15)]);
    }
    let data = thread.clone();
    let running = thread.clone();
    let task = Arc::new(
        TaskOptions::new(move || run(running, context))
            .data(data)
            .build()?,
    );
    {
        let mut threads = THREADS.lock();
        if thread.process.execing.load(Ordering::Acquire) != 0 {
            return_errno!(EAGAIN);
        }
        threads.insert(thread.tid(), thread);
    }
    task.start();
    Ok(())
}

/// Takes the exception that made the last `execute` return.
///
/// Trusted: the signature says that there is one exactly if `execute` returned
/// `ReturnReason::UserException`, which is what OSTD's documentation promises. The verifier
/// cannot follow this fact through the `&mut UserContext` that `context_mut` hands out.
#[cfg_attr(flux, flux::trusted)]
#[cfg_attr(flux, flux::no_panic)]
#[cfg_attr(
    flux,
    flux::sig(fn(user: &mut UserMode[@u]) -> Option<CpuException>[u.exc] ensures user: UserMode)
)]
fn take_exception(user: &mut UserMode) -> Option<CpuException> {
    user.context_mut().take_exception()
}

/// Reports a fault to the thread that caused it. Returns true if that ended the thread.
#[cfg_attr(
    flux,
    flux::sig(fn(thread: &Arc<Thread>, signal: usize{1 <= signal && signal <= 64}, code: i32, addr: usize) -> bool)
)]
fn raise_fault(thread: &Arc<Thread>, signal: usize, code: i32, addr: usize) -> bool {
    let blocked = thread.signals.lock().mask & (1 << (signal - 1)) != 0;
    if blocked || thread.process.actions.lock()[signal - 1][0] == 1 {
        exit(thread, signal as i32, true);
        return true;
    }
    crate::signal::queue(thread, signal, code, addr);
    false
}

/// Alternates user execution with syscall, fault and signal handling.
fn run(thread: Arc<Thread>, context: UserContext) {
    {
        let guard = ostd::irq::disable_local();
        restore(&guard);
    }
    let mut user = UserMode::new(context);
    loop {
        crate::signal::deliver(&thread, user.context_mut());
        if thread.exited.load(Ordering::Acquire) {
            break;
        }
        {
            let wait = crate::wait::Registration::new(None);
            if thread.process.stopped.load(Ordering::Acquire) && !crate::signal::pending(&thread) {
                wait.wait(&thread);
                continue;
            }
        }
        // IRETQ faults in kernel mode if this address is not canonical. A program can choose it
        // with a signal frame, a signal handler, an ELF entry point, or a last system call that
        // ends exactly at the top of user space, so the check is here, where all of them meet.
        if user.context().rip() >= crate::vm::TOP {
            if raise_fault(&thread, 11, 128, 0) {
                break;
            }
            continue;
        }
        thread.in_user.store(true, Ordering::Relaxed);
        let reason = user.execute(&*thread);
        thread.in_user.store(false, Ordering::Relaxed);
        match reason {
            ReturnReason::UserSyscall => {
                if crate::syscall::dispatch(&thread, user.context_mut()) {
                    break;
                }
            }
            ReturnReason::UserException => {
                let exception = take_exception(&mut user).unwrap();
                let (signal, code, addr) = match exception {
                    CpuException::PageFault(info) => {
                        let bits = info.error_code.bits();
                        let access = if bits & 2 != 0 {
                            2
                        } else if bits & 16 != 0 {
                            4
                        } else {
                            1
                        };
                        match thread.vm().fault(info.addr, access) {
                            Ok(()) => continue,
                            Err(Error(Errno::ENXIO)) => (7, 2, info.addr),
                            Err(Error(Errno::EACCES)) => (11, 2, info.addr),
                            _ => (11, 1, info.addr),
                        }
                    }
                    CpuException::DivisionError => (8, 1, user.context().rip()),
                    CpuException::InvalidOpcode => (4, 2, user.context().rip()),
                    CpuException::Debug => (5, 2, user.context().rip()),
                    CpuException::BreakPoint => (5, 128, 0),
                    CpuException::AlignmentCheck => (7, 1, 0),
                    CpuException::StackSegmentFault(..) => (7, 128, 0),
                    _ => (11, 128, 0),
                };
                if raise_fault(&thread, signal, code, addr) {
                    break;
                }
            }
            ReturnReason::KernelEvent => {}
        }
    }
    if !thread.exited.load(Ordering::Acquire) {
        exit(&thread, 0, false);
    }
}

pub fn boot() -> Result<()> {
    let info = ostd::boot::boot_info();
    let (options, arguments) = info
        .kernel_cmdline
        .split_once(" -- ")
        .unwrap_or((&info.kernel_cmdline, ""));
    let path = options
        .split_whitespace()
        .find_map(|s| s.strip_prefix("init="))
        .unwrap_or("/init");
    let mut args = vec![path.to_string()];
    args.extend(arguments.split_whitespace().map(ToString::to_string));
    let (vm, context) = elf::load("/", path, args, vec!["PATH=/bin:/test".to_string()])?;
    let process = Arc::new(Process {
        pid: 1,
        cpu: Default::default(),
        children_cpu: Default::default(),
        parent: AtomicU32::new(0),
        state: Mutex::new(ProcessState {
            status: None,
            pgid: 1,
            sid: 1,
            event: None,
            uid: [0; 3],
            gid: [0; 3],
            exit_signal: 17,
            personality: 0,
        }),
        vm: SpinLock::new(vm),
        files: SpinLock::new(Arc::new(Mutex::new(FileTable::new()?))),
        execing: AtomicU32::new(0),
        actions: Arc::new(Mutex::new([[0; 4]; 64])),
        killed: AtomicI32::new(0),
        stopped: AtomicBool::new(false),
        timer: SpinLock::new(vec![Default::default(); 3]),
        fs: Arc::new(Mutex::new(FsContext {
            cwd: "/".to_string(),
            node: crate::fs::lookup("/", "/", true)?.1,
            umask: 0o22,
        })),
        subreaper: AtomicBool::new(false),
        groups: Mutex::new(Vec::new()),
        limits: Mutex::new(core::array::from_fn(|i| {
            if i == 7 {
                [1024; 2]
            } else if i == 3 {
                [8 * 1024 * 1024, u64::MAX]
            } else {
                [u64::MAX; 2]
            }
        })),
    });
    PROCESSES.lock().insert(1, process.clone());
    spawn(
        Arc::new(Thread {
            tid: AtomicU32::new(1),
            cpu: Default::default(),
            in_user: AtomicBool::new(false),
            blocked: AtomicBool::new(false),
            process,
            arch: SpinLock::new(Arch::new()),
            clear_tid: AtomicUsize::new(0),
            robust: AtomicUsize::new(0),
            pdeath: AtomicU32::new(0),
            exited: AtomicBool::new(false),
            signals: SpinLock::new(crate::signal::Signals::new()),
            name: Mutex::new([0; 16]),
        }),
        context,
    )
}

/// Implements the VM, file table, signal action and TLS subset of clone.
pub fn clone_task(
    thread: &Thread,
    context: &UserContext,
    flags: usize,
    stack: usize,
    ptid: usize,
    ctid: usize,
    tls: usize,
) -> Result<usize> {
    if flags & !0x17d_cfff != 0
        || flags & CLONE_SIGHAND != 0 && flags & CLONE_VM == 0
        || flags & CLONE_THREAD != 0 && flags & CLONE_SIGHAND == 0
    {
        return_errno!(EINVAL);
    }
    let flags = if flags & 255 > 64 {
        (flags & !255) | 17
    } else {
        flags
    };
    let pid = NEXT_PID.fetch_add(1, Ordering::Relaxed);
    let same_process = flags & CLONE_THREAD != 0;
    let process = clone_process(thread, pid, flags, same_process)?;
    let child = clone_thread(thread, &process, pid, flags, ctid, tls)?;
    if flags & CLONE_PARENT_SETTID != 0 {
        thread.vm().store(ptid, &pid)?;
    }
    if flags & CLONE_CHILD_SETTID != 0 {
        child.vm().store(ctid, &pid)?;
    }
    let mut context = context.clone();
    context.set_rax(0);
    if stack != 0 {
        context.set_rsp(stack);
    }
    let shared_vm = child.vm();
    if !same_process {
        PROCESSES.lock().insert(pid, process.clone());
    }
    if let Err(error) = spawn(child, context) {
        if !same_process {
            PROCESSES.lock().remove(&pid);
        }
        return Err(error);
    }
    if flags & CLONE_VFORK != 0 {
        let wait = crate::wait::Registration::new(None);
        while process.state.lock().status.is_none() && Arc::ptr_eq(&process.vm.lock(), &shared_vm) {
            wait.wait(thread);
        }
    }
    Ok(pid as usize)
}

/// Releases thread state and publishes a zombie when the last thread exits.
pub fn exit(thread: &Thread, status: i32, group: bool) {
    if group {
        let _ = thread.process.killed.compare_exchange(
            0,
            status + 1,
            Ordering::AcqRel,
            Ordering::Acquire,
        );
    }
    let group_status = thread.process.killed.load(Ordering::Acquire);
    let status = if group_status == 0 {
        status
    } else {
        group_status - 1
    };
    if thread.exited.swap(true, Ordering::AcqRel) {
        return;
    }
    crate::wait::notify();
    crate::futex::cleanup(thread);
    let last = {
        let mut threads = THREADS.lock();
        threads.remove(&thread.tid());
        !threads
            .values()
            .any(|t| t.process.pid == thread.process.pid)
    };
    crate::wait::notify();
    if !last {
        return;
    }
    crate::fs::locks::close(thread.process.pid, None);
    crate::time::reset(&thread.process, true);
    // Replace the file table, then let the old one drop here, not under the spin lock:
    // a file's destructor takes a sleeping lock, which must not run in atomic mode.
    let old_files = core::mem::replace(
        &mut *thread.process.files.lock(),
        Arc::new(Mutex::new(FileTable {
            entries: BTreeMap::new(),
        })),
    );
    drop(old_files);
    *thread.process.vm.lock() = AddressSpace::new();
    thread.process.state.lock().status = Some(status);
    crate::wait::notify();
    let orphans: Vec<_> = THREADS
        .lock()
        .values()
        .filter(|t| t.process.parent.load(Ordering::Relaxed) == thread.process.pid)
        .cloned()
        .collect();
    for child in orphans {
        let signal = child.pdeath.load(Ordering::Relaxed);
        if signal != 0 {
            crate::signal::queue(&child, signal as usize, 0, thread.process.pid as usize);
        }
    }
    let (parent_id, signal) = (
        thread.process.parent.load(Ordering::Relaxed),
        thread.process.state.lock().exit_signal,
    );
    {
        let table = PROCESSES.lock();
        let mut adopter = parent_id;
        while let Some(parent) = table.get(&adopter) {
            if parent.subreaper.load(Ordering::Acquire) && parent.state.lock().status.is_none() {
                break;
            }
            adopter = parent.parent.load(Ordering::Relaxed);
        }
        let adopter = if adopter == 0 { 1 } else { adopter };
        for process in table.values() {
            if process.parent.load(Ordering::Relaxed) == thread.process.pid {
                process.parent.store(adopter, Ordering::Relaxed);
            }
        }
    }
    if signal != 0 {
        let _ = crate::signal::send(thread, parent_id as i32, signal as usize, false);
    }
    if thread.process.pid == 1 {
        ostd::power::poweroff(if status == 0 {
            ostd::power::ExitCode::Success
        } else {
            ostd::power::ExitCode::Failure
        });
    }
}

/// Registers before inspecting child exit and job-control events.
#[cfg_attr(
    flux,
    flux::qualifiers(crate::hints::AtMost2, crate::hints::AtMost3, crate::hints::AtLeast3)
)]
pub fn wait(
    thread: &Thread,
    pid: i32,
    address: usize,
    options: usize,
    info: bool,
) -> Result<usize> {
    if options & !(if info { 0xe100000f } else { 0xe000000b }) != 0 || info && options & 14 == 0 {
        return_errno!(EINVAL);
    }
    let wait = crate::wait::Registration::new(None);
    loop {
        let pgid = thread.process.state.lock().pgid;
        let mut table = PROCESSES.lock();
        let (found, ready) = child_status(&table, thread.process.pid, pid, pgid, options, info);
        if let Some((id, status, reap)) = ready {
            write_wait_status(thread, address, info, id, status)?;
            if reap && options & WNOWAIT == 0 {
                if let Some(child) = table.remove(&id) {
                    for i in 0..2 {
                        thread.process.children_cpu[i].fetch_add(
                            child.cpu[i].load(Ordering::Relaxed)
                                + child.children_cpu[i].load(Ordering::Relaxed),
                            Ordering::Relaxed,
                        );
                    }
                }
            }
            return Ok(id as usize);
        }
        if !found {
            return_errno!(ECHILD);
        }
        if options & WNOHANG != 0 {
            if info && address != 0 {
                thread.vm().write(address, &[0u8; 128])?;
            }
            return Ok(0);
        }
        drop(table);
        if crate::signal::pending(thread) {
            return_errno!(EINTR);
        }
        wait.wait(thread);
    }
}

/// Commits exec only after other threads have released their old user state.
pub fn exec(t: &Arc<Thread>, vm: Arc<AddressSpace>) -> Result<()> {
    {
        let _threads = THREADS.lock();
        t.process
            .execing
            .compare_exchange(0, t.tid(), Ordering::AcqRel, Ordering::Acquire)
            .map_err(|_| Error(Errno::EAGAIN))?;
    }
    crate::wait::notify();
    let wait = crate::wait::Registration::new(None);
    loop {
        if !THREADS
            .lock()
            .values()
            .any(|other| other.process.pid == t.process.pid && other.tid() != t.tid())
        {
            break;
        }
        wait.wait(t);
    }
    if t.tid() != t.process.pid {
        // The calling thread becomes the leader: it moves to the key of the process.
        let mut threads = THREADS.lock();
        threads.remove(&t.tid());
        t.tid.store(t.process.pid, Ordering::Relaxed);
        threads.insert(t.tid(), t.clone());
    }
    crate::time::reset(&t.process, false);
    let mut files = t.files().lock().clone();
    files.entries.retain(|_, fd| {
        if fd.cloexec {
            crate::fs::locks::close(t.process.pid, Some(fd.file.node.ino));
        }
        !fd.cloexec
    });
    let old_files = core::mem::replace(&mut *t.process.files.lock(), Arc::new(Mutex::new(files)));
    drop(old_files);
    let exe = vm.inner.lock().exe.clone();
    let name = exe.rsplit('/').next().unwrap_or("").as_bytes();
    *t.name.lock() = [0; 16];
    t.name.lock()[..name.len().min(15)].copy_from_slice(&name[..name.len().min(15)]);
    *t.process.vm.lock() = vm;
    crate::wait::notify();
    t.clear_tid.store(0, Ordering::Relaxed);
    t.robust.store(0, Ordering::Relaxed);
    {
        let guard = ostd::irq::disable_local();
        *t.arch.disable_irq().lock() = Arch::new();
        restore(&guard);
    }
    t.process.execing.store(0, Ordering::Release);
    Ok(())
}

#[cfg_attr(
    flux,
    flux::qualifiers(crate::hints::AtMost2, crate::hints::AtMost3, crate::hints::AtLeast3)
)]
fn clone_process(
    thread: &Thread,
    pid: u32,
    flags: usize,
    same_process: bool,
) -> Result<Arc<Process>> {
    let process = if same_process {
        thread.process.clone()
    } else {
        let mut state = thread.process.state.lock().clone();
        state.status = None;
        state.event = None;
        if flags & CLONE_PARENT == 0 {
            state.exit_signal = (flags & 255) as u32;
        }
        Arc::new(Process {
            pid,
            cpu: Default::default(),
            children_cpu: Default::default(),
            parent: AtomicU32::new(if flags & CLONE_PARENT != 0 {
                thread.process.parent.load(Ordering::Relaxed)
            } else {
                thread.process.pid
            }),
            state: Mutex::new(state),
            vm: SpinLock::new(if flags & CLONE_VM != 0 {
                thread.vm()
            } else {
                thread.vm().fork()?
            }),
            files: SpinLock::new(if flags & CLONE_FILES != 0 {
                thread.files()
            } else {
                Arc::new(Mutex::new(thread.files().lock().clone()))
            }),
            execing: AtomicU32::new(0),
            actions: if flags & CLONE_SIGHAND != 0 {
                thread.process.actions.clone()
            } else {
                Arc::new(Mutex::new(*thread.process.actions.lock()))
            },
            killed: AtomicI32::new(0),
            stopped: AtomicBool::new(false),
            timer: SpinLock::new(vec![Default::default(); 3]),
            fs: if flags & CLONE_FS != 0 {
                thread.process.fs.clone()
            } else {
                Arc::new(Mutex::new(thread.process.fs.lock().clone()))
            },
            subreaper: AtomicBool::new(false),
            groups: Mutex::new(thread.process.groups.lock().clone()),
            limits: Mutex::new(*thread.process.limits.lock()),
        })
    };
    Ok(process)
}

fn write_wait_status(
    thread: &Thread,
    address: usize,
    info: bool,
    id: u32,
    status: i32,
) -> Result<()> {
    if address != 0 {
        if info {
            let (code, value) = if status == 0xffff {
                (6i32, 18i32)
            } else if status & 255 == 127 {
                (5, status >> 8)
            } else if status & 127 != 0 {
                (2, status & 127)
            } else {
                (1, status >> 8)
            };
            let mut bytes = [0u8; 128];
            bytes[..4].copy_from_slice(&17u32.to_ne_bytes());
            bytes[8..12].copy_from_slice(&code.to_ne_bytes());
            bytes[16..20].copy_from_slice(&id.to_ne_bytes());
            bytes[24..28].copy_from_slice(&value.to_ne_bytes());
            thread.vm().write(address, &bytes)?;
        } else {
            thread.vm().store(address, &status)?;
        }
    }
    Ok(())
}

fn clone_thread(
    thread: &Thread,
    process: &Arc<Process>,
    pid: u32,
    flags: usize,
    ctid: usize,
    tls: usize,
) -> Result<Arc<Thread>> {
    let mut arch = {
        let guard = ostd::irq::disable_local();
        save(&guard);
        let arch = thread.arch.disable_irq().lock();
        Arch {
            fs: arch.fs,
            gs: arch.gs,
            fpu: arch.fpu.clone(),
        }
    };
    if flags & CLONE_SETTLS != 0 {
        // A non-canonical base would fault WRFSBASE in kernel mode, as arch_prctl(SET_FS) knows.
        if tls >= crate::vm::TOP {
            return_errno!(EPERM);
        }
        arch.fs = FsBase::new(tls);
    }
    let mut signals = crate::signal::Signals::new();
    signals.mask = thread.signals.lock().mask;
    let child = Arc::new(Thread {
        tid: AtomicU32::new(pid),
        cpu: Default::default(),
        in_user: AtomicBool::new(false),
        blocked: AtomicBool::new(false),
        process: process.clone(),
        arch: SpinLock::new(arch),
        clear_tid: AtomicUsize::new(if flags & CLONE_CHILD_CLEARTID != 0 {
            ctid
        } else {
            0
        }),
        robust: AtomicUsize::new(0),
        pdeath: AtomicU32::new(0),
        exited: AtomicBool::new(false),
        signals: SpinLock::new(signals),
        name: Mutex::new(*thread.name.lock()),
    });
    Ok(child)
}

fn child_status(
    table: &BTreeMap<u32, Arc<Process>>,
    parent_pid: u32,
    pid: i32,
    pgid: u32,
    options: usize,
    info: bool,
) -> (bool, Option<(u32, i32, bool)>) {
    let mut found = false;
    let mut ready = None;
    for (&id, process) in table.iter() {
        if process.parent.load(Ordering::Relaxed) != parent_pid || (pid > 0 && id != pid as u32) {
            continue;
        }
        let mut state = process.state.lock();
        if pid == 0 && state.pgid != pgid || pid < -1 && state.pgid != pid.unsigned_abs() {
            continue;
        }
        if options & WALL == 0 && (state.exit_signal != 17) != (options & WCLONE != 0) {
            continue;
        }
        found = true;
        if let Some((status, reap)) = ready_status(&mut state, options, info) {
            ready = Some((id, status, reap));
            break;
        }
    }
    (found, ready)
}

fn ready_status(state: &mut ProcessState, options: usize, info: bool) -> Option<(i32, bool)> {
    if let Some(status) = state.status {
        if !info || options & WEXITED != 0 {
            return Some((status, true));
        }
    }
    if let Some(status) = state.event {
        if status == 0xffff && options & WCONTINUED != 0
            || status & 255 == 127 && options & WUNTRACED != 0
        {
            if options & WNOWAIT == 0 {
                state.event = None;
            }
            return Some((status, false));
        }
    }
    None
}

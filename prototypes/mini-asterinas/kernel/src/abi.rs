// SPDX-License-Identifier: MPL-2.0
//! Linux ABI constants shared by syscall and object implementations.

pub const S_IFMT: u32 = 0o170000;

pub const S_IFREG: u32 = 0o100000;

pub const S_IFDIR: u32 = 0o40000;

pub const S_IFLNK: u32 = 0o120000;

pub const S_IFIFO: u32 = 0o10000;

pub const S_IFCHR: u32 = 0o20000;

pub const O_ACCMODE: usize = 3;

pub const O_CREAT: usize = 0x40;

pub const O_EXCL: usize = 0x80;

pub const O_TRUNC: usize = 0x200;

pub const O_APPEND: usize = 0x400;

pub const O_NONBLOCK: usize = 0x800;

pub const O_DIRECTORY: usize = 0x10000;

pub const O_NOFOLLOW: usize = 0x20000;

pub const O_CLOEXEC: usize = 0x80000;

pub const O_PATH: usize = 0x200000;

pub const MAP_SHARED: usize = 1;

pub const MAP_FIXED: usize = 0x10;

pub const MAP_32BIT: usize = 0x40;

pub const MAP_FIXED_NOREPLACE: usize = 0x100000;

pub const CLONE_VM: usize = 0x100;

pub const CLONE_FILES: usize = 0x400;

pub const CLONE_SIGHAND: usize = 0x800;

pub const CLONE_VFORK: usize = 0x4000;

pub const CLONE_PARENT: usize = 0x8000;

pub const CLONE_THREAD: usize = 0x10000;

pub const CLONE_SETTLS: usize = 0x80000;

pub const CLONE_PARENT_SETTID: usize = 0x100000;

pub const CLONE_CHILD_CLEARTID: usize = 0x200000;

pub const CLONE_CHILD_SETTID: usize = 0x1000000;

pub const SA_RESETHAND: usize = 0x80000000;

pub const SA_NODEFER: usize = 0x40000000;

pub const SA_RESTART: usize = 0x10000000;

pub const SA_ONSTACK: usize = 0x8000000;

pub const SS_DISABLE: usize = 2;

pub const SS_AUTODISARM: usize = 0x80000000;

pub const FUTEX_PRIVATE_FLAG: usize = 128;

pub const FUTEX_CLOCK_REALTIME: usize = 256;

pub const FUTEX_TID_MASK: u32 = 0x3fffffff;

pub const FUTEX_WAITERS: u32 = 0x80000000;

pub const FUTEX_OWNER_DIED: u32 = 0x40000000;

pub const CLONE_FS: usize = 0x200;

pub const RLIMIT_NOFILE: usize = 7;

pub const RLIMIT_FSIZE: usize = 1;

pub const AT_EMPTY_PATH: usize = 0x1000;

pub const PROT_READ: u8 = 1;

pub const PROT_WRITE: u8 = 2;

pub const PROT_EXEC: u8 = 4;

pub const SIGKILL: usize = 9;

pub const SIGCONT: usize = 18;

pub const SIGSTOP: usize = 19;

pub const WNOHANG: usize = 1;

pub const WUNTRACED: usize = 2;

pub const WEXITED: usize = 4;

pub const WCONTINUED: usize = 8;

pub const WALL: usize = 0x40000000;

pub const WCLONE: usize = 0x80000000;

pub const AT_SYMLINK_NOFOLLOW: usize = 0x100;

pub const AT_REMOVEDIR: usize = 0x200;

pub const AT_SYMLINK_FOLLOW: usize = 0x400;

pub const MREMAP_MAYMOVE: usize = 1;

pub const MREMAP_FIXED: usize = 2;

pub const MREMAP_DONTUNMAP: usize = 4;

pub const FUTEX_WAIT: usize = 0;

pub const FUTEX_WAKE: usize = 1;

pub const FUTEX_REQUEUE: usize = 3;

pub const FUTEX_CMP_REQUEUE: usize = 4;

pub const FUTEX_WAIT_BITSET: usize = 9;

pub const FUTEX_WAKE_BITSET: usize = 10;

pub const POLLIN: u16 = 1;

pub const POLLOUT: u16 = 4;

pub const POLLERR: u16 = 8;

pub const POLLHUP: u16 = 16;

pub const F_GETLK: usize = 5;

pub const F_SETLKW: usize = 7;

pub const WNOWAIT: usize = 0x1000000;

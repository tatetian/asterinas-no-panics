// SPDX-License-Identifier: MPL-2.0
//! Linux error numbers used at the syscall boundary.
/// Linux error values returned as negative syscall results.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(i32)]
pub enum Errno {
    EPERM = 1,
    ENOENT = 2,
    ESRCH = 3,
    EINTR = 4,
    EIO = 5,
    ENXIO = 6,
    E2BIG = 7,
    ENOEXEC = 8,
    EBADF = 9,
    ECHILD = 10,
    EAGAIN = 11,
    ENOMEM = 12,
    EACCES = 13,
    EFAULT = 14,
    EBUSY = 16,
    EEXIST = 17,
    EXDEV = 18,
    ENODEV = 19,
    ENOTDIR = 20,
    EISDIR = 21,
    EINVAL = 22,
    EMFILE = 24,
    ENOTTY = 25,
    EFBIG = 27,
    ENOSPC = 28,
    ESPIPE = 29,
    EROFS = 30,
    EPIPE = 32,
    ERANGE = 34,
    EDEADLK = 35,
    ENAMETOOLONG = 36,
    ENOSYS = 38,
    ENOTEMPTY = 39,
    ELOOP = 40,
    EOVERFLOW = 75,
    ELIBBAD = 80,
    EOPNOTSUPP = 95,
    ETIMEDOUT = 110,
}

/// The kernel error boundary, carrying one Linux errno.
#[derive(Clone, Copy, Debug)]
pub struct Error(pub Errno);

pub type Result<T> = core::result::Result<T, Error>;

impl From<ostd::Error> for Error {
    fn from(error: ostd::Error) -> Self {
        Self(if matches!(error, ostd::Error::NoMemory) {
            Errno::ENOMEM
        } else {
            Errno::EFAULT
        })
    }
}

#[macro_export]
macro_rules! return_errno {
    ($errno:ident) => {
        return Err($crate::error::Error($crate::error::Errno::$errno))
    };
}

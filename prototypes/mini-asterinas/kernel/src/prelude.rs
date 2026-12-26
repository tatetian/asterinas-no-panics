// SPDX-License-Identifier: MPL-2.0
//! Shared allocation, synchronization and error imports.
pub(crate) use alloc::{
    boxed::Box,
    collections::{BTreeMap, VecDeque},
    string::{String, ToString},
    sync::Arc,
    vec,
    vec::Vec,
};

pub(crate) use ostd::{
    early_println as println,
    mm::{UFrame, VmIo},
    sync::{Mutex, SpinLock},
};

pub(crate) use crate::{
    abi::*,
    error::{Errno, Error, Result},
    return_errno,
};

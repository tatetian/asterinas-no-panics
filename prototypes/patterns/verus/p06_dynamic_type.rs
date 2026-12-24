// P06: Dynamic type known from construction.
// Sources: kernel/core/src/process/posix_thread/posix_thread_ext.rs:11-25;
// kernel/core/src/fs/fs_impls/procfs/template/file.rs:25-45.
// A POSIX task stores PosixThread as its erased payload, so its downcast succeeds;
// procfs similarly constructs files under a ProcFs parent. The model retains
// generic file operations and an erased Arc, with construction closed in client.
// Verification needs concrete type identity across Any and generic boundaries.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::{any::Any, sync::Arc};

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
struct ProcFs {
    id: u64,
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct OtherFs;
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct ProcFile<F> {
    inner: F,
    fs: Arc<dyn Any + Send + Sync>,
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn new_file<F>(inner: F, fs: Arc<dyn Any + Send + Sync>) -> ProcFile<F> {
        let _ = fs.downcast_ref::<ProcFs>().unwrap().id;
        ProcFile { inner, fs }
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn read<F: Fn(u64) -> u64>(file: &ProcFile<F>) -> u64 {
        let fs = file.fs.downcast_ref::<ProcFs>().unwrap();
        (file.inner)(fs.id)
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(id: u64, mask: u64) -> u64 {
        let fs: Arc<dyn Any + Send + Sync> = Arc::new(ProcFs { id });
        let file = new_file(|value| value ^ mask, fs);
        read(&file)
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: the erased object was built as OtherFs, not ProcFs.
    #[cfg(any(test, bad_all, bad_wrong_constructor))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn wrong_constructor() -> u64 {
        let fs: Arc<dyn Any + Send + Sync> = Arc::new(OtherFs);
        fs.downcast_ref::<ProcFs>().unwrap().id
    }
    // BAD: replacing the erased payload invalidates a previously correct tag.
    #[cfg(any(test, bad_all, bad_replaced_payload))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn replaced_payload(id: u64) -> u64 {
        let mut file = ProcFile {
            inner: (),
            fs: Arc::new(ProcFs { id }),
        };
        file.fs = Arc::new(OtherFs);
        file.fs.downcast_ref::<ProcFs>().unwrap().id
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn preserved_type() {
        assert_eq!(good::client(7, 3), 4);
        assert_eq!(good::client(u64::MAX, u64::MAX), 0);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn wrong_type() {
        bad::wrong_constructor();
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn type_changed() {
        bad::replaced_payload(1);
    }
}

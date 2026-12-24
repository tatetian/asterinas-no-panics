// P06: Dynamic type known from construction.
// Sources: kernel/core/src/process/posix_thread/posix_thread_ext.rs:11-25;
// kernel/core/src/fs/fs_impls/procfs/template/file.rs:25-45.
// A POSIX task stores PosixThread as its erased payload, so its downcast succeeds;
// procfs similarly constructs files under a ProcFs parent. The model retains
// generic file operations and an erased Arc, with construction closed in client.
// Verification needs concrete type identity across Any and generic boundaries.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::{any::Any, sync::Arc};

struct ProcFs {
    id: u64,
}
struct OtherFs;
struct ProcFile<F> {
    inner: F,
    fs: Arc<dyn Any + Send + Sync>,
}

mod good {
    use super::*;
    fn new_file<F>(inner: F, fs: Arc<dyn Any + Send + Sync>) -> ProcFile<F> {
        let _ = fs.downcast_ref::<ProcFs>().unwrap().id;
        ProcFile { inner, fs }
    }
    fn read<F: Fn(u64) -> u64>(file: &ProcFile<F>) -> u64 {
        let fs = file.fs.downcast_ref::<ProcFs>().unwrap();
        (file.inner)(fs.id)
    }
    pub fn client(id: u64, mask: u64) -> u64 {
        let fs: Arc<dyn Any + Send + Sync> = Arc::new(ProcFs { id });
        let file = new_file(|value| value ^ mask, fs);
        read(&file)
    }
}

mod bad {
    use super::*;
    // BAD: the erased object was built as OtherFs, not ProcFs.
    pub fn wrong_constructor() -> u64 {
        let fs: Arc<dyn Any + Send + Sync> = Arc::new(OtherFs);
        fs.downcast_ref::<ProcFs>().unwrap().id
    }
    // BAD: replacing the erased payload invalidates a previously correct tag.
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
    fn preserved_type() {
        assert_eq!(good::client(7, 3), 4);
        assert_eq!(good::client(u64::MAX, u64::MAX), 0);
    }
    #[test]
    #[should_panic]
    fn wrong_type() {
        bad::wrong_constructor();
    }
    #[test]
    #[should_panic]
    fn type_changed() {
        bad::replaced_payload(1);
    }
}

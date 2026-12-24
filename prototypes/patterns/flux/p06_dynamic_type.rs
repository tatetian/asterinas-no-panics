#![feature(allocator_ext)]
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
// The wrapper avoids a redundant unsize coercion that also crashes Flux when
// both source and destination are already Arc<dyn Any + Send + Sync>.
#[cfg(not(flux_good))]
struct Erased(Arc<dyn Any + Send + Sync>);
#[cfg(not(flux_good))]
impl Erased {
    // ASSUMPTION: Any::downcast_ref itself cannot panic. Its Option is deliberately
    // unconstrained, so an incorrect dynamic type is never assumed to succeed.
    #[flux::trusted]
    #[flux::no_panic]
    fn downcast_ref<T: Any>(&self) -> Option<&T> {
        self.0.downcast_ref::<T>()
    }
}
#[cfg(not(flux_good))]
struct ProcFile<F> {
    inner: F,
    fs: Erased,
}

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    struct TypedFile<F> {
        inner: F,
        fs: Arc<ProcFs>,
    }
    fn new_file<F>(inner: F, fs: Arc<ProcFs>) -> TypedFile<F> {
        TypedFile { inner, fs }
    }
    #[flux::sig(fn(&TypedFile<F>) -> u64 requires F::no_panic())]
    fn read<F: Fn(u64) -> u64>(file: &TypedFile<F>) -> u64 {
        (file.inner)(file.fs.id)
    }
    pub fn client(id: u64, mask: u64) -> u64 {
        let fs = Arc::new(ProcFs { id });
        let file = new_file(|value| value ^ mask, fs);
        read(&file)
    }
}

// ASSUMPTION: allocating and erasing a concrete Any payload cannot panic.
// No claim is made about its dynamic type: downcasts must still be checked.
#[cfg(not(flux_good))]
#[flux::trusted]
#[flux::no_panic]
fn erase<T: Any + Send + Sync>(value: T) -> Erased {
    Erased(Arc::new(value))
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: the erased object was built as OtherFs, not ProcFs.
    #[cfg(any(not(flux_one_bad), flux_bad_wrong_constructor))]
    pub fn wrong_constructor() -> u64 {
        let fs = erase(OtherFs);
        fs.downcast_ref::<ProcFs>().unwrap().id
    }
    // BAD: replacing the erased payload invalidates a previously correct tag.
    #[cfg(any(not(flux_one_bad), flux_bad_replaced_payload))]
    pub fn replaced_payload(id: u64) -> u64 {
        let mut file = ProcFile {
            inner: (),
            fs: erase(ProcFs { id }),
        };
        file.fs = erase(OtherFs);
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

extern crate flux_attrs;
mod arc_specs;

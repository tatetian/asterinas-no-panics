// P15: Trait-object dispatch and a panic contract for every implementation.
// Sources: kernel/core/src/fs/vfs/fs_apis/inode.rs:342-364,385;
// kernel/core/src/fs/file/file_handle.rs:26-44,67-74.
// VFS callers rely on every selected implementation respecting input and buffer
// bounds; the trait signature alone provides no no-panic guarantee. This closed
// model constructs two implementations that satisfy the obligation, retaining
// Arc<dyn Inode> dispatch; verification must prove each reachable method body.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::sync::Arc;

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
trait Inode: Send + Sync {
    // VmWriter is specialized to a mutable byte slice; status flags are omitted.
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn read_at(&self, offset: usize, writer: &mut [u8]) -> Result<usize, ()>;
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    struct Data(Vec<u8>);
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    struct Zero;
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    impl Inode for Data {
        #[cfg_attr(verus_keep_ghost, verus_spec)]
        fn read_at(&self, offset: usize, writer: &mut [u8]) -> Result<usize, ()> {
            if offset >= self.0.len() {
                return Ok(0);
            }
            let count = writer.len().min(self.0.len() - offset);
            writer[..count].copy_from_slice(&self.0[offset..offset + count]);
            Ok(count)
        }
    }
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    impl Inode for Zero {
        #[cfg_attr(verus_keep_ghost, verus_spec)]
        fn read_at(&self, _offset: usize, writer: &mut [u8]) -> Result<usize, ()> {
            #[cfg_attr(verus_keep_ghost, verus_spec(invariant writer.len() == old(writer).len()))]
            for i in 0..writer.len() {
                writer[i] = 0;
            }
            Ok(writer.len())
        }
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn dispatch(inode: &dyn Inode, offset: usize, output: &mut [u8]) -> Result<usize, ()> {
        inode.read_at(offset, output)
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(data: &[u8], offset: usize, zero: bool) -> Result<(usize, [u8; 4]), ()> {
        let inode: Arc<dyn Inode> = if zero {
            Arc::new(Zero)
        } else {
            Arc::new(Data({
                let mut v = Vec::new();
                v.extend_from_slice(data);
                v
            }))
        };
        let mut output = [0; 4];
        let count = dispatch(inode.as_ref(), offset, &mut output)?;
        Ok((count, output))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    struct Unchecked(Vec<u8>);
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    impl Inode for Unchecked {
        // BAD: one reachable implementation ignores both source and output bounds.
        #[cfg_attr(verus_keep_ghost, verus_spec)]
        fn read_at(&self, offset: usize, output: &mut [u8]) -> Result<usize, ()> {
            output[0] = self.0[offset];
            Ok(1)
        }
    }
    #[cfg(any(test, bad_all, bad_wrong_impl))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn wrong_impl(data: &[u8], offset: usize) {
        let inode: Arc<dyn Inode> = Arc::new(Unchecked({
            let mut v = Vec::new();
            v.extend_from_slice(data);
            v
        }));
        let _ = inode.read_at(offset, &mut [0; 1]);
    }
    // BAD: an otherwise valid source is read into a zero-length destination.
    #[cfg(any(test, bad_all, bad_empty_output))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn empty_output() {
        let inode: Arc<dyn Inode> = Arc::new(Unchecked(vec![1]));
        let _ = inode.read_at(0, &mut []);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn both_implementations() {
        assert_eq!(good::client(b"abc", 1, false), Ok((2, [b'b', b'c', 0, 0])));
        assert_eq!(good::client(&[], usize::MAX, false), Ok((0, [0; 4])));
        assert_eq!(good::client(&[], usize::MAX, true), Ok((4, [0; 4])));
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn bad_dispatch() {
        bad::wrong_impl(&[], 0);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn bad_destination() {
        bad::empty_output();
    }
}

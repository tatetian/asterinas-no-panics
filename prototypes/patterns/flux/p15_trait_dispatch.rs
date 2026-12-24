// P15: Trait-object dispatch and a panic contract for every implementation.
// Sources: kernel/core/src/fs/vfs/fs_apis/inode.rs:342-364,385;
// kernel/core/src/fs/file/file_handle.rs:26-44,67-74.
// VFS callers rely on every selected implementation respecting input and buffer
// bounds; the trait signature alone provides no no-panic guarantee. This closed
// model constructs two implementations that satisfy the obligation, retaining
// Arc<dyn Inode> dispatch; verification must prove each reachable method body.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::sync::Arc;

trait Inode: Send + Sync {
    // VmWriter is specialized to a mutable byte slice; status flags are omitted.
    #[flux::no_panic]
    fn read_at(&self, offset: usize, writer: &mut [u8]) -> Result<usize, ()>;
}

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    struct Data(Vec<u8>);
    struct Zero;
    impl Inode for Data {
        fn read_at(&self, offset: usize, writer: &mut [u8]) -> Result<usize, ()> {
            if offset >= self.0.len() {
                return Ok(0);
            }
            let bytes: &[u8] = &self.0;
            let count = if writer.len() < bytes.len() - offset {
                writer.len()
            } else {
                bytes.len() - offset
            };
            let mut i = 0;
            while i < count {
                writer[i] = bytes[offset + i];
                i += 1;
            }
            Ok(count)
        }
    }
    impl Inode for Zero {
        fn read_at(&self, _offset: usize, writer: &mut [u8]) -> Result<usize, ()> {
            let mut i = 0;
            while i < writer.len() {
                writer[i] = 0;
                i += 1;
            }
            Ok(writer.len())
        }
    }
    fn dispatch(inode: &dyn Inode, offset: usize, output: &mut [u8]) -> Result<usize, ()> {
        inode.read_at(offset, output)
    }
    // ASSUMPTION: Arc allocation and copying bytes succeed; these two concrete
    // constructors and Arc unsizing cannot panic. Both read_at bodies are checked.
    // Needed because Flux crashes on Arc<T> -> Arc<dyn Inode> unsizing.
    #[flux::trusted]
    #[flux::no_panic]
    fn make_inode(data: &[u8], zero: bool) -> Arc<dyn Inode> {
        if zero {
            Arc::new(Zero)
        } else {
            Arc::new(Data(data.to_vec()))
        }
    }
    pub fn client(data: &[u8], offset: usize, zero: bool) -> Result<(usize, [u8; 4]), ()> {
        let inode = make_inode(data, zero);
        let mut output = [0; 4];
        let count = dispatch(inode.as_ref(), offset, &mut output)?;
        Ok((count, output))
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    struct Unchecked<'a>(&'a [u8]);
    impl Inode for Unchecked<'_> {
        // BAD: one reachable implementation ignores both source and output bounds.
        fn read_at(&self, offset: usize, output: &mut [u8]) -> Result<usize, ()> {
            output[0] = self.0[offset];
            Ok(1)
        }
    }
    #[cfg(any(not(flux_one_bad), flux_bad_wrong_impl))]
    pub fn wrong_impl(data: &[u8], offset: usize) {
        let data = Unchecked(data);
        let inode: &dyn Inode = &data;
        let _ = inode.read_at(offset, &mut [0; 1]);
    }
    // BAD: an otherwise valid source is read into a zero-length destination.
    #[cfg(any(not(flux_one_bad), flux_bad_empty_output))]
    pub fn empty_output() {
        let data = Unchecked(&[1]);
        let inode: &dyn Inode = &data;
        let _ = inode.read_at(0, &mut []);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_implementations() {
        assert_eq!(good::client(b"abc", 1, false), Ok((2, [b'b', b'c', 0, 0])));
        assert_eq!(good::client(&[], usize::MAX, false), Ok((0, [0; 4])));
        assert_eq!(good::client(&[], usize::MAX, true), Ok((4, [0; 4])));
    }
    #[test]
    #[should_panic]
    fn bad_dispatch() {
        bad::wrong_impl(&[], 0);
    }
    #[test]
    #[should_panic]
    fn bad_destination() {
        bad::empty_output();
    }
}

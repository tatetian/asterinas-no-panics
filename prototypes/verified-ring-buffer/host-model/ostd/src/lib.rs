//! A host-side model of the parts of OSTD that the `ring-buffer` crate uses.
//!
//! Each function fails in the way the OSTD function fails: it returns `Err` where OSTD
//! returns `Err` and panics where OSTD panics. The comments cite the OSTD code that each
//! one mirrors (paths relative to `ostd/src`, kernel commit b995536e3). The model was
//! written from the same reading of OSTD as the contracts in `specs/rb-specs`, so it is
//! not independent evidence about OSTD. It is evidence about the verifier: the real
//! crate code runs against it.
#![no_std]

extern crate alloc;

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum Error {
    InvalidArgs,
    NoMemory,
    Overflow,
}

pub type Result<T> = core::result::Result<T, Error>;

pub mod mm {
    use alloc::{alloc::Layout, vec, vec::Vec};
    use core::{cell::UnsafeCell, marker::PhantomData};

    use ostd_pod::Pod;

    use crate::{Error, Result};

    pub const PAGE_SIZE: usize = 4096;

    /// Segments up to this size get real memory. Larger ones only record their size;
    /// touching their bytes is an error of the test, not of the code under test.
    const BACKED_LIMIT: usize = 64 << 20;

    pub struct Segment<M> {
        nbytes: usize,
        bytes: UnsafeCell<Vec<u8>>,
        phantom: PhantomData<M>,
    }

    // SAFETY: As for the real segment, accesses are raw byte copies; the tests are
    // single-threaded.
    unsafe impl<M> Send for Segment<M> {}
    unsafe impl<M> Sync for Segment<M> {}

    impl<M> Segment<M> {
        pub fn size(&self) -> usize {
            self.nbytes
        }

        fn base(&self) -> *mut u8 {
            // SAFETY: Only the pointer is taken.
            let bytes = unsafe { &mut *self.bytes.get() };
            assert!(
                bytes.len() == self.nbytes,
                "model: a segment without backing memory was accessed"
            );
            bytes.as_mut_ptr()
        }
    }

    pub struct FrameAllocOptions {
        zeroed: bool,
    }

    impl Default for FrameAllocOptions {
        fn default() -> Self {
            Self::new()
        }
    }

    impl FrameAllocOptions {
        // mm/frame/allocator.rs:33
        pub fn new() -> Self {
            Self { zeroed: true }
        }

        // mm/frame/allocator.rs:41
        pub fn zeroed(&mut self, zeroed: bool) -> &mut Self {
            self.zeroed = zeroed;
            self
        }

        // mm/frame/allocator.rs:71-106
        pub fn alloc_segment(&self, nframes: usize) -> Result<Segment<()>> {
            if nframes == 0 {
                return Err(Error::InvalidArgs);
            }
            // As in OSTD, the multiplication wraps in a release build and the layout is
            // unwrapped.
            let size = nframes.wrapping_mul(PAGE_SIZE);
            let _layout = Layout::from_size_align(size, PAGE_SIZE).unwrap();
            assert!(
                nframes.checked_mul(PAGE_SIZE).is_some(),
                "model: OSTD would allocate a segment of the wrong size"
            );
            let _ = self.zeroed;
            let bytes = if size <= BACKED_LIMIT { vec![0u8; size] } else { Vec::new() };
            Ok(Segment { nbytes: size, bytes: UnsafeCell::new(bytes), phantom: PhantomData })
        }
    }

    /// A cursor for reading. `mm/io/mod.rs`.
    pub struct VmReader<'a> {
        cursor: *const u8,
        remain: usize,
        phantom: PhantomData<&'a [u8]>,
    }

    impl<'a> VmReader<'a> {
        pub fn remain(&self) -> usize {
            self.remain
        }

        // mm/io/mod.rs:613
        pub fn skip(&mut self, nbytes: usize) -> &mut Self {
            assert!(nbytes <= self.remain());
            // SAFETY: The cursor stays within the segment.
            self.cursor = unsafe { self.cursor.add(nbytes) };
            self.remain -= nbytes;
            self
        }

        // mm/io/mod.rs:431
        pub fn read_val<T: Pod>(&mut self) -> Result<T> {
            if self.remain() < size_of::<T>() {
                return Err(Error::InvalidArgs);
            }
            // SAFETY: At least `size_of::<T>()` bytes remain, and `T` is `Pod`.
            let val = unsafe { core::ptr::read_unaligned(self.cursor as *const T) };
            self.skip(size_of::<T>());
            Ok(val)
        }

        fn read_bytes_into(&mut self, buf: &mut [u8]) {
            // SAFETY: The caller has checked that `buf.len()` bytes remain.
            unsafe { core::ptr::copy(self.cursor, buf.as_mut_ptr(), buf.len()) };
            self.skip(buf.len());
        }
    }

    /// A cursor for writing. `mm/io/mod.rs`.
    pub struct VmWriter<'a> {
        cursor: *mut u8,
        avail: usize,
        phantom: PhantomData<&'a mut [u8]>,
    }

    impl<'a> VmWriter<'a> {
        pub fn avail(&self) -> usize {
            self.avail
        }

        // mm/io/mod.rs:930
        pub fn skip(&mut self, nbytes: usize) -> &mut Self {
            assert!(nbytes <= self.avail());
            // SAFETY: The cursor stays within the segment.
            self.cursor = unsafe { self.cursor.add(nbytes) };
            self.avail -= nbytes;
            self
        }

        // mm/io/mod.rs:690
        pub fn write_val<T: Pod>(&mut self, new_val: &T) -> Result<()> {
            if self.avail() < size_of::<T>() {
                return Err(Error::InvalidArgs);
            }
            // SAFETY: At least `size_of::<T>()` bytes are available, and `T` is `Pod`.
            unsafe { core::ptr::write_unaligned(self.cursor as *mut T, *new_val) };
            self.skip(size_of::<T>());
            Ok(())
        }

        fn write_bytes_from(&mut self, buf: &[u8]) {
            // SAFETY: The caller has checked that `buf.len()` bytes are available.
            unsafe { core::ptr::copy(buf.as_ptr(), self.cursor, buf.len()) };
            self.skip(buf.len());
        }
    }

    /// `mm/io/mod.rs:53`. Only the methods the ring buffer uses.
    pub trait VmIo {
        fn read_bytes(&self, offset: usize, buf: &mut [u8]) -> Result<()>;
        fn write_bytes(&self, offset: usize, buf: &[u8]) -> Result<()>;

        // mm/io/mod.rs:124
        fn read_slice<T: Pod>(&self, offset: usize, slice: &mut [T]) -> Result<()> {
            let len_in_bytes = size_of_val(slice);
            let ptr = slice as *mut [T] as *mut u8;
            // SAFETY: The elements are `Pod`.
            let buf = unsafe { core::slice::from_raw_parts_mut(ptr, len_in_bytes) };
            self.read_bytes(offset, buf)
        }

        // mm/io/mod.rs:167
        fn write_slice<T: Pod>(&self, offset: usize, slice: &[T]) -> Result<()> {
            let len_in_bytes = size_of_val(slice);
            let ptr = slice as *const [T] as *const u8;
            // SAFETY: The elements are `Pod`.
            let buf = unsafe { core::slice::from_raw_parts(ptr, len_in_bytes) };
            self.write_bytes(offset, buf)
        }
    }

    pub mod io {
        pub mod util {
            use crate::{
                mm::{VmIo, VmReader, VmWriter},
                Error, Result,
            };

            /// `mm/io/util.rs:19`.
            pub trait HasVmReaderWriter {
                fn reader(&self) -> VmReader<'_>;
                fn writer(&self) -> VmWriter<'_>;
            }

            // mm/io/util.rs:75-150
            impl<S: HasVmReaderWriter + Send + Sync> VmIo for S {
                fn read_bytes(&self, offset: usize, buf: &mut [u8]) -> Result<()> {
                    let mut reader = self.reader();
                    let limit = offset.checked_add(buf.len()).ok_or(Error::Overflow)?;
                    if limit > reader.remain() {
                        return Err(Error::InvalidArgs);
                    }
                    reader.skip(offset).read_bytes_into(buf);
                    Ok(())
                }

                fn write_bytes(&self, offset: usize, buf: &[u8]) -> Result<()> {
                    let mut writer = self.writer();
                    let limit = offset.checked_add(buf.len()).ok_or(Error::Overflow)?;
                    if limit > writer.avail() {
                        return Err(Error::InvalidArgs);
                    }
                    writer.skip(offset).write_bytes_from(buf);
                    Ok(())
                }
            }
        }
    }

    // mm/frame/untyped.rs:78-98
    impl<M> io::util::HasVmReaderWriter for Segment<M> {
        fn reader(&self) -> VmReader<'_> {
            let cursor = if self.nbytes == 0 { core::ptr::NonNull::dangling().as_ptr() } else { self.base() };
            VmReader { cursor, remain: self.nbytes, phantom: PhantomData }
        }

        fn writer(&self) -> VmWriter<'_> {
            let cursor = if self.nbytes == 0 { core::ptr::NonNull::dangling().as_ptr() } else { self.base() };
            VmWriter { cursor, avail: self.nbytes, phantom: PhantomData }
        }
    }
}

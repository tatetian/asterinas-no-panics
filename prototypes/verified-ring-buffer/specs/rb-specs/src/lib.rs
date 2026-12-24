// SPDX-License-Identifier: MPL-2.0

//! Contracts for the library and OSTD functions that the `ring-buffer` crate calls.
//!
//! Every item in this file is a *trusted statement*: the verifier assumes it and checks
//! nothing about it. Each one cites the source it was read from. The file is the
//! ring buffer's trust ledger in executable form; `../../LEDGER.md` lists the entries.

#![no_std]
#![cfg_attr(flux, feature(allocator_api))]

extern crate alloc;
#[cfg(flux)]
extern crate flux_core;

/// Contracts for `core` and `alloc`.
#[cfg(flux)]
pub mod core_specs {
    use alloc::sync::Arc;
    use core::sync::atomic::{AtomicUsize, Ordering};

    use flux_attrs::*;

    defs! {
        // Holds exactly for the 64 powers of two that fit in a `usize`.
        fn is_pow2(n: int) -> bool {
            n == 0x1 || n == 0x2 || n == 0x4 || n == 0x8 || n == 0x10 || n == 0x20 || n == 0x40 || n == 0x80 || n == 0x100 || n == 0x200 || n == 0x400 || n == 0x800 || n == 0x1000 || n == 0x2000 || n == 0x4000 || n == 0x8000 || n == 0x10000 || n == 0x20000 || n == 0x40000 || n == 0x80000 || n == 0x100000 || n == 0x200000 || n == 0x400000 || n == 0x800000 || n == 0x1000000 || n == 0x2000000 || n == 0x4000000 || n == 0x8000000 || n == 0x10000000 || n == 0x20000000 || n == 0x40000000 || n == 0x80000000 || n == 0x100000000 || n == 0x200000000 || n == 0x400000000 || n == 0x800000000 || n == 0x1000000000 || n == 0x2000000000 || n == 0x4000000000 || n == 0x8000000000 || n == 0x10000000000 || n == 0x20000000000 || n == 0x40000000000 || n == 0x80000000000 || n == 0x100000000000 || n == 0x200000000000 || n == 0x400000000000 || n == 0x800000000000 || n == 0x1000000000000 || n == 0x2000000000000 || n == 0x4000000000000 || n == 0x8000000000000 || n == 0x10000000000000 || n == 0x20000000000000 || n == 0x40000000000000 || n == 0x80000000000000 || n == 0x100000000000000 || n == 0x200000000000000 || n == 0x400000000000000 || n == 0x800000000000000 || n == 0x1000000000000000 || n == 0x2000000000000000 || n == 0x4000000000000000 || n == 0x8000000000000000
        }
    }

    // library/core/src/sync/atomic.rs: the enum is reflected as it is.
    #[extern_spec(core::sync::atomic)]
    #[reflect]
    enum Ordering {
        Relaxed,
        Release,
        Acquire,
        AcqRel,
        SeqCst,
    }

    #[extern_spec]
    impl AtomicUsize {
        // library/core/src/sync/atomic.rs, `atomic_load`: panics for `Release` and `AcqRel`.
        #[no_panic]
        #[sig(fn(&AtomicUsize, Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> usize)]
        fn load(&self, order: Ordering) -> usize;

        // library/core/src/sync/atomic.rs, `atomic_store`: panics for `Acquire` and `AcqRel`.
        #[no_panic]
        #[sig(fn(&AtomicUsize, usize, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
        fn store(&self, val: usize, order: Ordering);
    }

    #[extern_spec]
    impl<T> Arc<T> {
        // library/alloc/src/rcs/arc.rs, `Arc::new`: one allocation, no callback.
        // Allocation failure is excluded by assumption.
        #[no_panic]
        fn new(value: T) -> Arc<T>;
    }

    // library/core/src/alloc/mod.rs: an allocator whose handles can be cloned.
    // `clone_no_panic` says that cloning a handle cannot panic. The default is `false`:
    // a custom allocator's `clone` may do anything.
    #[extern_spec(core::alloc)]
    #[assoc(fn clone_no_panic() -> bool { false })]
    trait AllocatorClone {}

    // library/alloc/src/alloc.rs: the global allocator's handle is a unit struct with a
    // derived `Clone`.
    #[extern_spec]
    #[assoc(fn clone_no_panic() -> bool { true })]
    impl core::alloc::AllocatorClone for alloc::alloc::Global {}

    #[extern_spec]
    impl<T: ?Sized, A: core::alloc::AllocatorClone> Clone for Arc<T, A> {
        // library/alloc/src/rcs/arc.rs, `Clone for Arc`: clones the allocator handle,
        // increments the strong count and *aborts* if the count exceeds `isize::MAX`.
        // Reaching that count needs 2^63 live or leaked handles; see the ledger.
        #[sig(fn(&Arc<T, A>) -> Arc<T, A>)]
        #[no_panic_if(<A as core::alloc::AllocatorClone>::clone_no_panic())]
        fn clone(&self) -> Arc<T, A>;
    }

    #[extern_spec]
    impl usize {
        // library/core/src/num/uint_macros.rs, `is_power_of_two`: `self.count_ones() == 1`.
        #[no_panic]
        #[spec(fn(n: usize) -> bool[is_pow2(n)])]
        fn is_power_of_two(self) -> bool;

        // library/core/src/num/uint_macros.rs, `div_ceil`: `self / rhs`, plus one if there is
        // a remainder. Panics if `rhs == 0`.
        #[no_panic]
        #[spec(fn(n: usize, d: usize{d > 0}) -> usize[(n + d - 1) / d])]
        fn div_ceil(self, rhs: usize) -> usize;
    }
}

/// Contracts for OSTD.
#[cfg(flux)]
mod ostd_specs {
    use flux_attrs::*;
    use ostd::{
        Error,
        mm::{
            FrameAllocOptions, Infallible, Segment, VmIo, VmReader, VmWriter,
            frame::{meta::AnyFrameMeta, untyped::AnyUFrameMeta},
            io::util::HasVmReaderWriter,
        },
    };
    use ostd_pod::Pod;

    // ostd/src/mm/frame/segment.rs: a segment is a non-empty range of physical addresses.
    // The index is its size in bytes.
    #[extern_spec]
    #[refined_by(nbytes: int)]
    struct Segment<M: AnyFrameMeta + ?Sized>;

    // ostd/src/mm/io/mod.rs: a reader is a cursor and an end pointer.
    // The index is the number of bytes between them.
    #[extern_spec]
    #[refined_by(remain: int)]
    struct VmReader<'a, Fallibility>;

    // ostd/src/mm/io/mod.rs: likewise for a writer.
    #[extern_spec]
    #[refined_by(avail: int)]
    struct VmWriter<'a, Fallibility>;

    #[extern_spec]
    impl FrameAllocOptions {
        // ostd/src/mm/frame/allocator.rs:33: fills in two fields.
        #[no_panic]
        fn new() -> FrameAllocOptions;

        // ostd/src/mm/frame/allocator.rs:41: sets a field.
        #[no_panic]
        fn zeroed(&mut self, zeroed: bool) -> &mut FrameAllocOptions;

        // ostd/src/mm/frame/allocator.rs:71-106.
        // - Returns `Err(InvalidArgs)` if `nframes == 0`.
        // - Panics in `Layout::from_size_align(nframes * PAGE_SIZE, PAGE_SIZE).unwrap()` if
        //   the size exceeds `isize::MAX` rounded down to a page. This is not documented.
        // - Returns `Err(NoMemory)` if the allocator has no memory, which is excluded by
        //   assumption.
        // - Otherwise returns a segment of `nframes * PAGE_SIZE` bytes. `PAGE_SIZE` is 4096.
        #[no_panic]
        #[spec(fn(&FrameAllocOptions, nframes: usize{0 < nframes && nframes <= 0x7_FFFF_FFFF_FFFF})
               -> Result<Segment<()>[nframes * 4096], Error>[true])]
        fn alloc_segment(&self, nframes: usize) -> Result<Segment<()>, Error>;
    }

    // ostd/src/mm/io/util.rs:19.
    //
    // `rw_exact` says that asking the object for a reader or a writer always succeeds and
    // that the cursor covers exactly `rw_len` bytes. Implementations that say nothing get
    // `rw_exact = false`: some of them refuse to hand out a reader or a writer (a DMA
    // stream checks its direction), so nothing may be concluded for them.
    #[extern_spec]
    #[assoc(fn rw_exact(x: Self) -> bool { false })]
    #[assoc(fn rw_len(x: Self) -> int { 0 })]
    trait HasVmReaderWriter {}

    // ostd/src/mm/frame/untyped.rs:78-98 (`impl_untyped_for!(Segment)`): both methods build a
    // cursor over `self.size()` bytes starting at the segment's address.
    #[extern_spec]
    #[assoc(fn rw_exact(x: Self) -> bool { true })]
    #[assoc(fn rw_len(x: Self) -> int { x.nbytes })]
    impl<UM: AnyUFrameMeta + ?Sized> HasVmReaderWriter for Segment<UM> {
        #[no_panic]
        #[spec(fn(&Segment<UM>[@n]) -> VmReader<Infallible>[n])]
        fn reader(&self) -> VmReader<'_, Infallible>;

        #[no_panic]
        #[spec(fn(&Segment<UM>[@n]) -> VmWriter<Infallible>[n])]
        fn writer(&self) -> VmWriter<'_, Infallible>;
    }

    #[extern_spec]
    impl<'a, Fallibility> VmReader<'a, Fallibility> {
        // ostd/src/mm/io/mod.rs:613: `assert!(nbytes <= self.remain())`, then moves the cursor.
        #[no_panic]
        #[spec(fn(self: &mut VmReader<Fallibility>[@r], nbytes: usize{nbytes <= r}) -> &mut VmReader<Fallibility>
               ensures self: VmReader<Fallibility>[r - nbytes])]
        fn skip<'b>(&'b mut self, nbytes: usize) -> &'b mut VmReader<'a, Fallibility>;

        // ostd/src/mm/io/mod.rs:599: moves the end pointer if `max_remain` is smaller than
        // what remains; no assertion. Used by aster-core's extension of the ring buffer.
        #[no_panic]
        fn limit<'b>(&'b mut self, max_remain: usize) -> &'b mut VmReader<'a, Fallibility>;
    }

    #[extern_spec]
    impl<'a> VmReader<'a, Infallible> {
        // ostd/src/mm/io/mod.rs:431: `Err` if fewer than `size_of::<T>()` bytes remain;
        // otherwise reads the value and moves the cursor.
        #[no_panic]
        #[spec(fn(self: &mut VmReader<Infallible>[@r]) -> Result<T, Error>[r >= T::size_of()]
               ensures self: VmReader<Infallible>)]
        fn read_val<T: Pod>(&mut self) -> Result<T, Error>;
    }

    #[extern_spec]
    impl<'a, Fallibility> VmWriter<'a, Fallibility> {
        // ostd/src/mm/io/mod.rs:930: `assert!(nbytes <= self.avail())`, then moves the cursor.
        #[no_panic]
        #[spec(fn(self: &mut VmWriter<Fallibility>[@a], nbytes: usize{nbytes <= a}) -> &mut VmWriter<Fallibility>
               ensures self: VmWriter<Fallibility>[a - nbytes])]
        fn skip<'b>(&'b mut self, nbytes: usize) -> &'b mut VmWriter<'a, Fallibility>;

        // ostd/src/mm/io/mod.rs:916: moves the end pointer if `max_avail` is smaller than
        // what is available; no assertion. Used by aster-core's extension of the ring buffer.
        #[no_panic]
        fn limit<'b>(&'b mut self, max_avail: usize) -> &'b mut VmWriter<'a, Fallibility>;
    }

    #[extern_spec]
    impl<'a> VmWriter<'a, Infallible> {
        // ostd/src/mm/io/mod.rs:690: `Err` if fewer than `size_of::<T>()` bytes are available;
        // otherwise writes the value and moves the cursor.
        #[no_panic]
        #[spec(fn(self: &mut VmWriter<Infallible>[@a], new_val: &T) -> Result<(), Error>[a >= T::size_of()]
               ensures self: VmWriter<Infallible>)]
        fn write_val<T: Pod>(&mut self, new_val: &T) -> Result<(), Error>;
    }

    // ostd/src/mm/io/mod.rs:53.
    //
    // `write_slice` and `read_slice` are provided methods of the trait, so their contracts
    // have to be stated on the trait and hold for every implementation. They are therefore
    // conditional: they promise something only for implementations that declare
    // `io_exact`, and then only that an access within the first `io_len` bytes succeeds.
    // An implementation that says nothing gets the default, `io_exact = false`, and with
    // it a contract that promises nothing about the result.
    //
    // The `no_panic` part is not conditional. It is true of the code in OSTD that these
    // two provided methods run, and it relies on every implementation of the required
    // methods (`read_bytes`, `write_bytes`) being free of panics itself: those in the
    // kernel must be checked, those in OSTD are trusted.
    #[extern_spec]
    #[assoc(fn io_exact(x: Self) -> bool { false })]
    #[assoc(fn io_len(x: Self) -> int { 0 })]
    trait VmIo {
        #[no_panic]
        #[spec(fn(&Self[@s], offset: usize, slice: &[T][@k])
               -> Result<(), Error>{v: (<Self as VmIo>::io_exact(s) && offset + k * T::size_of() <= <Self as VmIo>::io_len(s)) => v})]
        fn write_slice<T: Pod>(&self, offset: usize, slice: &[T]) -> Result<(), Error>;

        #[no_panic]
        #[spec(fn(&Self[@s], offset: usize, slice: &mut [T][@k])
               -> Result<(), Error>{v: (<Self as VmIo>::io_exact(s) && offset + k * T::size_of() <= <Self as VmIo>::io_len(s)) => v})]
        fn read_slice<T: Pod>(&self, offset: usize, slice: &mut [T]) -> Result<(), Error>;
    }

    // ostd/src/mm/io/util.rs:75-150: the blanket implementation for objects that hand out
    // readers and writers. `write_slice` calls `write_bytes`, which asks the object for a
    // writer, returns `Err` if `offset + len` overflows or exceeds `writer.avail()`, and
    // otherwise copies; `read_slice` likewise through `read_bytes` and a reader. The
    // promise is passed on only for objects that declare `rw_exact`.
    #[extern_spec]
    #[assoc(fn io_exact(x: S) -> bool { <S as HasVmReaderWriter>::rw_exact(x) })]
    #[assoc(fn io_len(x: S) -> int { <S as HasVmReaderWriter>::rw_len(x) })]
    impl<S: HasVmReaderWriter + Send + Sync> VmIo for S {}
}

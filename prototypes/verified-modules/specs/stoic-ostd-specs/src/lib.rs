#![no_std]
extern crate alloc;
#[cfg(flux)]
extern crate flux_core;
#[cfg(flux)]
extern crate flux_alloc;

#[cfg(flux)]
mod specs {
    use flux_attrs::*;
    use ostd::mm::{FrameAllocOptions, Segment, VmReader, VmWriter};
    use ostd::mm::io::Fallible;

    // Trusted representation: ostd/src/mm/io/mod.rs:309-313, cursor/end and backing-range invariant.
    #[extern_spec(ostd::mm)]
    #[refined_by(remaining: int)]
    #[invariant(0 <= remaining)]
    struct VmReader<'a, Fallibility = Fallible>;

    // Trusted representation: ostd/src/mm/io/mod.rs:649-653, cursor/end and backing-range invariant.
    #[extern_spec(ostd::mm)]
    #[refined_by(available: int)]
    #[invariant(0 <= available)]
    struct VmWriter<'a, Fallibility = Fallible>;

    #[extern_spec]
    impl<'a, Fallibility> VmReader<'a, Fallibility> {
        // Trusted: ostd/src/mm/io/mod.rs:582-588, cursor/end difference; constructor invariant.
        #[no_panic]
        #[sig(fn(&VmReader<Fallibility>[@n]) -> usize[n])]
        fn remain(&self) -> usize;
        // Trusted: ostd/src/mm/io/mod.rs:608-618, documented assertion nbytes <= remain().
        #[no_panic]
        #[sig(fn(this: &mut VmReader<Fallibility>[@n], k: usize{k <= n}) -> &mut VmReader<Fallibility>[n-k] ensures this: VmReader<Fallibility>[n-k])]
        fn skip<'b>(&'b mut self, nbytes: usize) -> &'b mut VmReader<'a, Fallibility>;
    }
    #[extern_spec]
    impl<'a, Fallibility> VmWriter<'a, Fallibility> {
        // Trusted: ostd/src/mm/io/mod.rs:899-905, cursor/end difference; constructor invariant.
        #[no_panic]
        #[sig(fn(&VmWriter<Fallibility>[@n]) -> usize[n])]
        fn avail(&self) -> usize;
        // Trusted: ostd/src/mm/io/mod.rs:925-935, documented assertion nbytes <= avail().
        #[no_panic]
        #[sig(fn(this: &mut VmWriter<Fallibility>[@n], k: usize{k <= n}) -> &mut VmWriter<Fallibility>[n-k] ensures this: VmWriter<Fallibility>[n-k])]
        fn skip<'b>(&'b mut self, nbytes: usize) -> &'b mut VmWriter<'a, Fallibility>;
    }
    #[extern_spec]
    impl FrameAllocOptions {
        // Trusted: ostd/src/mm/frame/allocator.rs:71-104; bounded Layout, initialized global allocator.
        // Undocumented preconditions: allocator initialized, metadata consistent, bounded nframes.
        #[no_panic]
        #[sig(fn(&FrameAllocOptions, usize{n: 0 < n && n <= 2251799813685247}) -> Result<Segment<()>, ostd::Error>)]
        fn alloc_segment(&self, nframes: usize) -> Result<Segment<()>, ostd::Error>;

        // Trusted: ostd/src/mm/frame/allocator.rs:31-34, constructs one bool field.
        #[no_panic]
        #[sig(fn() -> FrameAllocOptions)]
        fn new() -> FrameAllocOptions;
        // Trusted: ostd/src/mm/frame/allocator.rs:43-46, assigns one bool field.
        #[no_panic]
        #[sig(fn(&mut FrameAllocOptions, bool) -> &mut FrameAllocOptions)]
        fn zeroed(&mut self, zeroed: bool) -> &mut FrameAllocOptions;
    }
}

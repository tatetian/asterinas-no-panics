use flux_attrs::*;
use ostd::mm::{VmReader,VmWriter};
use ostd::mm::io::{Fallible,Infallible};
// T-cond: exact remaining-byte preconditions; allocator contracts deliberately absent.
    // Trusted representation: ostd/src/mm/io/mod.rs:309-313, cursor/end and backing-range invariant.
    #[extern_spec(ostd::mm)]
    #[refined_by(remaining: int)]
    #[invariant(0 <= remaining && remaining <= usize::MAX)]
    struct VmReader<'a, Fallibility = Fallible>;

    // Trusted representation: ostd/src/mm/io/mod.rs:649-653, cursor/end and backing-range invariant.
    #[extern_spec(ostd::mm)]
    #[refined_by(available: int)]
    #[invariant(0 <= available && available <= usize::MAX)]
    struct VmWriter<'a, Fallibility = Fallible>;

    #[extern_spec]
    impl<'a, Fallibility> VmReader<'a, Fallibility> {
        // Trusted: ostd/src/mm/io/mod.rs:582-588, cursor/end difference; constructor invariant.
        #[no_panic]
        #[sig(fn(&VmReader<Fallibility>[@n]) -> usize[n])]
        fn remain(&self) -> usize;
 // T-cond. Source: ostd/src/mm/io/mod.rs:593; compares remaining bytes to zero.
 #[no_panic]
 #[sig(fn(&VmReader<Fallibility>[@n]) -> bool[n > 0])]
 fn has_remain(&self) -> bool;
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
 // T-cond. Source: ostd/src/mm/io/mod.rs:910; compares remaining bytes to zero.
 #[no_panic]
 #[sig(fn(&VmWriter<Fallibility>[@n]) -> bool[n > 0])]
 fn has_avail(&self) -> bool;
        // Trusted: ostd/src/mm/io/mod.rs:925-935, documented assertion nbytes <= avail().
        #[no_panic]
        #[sig(fn(this: &mut VmWriter<Fallibility>[@n], k: usize{k <= n}) -> &mut VmWriter<Fallibility>[n-k] ensures this: VmWriter<Fallibility>[n-k])]
        fn skip<'b>(&'b mut self, nbytes: usize) -> &'b mut VmWriter<'a, Fallibility>;
    }

// T-cond. Source: ostd/src/mm/io/mod.rs:622; valid borrowed slice supplies its exact byte length.
#[extern_spec]
#[assoc(fn from_no_panic() -> bool { true })]
impl<'a> From<&'a [u8]> for VmReader<'a,Infallible> {
 #[no_panic]
 #[sig(fn(&[u8][@n]) -> VmReader<Infallible>[n])]
 fn from(slice: &'a [u8]) -> Self;
}
// T-cond. Source: ostd/src/mm/io/mod.rs:960; valid mutable slice supplies its exact byte length.
#[extern_spec]
#[assoc(fn from_no_panic() -> bool { true })]
impl<'a> From<&'a mut [u8]> for VmWriter<'a,Infallible> {
 #[no_panic]
 #[sig(fn(&mut [u8][@n]) -> VmWriter<Infallible>[n])]
 fn from(slice: &'a mut [u8]) -> Self;
}

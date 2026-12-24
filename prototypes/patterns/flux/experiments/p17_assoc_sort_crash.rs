extern crate flux_alloc;
extern crate flux_attrs;
extern crate flux_core;
// This attempted associated refinement uses int for the source &[T], whose
// associated sort is actually unit. Flux should diagnose the ill-sorted spec,
// not send an invalid Tuple0 == N relation to the solver and crash.
#[flux_attrs::extern_spec]
#[flux::assoc(fn succeeds(n: int, out: Result) -> bool { out.is_ok == (n == N) })]
impl<'a, T: Copy + 'a, const N: usize> TryFrom<&'a [T]> for [T; N] {
    #[flux::no_panic]
    #[flux::sig(fn(&[T][@n]) -> Result<[T; N], _>[n == N])]
    fn try_from(slice: &'a [T]) -> Result<[T; N], std::array::TryFromSliceError>;
}
pub fn read(bytes: &[u8; 8]) -> [u8; 8] {
    bytes[..].try_into().unwrap()
}

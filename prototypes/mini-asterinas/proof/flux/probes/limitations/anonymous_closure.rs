#![no_std]
#[flux_attrs::extern_spec]
impl<T> Option<T> {
    #[flux_attrs::no_panic_if(F::no_panic())]
    fn is_some_and<F: FnOnce(T) -> bool>(self, f: F) -> bool;
}

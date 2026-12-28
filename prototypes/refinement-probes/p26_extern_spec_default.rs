// A specification that states only a signature. Under the whole-crate switch it also says "never panics".
#[cfg(flux)]
mod specs {
    use flux_attrs::extern_spec;
    #[extern_spec(core::option)]
    impl<T> Option<T> {
        #[flux::sig(fn(Option<T>) -> T)]
        fn unwrap(self) -> T;
    }
}
pub fn f(x: Option<u8>) -> u8 { x.unwrap() }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(f(std::hint::black_box(None))); }

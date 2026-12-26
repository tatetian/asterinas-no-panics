#![no_std]
#[flux_attrs::extern_spec(core::any)]
impl dyn core::any::Any + Send + Sync {
    #[flux_attrs::no_panic]
    fn is<T: core::any::Any>(&self) -> bool;
}

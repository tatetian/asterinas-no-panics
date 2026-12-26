#![no_std]
#[flux_attrs::extern_spec(core::ops)]
impl<'a> core::ops::Div<u64> for &'a u64 {
    #[flux_attrs::no_panic]
    #[flux_attrs::sig(fn(&u64[@a],b:u64{b>0})->u64[a/b])]
    fn div(self,rhs:u64)-><u64 as core::ops::Div>::Output;
}

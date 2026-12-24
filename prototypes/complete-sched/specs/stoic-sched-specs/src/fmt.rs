use flux_attrs::*;
use core::fmt::{Formatter, Arguments, Result, DebugStruct, DebugList, DebugTuple, Debug};
#[extern_spec]
impl<'a> Formatter<'a> {
    #[no_panic]
    fn write_fmt(&mut self, args: Arguments<'_>) -> Result;
    #[no_panic]
    fn write_str(&mut self, s: &str) -> Result;
    #[no_panic]
    fn debug_struct<'b>(&'b mut self, name: &str) -> DebugStruct<'b, 'a>;
    #[no_panic]
    fn debug_list<'b>(&'b mut self) -> DebugList<'b, 'a>;
    #[no_panic]
    fn debug_tuple<'b>(&'b mut self, name: &str) -> DebugTuple<'b, 'a>;
}
#[extern_spec]
impl<'a, 'b: 'a> DebugStruct<'a, 'b> {
    #[no_panic]
    fn field<'c>(&'c mut self, name: &str, value: &dyn Debug) -> &'c mut DebugStruct<'a, 'b>;
    #[no_panic]
    fn finish(&mut self) -> Result;
}
#[extern_spec]
impl<'a, 'b: 'a> DebugTuple<'a, 'b> {
    #[no_panic]
    fn field<'c>(&'c mut self, value: &dyn Debug) -> &'c mut DebugTuple<'a, 'b>;
    #[no_panic]
    fn finish(&mut self) -> Result;
}
#[extern_spec]
impl<'a, 'b: 'a> DebugList<'a, 'b> {
    #[no_panic]
    fn entries<'c, D: Debug, I: IntoIterator<Item = D>>(&'c mut self, entries: I) -> &'c mut DebugList<'a, 'b>;
    #[no_panic]
    fn entry<'c>(&'c mut self, value: &dyn Debug) -> &'c mut DebugList<'a, 'b>;
    #[no_panic]
    fn finish(&mut self) -> Result;
}

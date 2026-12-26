#![no_std]
trait Queue {}
trait Scheduler {
    fn with(&self, f: &mut dyn FnMut(&dyn Queue));
    fn with_mut(&self, f: &mut dyn FnMut(&mut dyn Queue));
}
struct S;
impl Scheduler for S {
    fn with(&self, _: &mut dyn FnMut(&dyn Queue)) {}
    fn with_mut(&self, _: &mut dyn FnMut(&mut dyn Queue)) {}
}

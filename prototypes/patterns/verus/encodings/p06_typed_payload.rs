//! Closed-world alternative: checked enum downcast replaces dyn Any.
//! Arc and closure retained; not a proof of Rust TypeId or Any::downcast_ref.
use vstd::prelude::*;
use std::sync::Arc;
verus! {
struct ProcFs { id: u64 }
enum Payload { Proc(ProcFs), Other }
impl Payload {
    fn as_proc(&self) -> (r: Option<&ProcFs>)
        ensures r is Some <==> self is Proc,
    { match self { Payload::Proc(fs) => Some(fs), Payload::Other => None } }
}
mod good {
    use super::*;
    pub fn client(id: u64, mask: u64) -> u64 {
        let fs = Arc::new(Payload::Proc(ProcFs { id }));
        let inner = |value: u64| value ^ mask;
        inner(fs.as_proc().unwrap().id)
    }
}
#[cfg(bad_type)]
mod bad {
    use super::*;
    pub fn wrong_type() -> u64 { Arc::new(Payload::Other).as_proc().unwrap().id }
}
}

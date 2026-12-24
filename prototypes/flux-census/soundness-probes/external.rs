// External crate, compiled by rustc with MIR, without Flux metadata.
pub struct Bomb;
impl Drop for Bomb { fn drop(&mut self) { panic!("external drop"); } }
pub fn explode() { panic!("external fn"); }
pub trait Action { fn act(&self); }
pub struct Actor;
impl Action for Actor { fn act(&self) { panic!("external impl"); } }
pub fn apply<F: FnOnce()>(f: F) { f(); }
pub async fn asynchronous() { panic!("external future"); }

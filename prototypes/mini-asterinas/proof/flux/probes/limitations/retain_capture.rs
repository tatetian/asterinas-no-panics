#![no_std]
extern crate alloc;
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
use alloc::{collections::BTreeMap,sync::Arc};
use ostd::sync::Mutex;
pub struct Node {pub ino:u64}
pub struct File {pub node:Arc<Node>}
#[derive(Clone)] pub struct Fd {pub cloexec:bool, pub file:Arc<File>}
#[derive(Clone)] pub struct Table {pub entries:BTreeMap<usize,Fd>}
pub struct Process {pub pid:u32,pub files:Mutex<Arc<Mutex<Table>>>}
pub struct Thread {pub process:Arc<Process>}
impl Thread {fn files(&self)->Arc<Mutex<Table>> {self.process.files.lock().clone()}}
fn close(_:u32,_:Option<u64>) {}
pub fn retain(t:&Thread) {
    let mut files=t.files().lock().clone();
    files.entries.retain(|_,fd| { if fd.cloexec { close(t.process.pid,Some(fd.file.node.ino)); } !fd.cloexec });
    *t.process.files.lock()=Arc::new(Mutex::new(files));
}

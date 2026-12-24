#![allow(unused)]
extern crate flux_core;
extern crate flux_alloc;
use std::any::Any;
use std::sync::Arc;

pub struct PosixThread { tid: u32 }
pub struct KernelThread;

#[flux::opaque]
#[flux::refined_by(posix: bool)]
pub struct Thread { data: Box<dyn Any + Send + Sync> }

impl Thread {
    #[flux::trusted] #[flux::no_panic]
    #[flux::sig(fn(PosixThread) -> Thread[true])]
    pub fn new_posix(p: PosixThread) -> Thread { Thread { data: Box::new(p) } }
    #[flux::trusted] #[flux::no_panic]
    #[flux::sig(fn(KernelThread) -> Thread[false])]
    pub fn new_kernel(k: KernelThread) -> Thread { Thread { data: Box::new(k) } }
    #[flux::trusted] #[flux::no_panic]
    #[flux::sig(fn(&Thread[@p]) -> Option<&PosixThread>[p])]
    pub fn as_posix_thread(&self) -> Option<&PosixThread> { self.data.downcast_ref::<PosixThread>() }
}

// "The tracee list contains only POSIX threads" as a type.
pub struct Tracees {
    #[flux::field(Vec<Thread[true]>)]
    list: Vec<Thread>,
}
impl Tracees {
    pub fn attach(&mut self, p: PosixThread) { self.list.push(Thread::new_posix(p)); }
    pub fn attach_bad(&mut self, k: KernelThread) { self.list.push(Thread::new_kernel(k)); }   // BAD
    pub fn first_tid(&self) -> u32 {
        if self.list.len() > 0 { self.list[0].as_posix_thread().unwrap().tid } else { 0 }
    }
    pub fn sum(&self) -> u32 {
        let mut s = 0u32;
        for t in self.list.iter() { s = s.wrapping_add(t.as_posix_thread().unwrap().tid); }
        s
    }
}
impl Tracees {
    pub fn sum2(&self) -> u32 { let mut s = 0u32; for t in &self.list { s = s.wrapping_add(t.as_posix_thread().unwrap().tid); } s }
    pub fn sum3(&self) -> u32 { let mut s = 0u32; let mut i = 0; while i < self.list.len() { s = s.wrapping_add(self.list[i].as_posix_thread().unwrap().tid); i += 1; } s }
    pub fn sum4(&self) -> u32 { let l: &[Thread] = &self.list; let mut s = 0u32; for t in l.iter() { s = s.wrapping_add(t.as_posix_thread().unwrap().tid); } s }
    pub fn first(&self) -> u32 { match self.list.first() { Some(t) => t.as_posix_thread().unwrap().tid, None => 0 } }
    pub fn get(&self, i: usize) -> u32 { match self.list.get(i) { Some(t) => t.as_posix_thread().unwrap().tid, None => 0 } }
}
pub fn any_thread_bad(t: &Thread) -> u32 { t.as_posix_thread().unwrap().tid }   // BAD
#[flux::sig(fn(&Thread[true]) -> u32)]
pub fn direct_ok(t: &Thread) -> u32 { t.as_posix_thread().unwrap().tid }
#[flux::sig(fn(&Vec<Thread[true]>) -> u32)]
pub fn vec_param_idx(v: &Vec<Thread>) -> u32 { if v.len() > 0 { v[0].as_posix_thread().unwrap().tid } else { 0 } }
#[flux::sig(fn(&[Thread[true]]) -> u32)]
pub fn slice_param_idx(v: &[Thread]) -> u32 { if v.len() > 0 { v[0].as_posix_thread().unwrap().tid } else { 0 } }
#[flux::sig(fn(Option<&Thread[true]>) -> u32)]
pub fn opt_param(o: Option<&Thread>) -> u32 { match o { Some(t) => t.as_posix_thread().unwrap().tid, None => 0 } }
#[flux::sig(fn(&[Thread[true]]) -> u32)]
pub fn slice_first(v: &[Thread]) -> u32 { match v.first() { Some(t) => t.as_posix_thread().unwrap().tid, None => 0 } }
#[flux::sig(fn(&[Thread[true]]) -> u32)]
pub fn slice_iter(v: &[Thread]) -> u32 { let mut s = 0u32; for t in v.iter() { s = s.wrapping_add(t.as_posix_thread().unwrap().tid); } s }

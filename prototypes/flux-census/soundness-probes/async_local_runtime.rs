extern crate external;
mod probe { include!("async_local.rs"); }
fn main() { use std::{future::Future, task::{Context,Waker}}; let mut f=std::pin::pin!(probe::bad(&[], 0)); let _=f.as_mut().poll(&mut Context::from_waker(Waker::noop())); }

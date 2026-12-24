#![no_std]
#![allow(dead_code)]
// Minimal API-shaped types, never executed. The real kernel is the integration test.
pub mod task {
    pub mod preempt {
        pub struct DisabledPreemptGuard;
        impl Drop for DisabledPreemptGuard { fn drop(&mut self) {} }
    }
    pub mod atomic_mode { pub fn might_sleep() {} }
}
pub struct Once<T>(T);
impl<T> Once<T> {
    pub fn get(&self)->Option<&T> {Some(&self.0)}
    pub fn call_once<F:FnOnce()->T>(&self, f:F)->&T {drop(f()); &self.0}
}
static TOKEN: Once<u8> = Once(0);
pub fn init() {TOKEN.call_once(|| 1);}
pub fn reader()->u8 {*TOKEN.get().unwrap()}
pub fn ordered()->u8 {init();reader()}
pub fn conditional(b:bool)->u8 {if b {init();} reader()}
pub fn same_body()->u8 {TOKEN.call_once(|| 1);*TOKEN.get().unwrap()}
pub fn sleeping() {task::atomic_mode::might_sleep();}
pub fn held() {let _g=task::preempt::DisabledPreemptGuard;sleeping();}
pub fn dropped() {let g=task::preempt::DisabledPreemptGuard;drop(g);sleeping();}
pub fn joined(b:bool) {let _g=if b {Some(task::preempt::DisabledPreemptGuard)} else {None};sleeping();}
pub fn param(_g:&task::preempt::DisabledPreemptGuard) {sleeping();}
pub struct Wrapped(task::preempt::DisabledPreemptGuard);
pub fn wrapped() {let _g=Wrapped(task::preempt::DisabledPreemptGuard);sleeping();}
pub trait Action {fn act(&self);}
pub struct A;
impl Action for A {fn act(&self){sleeping();}}
pub fn virtual_call(a:&dyn Action) {a.act();}
pub fn generic_call<T:Action>(a:&T) {a.act();}
pub fn pointer() {let p:fn()=sleeping;p();}
pub struct Sleeper;
impl Drop for Sleeper {fn drop(&mut self){sleeping();}}
pub fn drop_under_guard() {let _g=task::preempt::DisabledPreemptGuard;let _s=Sleeper;}
pub fn mono_generic() {generic_call(&A);}
pub fn higher<F:FnOnce()>(f:F) {f();}
pub fn exact_closure() {higher(|| sleeping());}
pub fn consumed(g:task::preempt::DisabledPreemptGuard) {drop(g);sleeping();}
pub fn move_into_call() {let g=task::preempt::DisabledPreemptGuard;consumed(g);}
pub fn unsize() {virtual_call(&A);}
pub fn both_branches(b:bool)->u8 {if b {init();} else {init();} reader()}
pub fn quiet() {higher(|| ());}
pub fn skipped_capture_drop() {let s=Sleeper;TOKEN.call_once(move ||{drop(s);1});}

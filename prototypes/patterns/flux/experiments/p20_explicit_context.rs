#![allow(dead_code)]
extern crate flux_alloc;
extern crate flux_core;
#[flux::refined_by(count: int, irq: bool)]
struct Context {
    #[flux::field(u32[count])]
    count: u32,
    #[flux::field(bool[irq])]
    irq: bool,
}
#[flux::sig(fn(ctx: &mut Context[@n, @irq]) requires n < 4294967295 ensures ctx: Context[n+1, irq])]
fn enter(ctx: &mut Context) {
    ctx.count += 1;
}
#[flux::sig(fn(ctx: &mut Context[@n, @irq]) requires n > 0 ensures ctx: Context[n-1, irq])]
fn leave(ctx: &mut Context) {
    ctx.count -= 1;
}
#[flux::sig(fn(&Context[0, true]))]
fn wait(ctx: &Context) {
    assert!(ctx.count == 0 && ctx.irq);
}
pub fn client(value: u64) -> u64 {
    let mut ctx = Context {
        count: 0,
        irq: true,
    };
    enter(&mut ctx);
    enter(&mut ctx);
    let result = value ^ 1;
    leave(&mut ctx);
    leave(&mut ctx);
    wait(&ctx);
    result
}
#[cfg(counterexample)]
fn outer_still_held() {
    let mut ctx = Context {
        count: 0,
        irq: true,
    };
    enter(&mut ctx);
    enter(&mut ctx);
    leave(&mut ctx);
    wait(&ctx);
}
#[cfg(counterexample)]
fn irq_disabled() {
    wait(&Context {
        count: 0,
        irq: false,
    });
}

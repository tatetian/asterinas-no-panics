//! Alternative context effect: a permissioned cell replaces thread-local state.
//! Explicit unlock replaces Drop. Permission must be confined to the scheduler's
//! current thread in an integration; this standalone model has one context.
use vstd::prelude::*;
use vstd::cell::pcell::{PCell, PointsTo};
verus! {
#[derive(Copy, Clone)]
struct Context { preempt: u32, irq: bool }
fn lock(c: &PCell<Context>, Tracked(p): Tracked<&mut PointsTo<Context>>)
    requires old(p).id() == c.id(), old(p).value().preempt < u32::MAX,
    ensures final(p).id() == c.id(), final(p).value().preempt == old(p).value().preempt + 1,
        final(p).value().irq == old(p).value().irq,
{
    let old = *c.borrow(Tracked(&*p));
    c.replace(Tracked(p), Context { preempt: old.preempt + 1, irq: old.irq });
}
fn unlock(c: &PCell<Context>, Tracked(p): Tracked<&mut PointsTo<Context>>)
    requires old(p).id() == c.id(), old(p).value().preempt > 0,
    ensures final(p).id() == c.id(), final(p).value().preempt == old(p).value().preempt - 1,
        final(p).value().irq == old(p).value().irq,
{
    let old = *c.borrow(Tracked(&*p));
    c.replace(Tracked(p), Context { preempt: old.preempt - 1, irq: old.irq });
}
fn wait(c: &PCell<Context>, Tracked(p): Tracked<&PointsTo<Context>>)
    requires p.id() == c.id(), p.value().preempt == 0, p.value().irq,
{
    let ctx = c.borrow(Tracked(p));
    if ctx.preempt != 0 || !ctx.irq { panic!("sleep in atomic context"); }
}
mod good {
    use super::*;
    pub fn client(value: u64) -> u64 {
        let (c, Tracked(mut p)) = PCell::new(Context { preempt: 0, irq: true });
        lock(&c, Tracked(&mut p)); lock(&c, Tracked(&mut p));
        let result = value ^ 1;
        unlock(&c, Tracked(&mut p)); unlock(&c, Tracked(&mut p));
        wait(&c, Tracked(&p));
        let _ = c.into_inner(Tracked(p));
        result
    }
}
#[cfg(bad_held)]
mod bad {
    use super::*;
    pub fn outer_held() {
        let (c, Tracked(mut p)) = PCell::new(Context { preempt: 0, irq: true });
        lock(&c, Tracked(&mut p)); lock(&c, Tracked(&mut p)); unlock(&c, Tracked(&mut p));
        wait(&c, Tracked(&p));
    }
}
#[cfg(bad_irq)]
mod bad {
    use super::*;
    pub fn irq_disabled() {
        let (c, Tracked(p)) = PCell::new(Context { preempt: 0, irq: false });
        wait(&c, Tracked(&p));
    }
}
}

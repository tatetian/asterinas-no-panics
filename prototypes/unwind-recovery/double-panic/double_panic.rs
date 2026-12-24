// What happens when a destructor panics while the stack is already being unwound?
use std::panic;

struct Bomb(&'static str);
impl Drop for Bomb {
    fn drop(&mut self) {
        eprintln!("  dropping {}", self.0);
        if self.0 == "second" {
            panic!("panic inside a destructor");
        }
    }
}

fn main() {
    let mode = std::env::args().nth(1).unwrap_or_default();
    let r = panic::catch_unwind(|| {
        let _a = Bomb("first");
        let _b = Bomb(if mode == "double" { "second" } else { "harmless" });
        panic!("the original panic");
    });
    // Reached only if the unwinding completed.
    println!("recovered: {}", r.is_err());
}

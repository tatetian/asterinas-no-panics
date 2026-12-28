// The callback shape described in G.12 and the kernel proof.
pub fn invoke(f: Box<dyn FnOnce()>) {
    f();
}

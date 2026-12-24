pub trait Handler { fn priority(&self) -> u32; }
pub fn next<H: Handler>(handlers: &[H], bound: Option<u32>) -> Option<u32> {
    handlers.iter()
        .filter(|h| bound.is_none_or(|b| h.priority() < b))
        .map(Handler::priority)
        .max()
}

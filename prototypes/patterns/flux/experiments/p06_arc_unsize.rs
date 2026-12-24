extern crate flux_alloc;
extern crate flux_core;
use std::{any::Any, sync::Arc};
pub fn erase(value: u64) -> Arc<dyn Any + Send + Sync> {
    Arc::new(value)
}

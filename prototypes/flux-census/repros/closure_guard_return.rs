use std::sync::Mutex;
pub fn callback(m: &Mutex<Vec<u8>>) -> impl FnMut(&[u8]) + '_ {
    let mut guard = m.lock().unwrap();
    move |xs| { guard.extend_from_slice(xs); }
}

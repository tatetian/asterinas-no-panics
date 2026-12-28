pub fn masked(x: usize, v: &[u8; 4]) -> u8 {
    v[x & 3]
}

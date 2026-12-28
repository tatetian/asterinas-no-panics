pub struct Values {
    #[flux::field(Vec<usize{v: v > 0}>)]
    values: Vec<usize>,
}
#[cfg(index)]
pub fn divide(v: &Values) -> usize {
    if v.values.len() > 0 { 10 / v.values[0] } else { 0 }
}
#[cfg(get)]
pub fn divide(v: &Values) -> usize {
    if let Some(n) = v.values.get(0) { 10 / *n } else { 0 }
}

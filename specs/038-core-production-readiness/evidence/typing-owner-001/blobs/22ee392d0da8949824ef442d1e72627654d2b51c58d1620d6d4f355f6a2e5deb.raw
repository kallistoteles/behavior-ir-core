pub fn length<T>(values: &[T]) -> usize { values.len() }
pub fn first<T>(values: &[T]) -> Option<&T> { values.first() }
pub fn second<T>(values: &[T]) -> Option<&T> { values.get(1) }
pub fn one<T>(values: &[T]) -> Option<&T> {
    if values.len() == 1 { values.first() } else { None }
}
pub fn two<T>(values: &[T]) -> Option<(&T, &T)> {
    match (values.first(), values.get(1), values.get(2)) {
        (Some(a), Some(b), None) => Some((a, b)),
        _ => None,
    }
}
pub fn all_bool(values: &[bool]) -> bool {
    let mut index = 0;
    while let Some(value) = values.get(index) {
        if !*value { return false; }
        index += 1;
    }
    true
}

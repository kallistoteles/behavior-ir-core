pub fn split_first_concrete(bytes: &[u8]) -> Option<(&u8, &[u8])> {
    if let [first, tail @ ..] = bytes { Some((first, tail)) } else { None }
}
pub fn as_bytes_anchor(text: &str) -> &[u8] {
    text.as_bytes()
}

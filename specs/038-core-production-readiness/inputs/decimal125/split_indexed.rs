pub fn split_first_indexed(bytes: &[u8]) -> Option<(&u8, &[u8])> {
    let len = bytes.len();
    if len == 0 {
        None
    } else {
        Some((&bytes[0], &bytes[1..len]))
    }
}

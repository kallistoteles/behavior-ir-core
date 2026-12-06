pub fn split_first_u8(bytes: &[u8]) -> Option<(&u8, &[u8])> {
    bytes.split_first()
}

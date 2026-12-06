pub fn boundary(text: &str, index: usize) -> bool {
    text.is_char_boundary(index)
}

pub fn byte_view(text: &str) -> &[u8] {
    text.as_bytes()
}

pub fn first(text: &str) -> Option<&u8> {
    text.as_bytes().first()
}

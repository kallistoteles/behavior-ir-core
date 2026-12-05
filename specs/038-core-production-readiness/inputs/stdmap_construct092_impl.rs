pub fn map_generic<I, F, B>(iter: I, callback: F) -> std::iter::Map<I, F>
where I: Iterator, F: FnMut(I::Item) -> B {
    iter.map(callback)
}

pub fn map_default<F, B>(iter: One, callback: F) -> std::iter::Map<One, F>
where F: FnMut(u32) -> B {
    iter.map(callback)
}

pub fn map_slice<'a, F, B>(iter: std::slice::Iter<'a, u32>, callback: F)
    -> std::iter::Map<std::slice::Iter<'a, u32>, F>
where F: FnMut(&'a u32) -> B {
    iter.map(callback)
}

mod split_indexed;

fn main() {
    let data: [u8; 256] = core::array::from_fn(|i| (i as u8).wrapping_mul(13));
    let mut cases = 0;
    for start in 0..=data.len() {
        for end in start..=data.len() {
            let input = &data[start..end];
            let original = input.split_first();
            let candidate = split_indexed::split_first_indexed(input);
            match (original, candidate) {
                (None, None) => {}
                (Some((first, tail)), Some((candidate_first, candidate_tail))) => {
                    assert!(core::ptr::eq(first, candidate_first), "first reference mismatch {start}..{end}");
                    assert!(core::ptr::eq(tail, candidate_tail), "tail reference mismatch {start}..{end}");
                    assert_eq!((*first, tail), (*candidate_first, candidate_tail));
                }
                _ => panic!("presence mismatch {start}..{end}"),
            }
            cases += 1;
        }
    }
    assert_eq!(cases, 33_153);
    println!("matched {cases} same-buffer slices, values, reference addresses and lengths");
}

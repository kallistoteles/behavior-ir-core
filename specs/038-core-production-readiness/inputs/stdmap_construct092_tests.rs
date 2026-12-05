//! Native controls distinguish construction, lazy stepping and trait overrides.
pub struct One {
    pub item: Option<u32>,
}
impl Iterator for One {
    type Item = u32;
    fn next(&mut self) -> Option<u32> {
        self.item.take()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn default_construction_does_not_invoke_callback() {
        let calls = Cell::new(0);
        let mut mapped = map_default(One { item: Some(4) }, |value| {
            calls.set(calls.get() + 1);
            value * 2
        });
        assert_eq!(calls.get(), 0);
        assert_eq!(mapped.next(), Some(8));
        assert_eq!(mapped.next(), None);
        assert_eq!(calls.get(), 1);
    }

    #[test]
    fn generic_default_preserves_first_item() {
        let mut mapped = map_generic(One { item: Some(7) }, |value| value + 1);
        assert_eq!(mapped.next(), Some(8));
        assert_eq!(mapped.next(), None);
    }

    #[test]
    fn generic_default_preserves_order_and_callback_state() {
        let mut total = 0;
        let result: Vec<_> = map_generic(vec![3, 5, 3].into_iter(), |value| {
            total += value;
            total
        }).collect();
        assert_eq!(result, vec![3, 8, 11]);
        assert_eq!(total, 11);
    }

    struct Overridden;
    impl Iterator for Overridden {
        type Item = u32;
        fn next(&mut self) -> Option<u32> { None }
        fn map<B, F>(self, _callback: F) -> std::iter::Map<Self, F>
        where Self: Sized, F: FnMut(Self::Item) -> B {
            panic!("overridden map dispatched")
        }
    }

    #[test]
    #[should_panic(expected = "overridden map dispatched")]
    fn generic_call_dispatches_to_override() {
        let _ = map_generic(Overridden, |value| value);
    }

    #[test]
    fn slice_construction_preserves_order() {
        let values = [1, 2, 3];
        let result: Vec<_> = map_slice(values.iter(), |value| value * 2).collect();
        assert_eq!(result, vec![2, 4, 6]);
    }

    #[test]
    fn generic_empty_does_not_call_callback() {
        let mut mapped = map_generic(std::iter::empty::<u32>(), |_| -> u32 {
            panic!("empty callback called")
        });
        assert_eq!(mapped.next(), None);
    }
}

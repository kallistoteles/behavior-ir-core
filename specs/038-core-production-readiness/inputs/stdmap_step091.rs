//! Actual std::iter::Map step; no local replacement of the standard implementation.
pub fn map_step<I, F, B>(state: &mut std::iter::Map<I, F>) -> Option<B>
where
    I: Iterator,
    F: FnMut(I::Item) -> B,
{
    state.next()
}

#[cfg(test)]
mod tests {
    use super::map_step;
    use std::cell::{Cell, RefCell};
    use std::rc::Rc;

    struct Script {
        index: usize,
        attempts: Rc<Cell<usize>>,
    }
    impl Iterator for Script {
        type Item = i32;
        fn next(&mut self) -> Option<i32> {
            self.attempts.set(self.attempts.get() + 1);
            let value = match self.index { 0 => Some(10), 1 => None, 2 => Some(30), _ => None };
            self.index += 1;
            value
        }
    }

    #[test]
    fn empty_never_calls_callback() {
        let calls = Cell::new(0);
        let mut state = std::iter::empty::<i32>().map(|v| { calls.set(calls.get() + 1); v + 1 });
        assert_eq!(map_step(&mut state), None);
        assert_eq!(calls.get(), 0);
    }

    #[test]
    fn callback_once_per_item() {
        let calls = Cell::new(0);
        let mut state = [2, 4].into_iter().map(|v| { calls.set(calls.get() + 1); v * 3 });
        assert_eq!(map_step(&mut state), Some(6));
        assert_eq!(map_step(&mut state), Some(12));
        assert_eq!(map_step(&mut state), None);
        assert_eq!(calls.get(), 2);
    }

    #[test]
    fn nonfused_iterator_resumes_after_none() {
        let attempts = Rc::new(Cell::new(0));
        let calls = Cell::new(0);
        let mut state = Script { index: 0, attempts: attempts.clone() }.map(|v| { calls.set(calls.get() + 1); v + calls.get() as i32 });
        assert_eq!(map_step(&mut state), Some(11));
        assert_eq!(map_step(&mut state), None);
        assert_eq!(attempts.get(), 2);
        assert_eq!(calls.get(), 1);
        assert_eq!(map_step(&mut state), Some(32));
        assert_eq!(attempts.get(), 3);
        assert_eq!(calls.get(), 2);
    }

    #[test]
    fn result_error_is_an_item() {
        let mut state = [1, 2].into_iter().map(|v| if v == 1 { Err("first") } else { Ok(v) });
        assert_eq!(map_step(&mut state), Some(Err("first")));
        assert_eq!(map_step(&mut state), Some(Ok(2)));
        assert_eq!(map_step(&mut state), None);
    }

    #[test]
    fn callback_state_persists() {
        let mut count = 0;
        let mut state = [5, 5, 5].into_iter().map(|v| { count += 1; v + count });
        assert_eq!(map_step(&mut state), Some(6));
        assert_eq!(map_step(&mut state), Some(7));
        assert_eq!(map_step(&mut state), Some(8));
    }

    #[test]
    fn owned_multibyte_values_are_exact() {
        let mut state = ["å".to_owned(), "水".to_owned()].into_iter().enumerate().map(|(i, v)| format!("{}:{v}", i + 1));
        assert_eq!(map_step(&mut state).as_deref(), Some("1:å"));
        assert_eq!(map_step(&mut state).as_deref(), Some("2:水"));
        assert_eq!(map_step(&mut state), None);
    }

    #[test]
    fn duplicate_items_keep_multiplicity() {
        let mut state = [1, 1, 1].into_iter().map(|v| v + 4);
        assert_eq!([map_step(&mut state), map_step(&mut state), map_step(&mut state), map_step(&mut state)], [Some(5), Some(5), Some(5), None]);
    }

    #[test]
    fn prior_back_consumption_is_respected() {
        let mut state = [1, 2, 3].into_iter().map(|v| v * 2);
        assert_eq!(state.next_back(), Some(6));
        assert_eq!(map_step(&mut state), Some(2));
        assert_eq!(map_step(&mut state), Some(4));
        assert_eq!(map_step(&mut state), None);
    }

    #[test]
    fn unit_items_are_not_termination() {
        let mut state = [(), ()].into_iter().map(|()| ());
        assert_eq!(map_step(&mut state), Some(()));
        assert_eq!(map_step(&mut state), Some(()));
        assert_eq!(map_step(&mut state), None);
    }

    #[test]
    fn none_item_is_not_termination() {
        let mut state = [1].into_iter().map(|_| None::<i32>);
        assert_eq!(map_step(&mut state), Some(None));
        assert_eq!(map_step(&mut state), None);
    }

    #[test]
    fn an_empty_step_still_advances_inner_state() {
        let attempts = Rc::new(Cell::new(0));
        let mut state = Script { index: 1, attempts: attempts.clone() }.map(|v| v);
        assert_eq!(map_step(&mut state), None);
        assert_eq!(attempts.get(), 1);
        assert_eq!(map_step(&mut state), Some(30));
        assert_eq!(attempts.get(), 2);
    }

    struct Trace {
        index: usize,
        log: Rc<RefCell<Vec<String>>>,
    }
    impl Iterator for Trace {
        type Item = usize;
        fn next(&mut self) -> Option<usize> {
            self.log.borrow_mut().push(format!("I{}", self.index));
            let value = if self.index < 2 { Some(self.index + 4) } else { None };
            self.index += 1;
            value
        }
    }
    #[test]
    fn iterator_effect_precedes_callback_effect() {
        let log = Rc::new(RefCell::new(Vec::new()));
        let callback_log = log.clone();
        let mut state = Trace { index: 0, log: log.clone() }.map(move |v| { callback_log.borrow_mut().push(format!("F{v}")); v * 2 });
        assert_eq!([map_step(&mut state), map_step(&mut state), map_step(&mut state)], [Some(8), Some(10), None]);
        assert_eq!(*log.borrow(), ["I0", "F4", "I1", "F5", "I2"]);
    }
}

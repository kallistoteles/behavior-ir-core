/// Private diagnostic for inclusive timings in the exact resident operation.
#[doc(hidden)]
pub mod trace156 {
    use std::{cell::RefCell, collections::BTreeMap, time::Instant};

    type Timings = BTreeMap<&'static str, (u64, u64)>;
    thread_local! {
        static ACTIVE: RefCell<Option<Timings>> = const { RefCell::new(None) };
    }

    pub struct Span {
        phase: &'static str,
        started: Instant,
    }

    pub fn begin() {
        ACTIVE.with(|active| {
            assert!(active.borrow_mut().replace(BTreeMap::new()).is_none());
        });
    }

    pub fn finish() -> Timings {
        ACTIVE.with(|active| active.borrow_mut().take().expect("active trace"))
    }

    pub(crate) fn time(phase: &'static str) -> Option<Span> {
        ACTIVE.with(|active| active.borrow().is_some()).then(|| Span {
            phase,
            started: Instant::now(),
        })
    }

    impl Drop for Span {
        fn drop(&mut self) {
            let duration = u64::try_from(self.started.elapsed().as_nanos()).expect("bounded time");
            ACTIVE.with(|active| {
                if let Some(timings) = active.borrow_mut().as_mut() {
                    let (count, nanos) = timings.entry(self.phase).or_default();
                    *count += 1;
                    *nanos += duration;
                }
            });
        }
    }
}

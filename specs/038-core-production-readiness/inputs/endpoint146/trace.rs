struct Trace146 {
    phase: &'static str,
    started: std::time::Instant,
    root: bool,
}
type Counter146 = (u64, u128, u128);
thread_local! {
    static TRACE146: std::cell::RefCell<Option<std::collections::BTreeMap<&'static str, Counter146>>> =
        const { std::cell::RefCell::new(None) };
}
impl Trace146 {
    fn begin(phase: &'static str) -> Self {
        TRACE146.with(|slot| {
            assert!(slot.borrow_mut().replace(std::collections::BTreeMap::new()).is_none());
        });
        Self { phase, started: std::time::Instant::now(), root: true }
    }
    fn open(phase: &'static str) -> Option<Self> {
        TRACE146.with(|slot| slot.borrow().is_some()).then(|| {
            Self { phase, started: std::time::Instant::now(), root: false }
        })
    }
}
impl Drop for Trace146 {
    fn drop(&mut self) {
        let elapsed = self.started.elapsed().as_nanos();
        TRACE146.with(|slot| {
            let mut slot = slot.borrow_mut();
            if self.root {
                use std::io::Write;
                let data = slot.take().expect("active trace");
                let mut out = std::io::stderr().lock();
                let _ = writeln!(out, "trace146 begin {} {}", self.phase, elapsed);
                for (name, (count, total, max)) in data {
                    let _ = writeln!(out, "trace146 span {} {} {} {}", name, count, total, max);
                }
                let _ = writeln!(out, "trace146 end {}", self.phase);
            } else if let Some(data) = slot.as_mut() {
                let (count, total, max) = data.entry(self.phase).or_default();
                *count += 1;
                *total += elapsed;
                *max = (*max).max(elapsed);
            }
        });
    }
}

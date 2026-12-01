// Temporary diagnostic collector appended only to an instrumented source variant.
// Restored published source must contain none of these additional items.
#[derive(serde::Serialize)]
struct Core038TraceRow {
    stage: &'static str,
    area: &'static str,
    tag: String,
    calls: u64,
    wall_ns: u128,
}
struct Core038TraceData {
    stage: &'static str,
    rows: Vec<Core038TraceRow>,
}
impl Drop for Core038TraceData {
    fn drop(&mut self) {
        use std::io::Write as _;
        if let Ok(rows) = serde_json::to_string(&self.rows) {
            let _ = writeln!(std::io::stderr(), "CORE038_TRACE {rows}");
        }
    }
}
std::thread_local! {
    static CORE038_TRACE: std::cell::RefCell<Core038TraceData> =
        std::cell::RefCell::new(Core038TraceData { stage: "other", rows: Vec::new() });
}
#[doc(hidden)]
pub fn core038_trace_record(area: &'static str, tag: &str, wall_ns: u128) {
    CORE038_TRACE.with(|cell| {
        let mut data = cell.borrow_mut();
        let stage = data.stage;
        if let Some(row) = data.rows.iter_mut().find(|row| {
            row.stage == stage && row.area == area && row.tag == tag
        }) {
            row.calls += 1;
            row.wall_ns += wall_ns;
        } else {
            data.rows.push(Core038TraceRow {
                stage, area, tag: tag.to_owned(), calls: 1, wall_ns,
            });
        }
    });
}
#[doc(hidden)]
pub struct Core038TraceSpan<'a> {
    area: &'static str,
    tag: &'a str,
    started: std::time::Instant,
    previous: Option<&'static str>,
}
impl Drop for Core038TraceSpan<'_> {
    fn drop(&mut self) {
        core038_trace_record(self.area, self.tag, self.started.elapsed().as_nanos());
        if let Some(previous) = self.previous {
            CORE038_TRACE.with(|cell| cell.borrow_mut().stage = previous);
        }
    }
}
#[doc(hidden)]
pub fn core038_span<'a>(area: &'static str, tag: &'a str) -> Core038TraceSpan<'a> {
    Core038TraceSpan { area, tag, started: std::time::Instant::now(), previous: None }
}
#[doc(hidden)]
pub fn core038_context(stage: &'static str) -> Core038TraceSpan<'static> {
    let previous = CORE038_TRACE.with(|cell| {
        std::mem::replace(&mut cell.borrow_mut().stage, stage)
    });
    Core038TraceSpan { area: "total", tag: stage, started: std::time::Instant::now(), previous: Some(previous) }
}

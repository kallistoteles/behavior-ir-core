use behavior_verify::solver::{SolverError, Z3Process};
use std::path::Path;
use std::time::Duration;

pub fn start(path: &Path, guard: Duration) -> Result<Z3Process, SolverError> {
    // A concurrent test can fork while the fixture is being written and
    // briefly retain its write descriptor until exec. Retry that spawn error.
    for _ in 0..100 {
        let result = Z3Process::new(path.to_path_buf(), guard);
        if !matches!(&result, Err(SolverError::Spawn(_, detail)) if detail.contains("Text file busy (os error 26)"))
        {
            return result;
        }
        std::thread::sleep(Duration::from_millis(10));
    }
    Z3Process::new(path.to_path_buf(), guard)
}

#[path = "support/solver_process.rs"]
mod solver_process;

use behavior_verify::solver::{Query, Solver, SolverAnswer, SolverError, UnknownReason, Z3Process};
use std::fs::{File, Permissions};
use std::os::unix::fs::PermissionsExt;
use std::path::Path;
use std::time::Duration;

fn main() {
    let path=Path::new("/run/fixture/solver");
    std::fs::write(path, r#"#!/nix/store/f2vx9dwv62pmwpz26nsv94kq5jb7b3gp-bash-interactive-5.3p20/bin/bash
if [ "$1" = "--version" ]; then
  printf 'Z3 version 4.16.0\n'
else
  while IFS= read -r line; do :; done
  printf 'unsat\n(:reason-unknown "")\n(error "bad transport")\n'
fi
"#).unwrap();
    std::fs::set_permissions(path,Permissions::from_mode(0o700)).unwrap();
    let writer=File::options().write(true).open(path).unwrap();
    let guard=Duration::from_secs(2);
    let Err(SolverError::Spawn(_,detail))=Z3Process::new(path.to_path_buf(),guard) else {
        panic!("direct startup failed to detect a busy fixture");
    };
    assert!(detail.contains("Text file busy (os error 26)"),"{detail}");
    println!("red: {detail}");
    let release=std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(50));
        drop(writer);
    });
    let started=solver_process::start(path,guard).unwrap();
    release.join().unwrap();
    assert_eq!(started.version(),"z3 4.16.0");
    let answer=started.check(&Query{script:"(assert false)".into(),get:vec![],rlimit:100});
    assert!(matches!(&answer,SolverAnswer::Unknown(UnknownReason::Error(message)) if message.contains("malformed or extra solver protocol response")),"{answer:?}");
    println!("green: fixture starts after release and malformed response remains {answer:?}");
    assert!(matches!(solver_process::start(Path::new("/run/fixture/missing"),guard),Err(SolverError::Spawn(_,cause)) if cause.contains("No such file or directory")));
    println!("green: unrelated spawn failure retained");
}

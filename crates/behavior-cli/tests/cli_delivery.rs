#![cfg(target_os = "linux")]
#![allow(clippy::unwrap_used, clippy::expect_used)]

//! Physical response delivery is part of CLI success. /dev/full exercises the
//! actual process output, including buffered output flushed without a newline.
use std::fs::OpenOptions;
use std::process::{Command, Output, Stdio};

fn undeliverable(args: &[&str]) -> Output {
    let full = OpenOptions::new().write(true).open("/dev/full").unwrap();
    Command::new(env!("CARGO_BIN_EXE_behavior"))
        .args(args)
        .stdout(Stdio::from(full))
        .output()
        .unwrap()
}

#[test]
fn newline_response_write_failure_is_an_operational_error() {
    let out = undeliverable(&["engine-info"]);
    assert_eq!(out.status.code(), Some(3), "{out:?}");
}

#[test]
fn buffered_response_flush_failure_is_an_operational_error() {
    let wire = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../tests/fixtures/wire/valid/orders.json");
    let out = undeliverable(&["admit", wire.to_str().unwrap()]);
    assert_eq!(out.status.code(), Some(3), "{out:?}");
}

#[test]
fn help_delivery_failure_is_an_operational_error() {
    let out = undeliverable(&["--help"]);
    assert_eq!(out.status.code(), Some(3), "{out:?}");
}

#[test]
fn diagnostic_write_failure_is_an_operational_error_without_panicking() {
    let missing = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../tests/fixtures/wire/not-a-real-module.json");
    let normal = Command::new(env!("CARGO_BIN_EXE_behavior"))
        .args(["admit", missing.to_str().unwrap()])
        .output()
        .unwrap();
    assert_eq!(normal.status.code(), Some(64));
    let full = OpenOptions::new().write(true).open("/dev/full").unwrap();
    let failed = Command::new(env!("CARGO_BIN_EXE_behavior"))
        .args(["admit", missing.to_str().unwrap()])
        .stderr(Stdio::from(full))
        .output()
        .unwrap();
    assert_eq!(failed.status.code(), Some(3), "{failed:?}");
}

#[test]
fn failed_response_preserves_the_published_diagnostic_artifact() {
    use std::os::unix::fs::DirBuilderExt;
    struct Root(std::path::PathBuf);
    impl Drop for Root {
        fn drop(&mut self) {
            std::fs::remove_dir_all(&self.0).unwrap();
        }
    }
    let path = std::env::temp_dir().join(format!(
        "core038-cli-published-delivery-{}",
        std::process::id()
    ));
    std::fs::DirBuilder::new()
        .mode(0o700)
        .create(&path)
        .unwrap();
    let root = Root(path);
    let fixture =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/fixtures/invocation");
    let wire = fixture.join("modules/ledger.json");
    let invocation = fixture.join("invocations/suspend.json");
    let snapshot = fixture.join("snapshots/s1.json");
    let module = behavior_engine::admit(&std::fs::read_to_string(&wire).unwrap()).unwrap();
    let expected = behavior_engine::invocation::invoke_document(
        &module,
        &std::fs::read_to_string(&invocation).unwrap(),
        &std::fs::read_to_string(&snapshot).unwrap(),
        None,
    )
    .unwrap();
    let artifact = root.0.join("diagnostics.json");
    let args = [
        "invoke",
        wire.to_str().unwrap(),
        invocation.to_str().unwrap(),
        snapshot.to_str().unwrap(),
        "--diagnostics",
        artifact.to_str().unwrap(),
    ];
    let failed = undeliverable(&args);
    assert_eq!(failed.status.code(), Some(3), "{failed:?}");
    let published = std::fs::read(&artifact).unwrap();
    assert_eq!(
        published,
        behavior_engine::canonical::to_canonical_string(expected.diagnostics())
            .unwrap()
            .as_bytes()
    );
    assert_eq!(std::fs::read_dir(&root.0).unwrap().count(), 1);
    let retried = Command::new(env!("CARGO_BIN_EXE_behavior"))
        .args(args)
        .output()
        .unwrap();
    assert_eq!(retried.status.code(), Some(0), "{retried:?}");
    assert_eq!(retried.stdout, expected.to_json_string().as_bytes());
    assert_eq!(std::fs::read(&artifact).unwrap(), published);
    assert_eq!(std::fs::read_dir(&root.0).unwrap().count(), 1);
}

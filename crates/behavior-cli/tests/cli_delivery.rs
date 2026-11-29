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

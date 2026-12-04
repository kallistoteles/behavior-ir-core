#[path = "admission_probe082.rs"]
mod probe;

fn cases() -> Vec<serde_json::Value> {
    serde_json::from_str(include_str!("admission-probe082-cases.json")).unwrap()
}

#[test]
fn complete_native_golden_rows_include_typed_body_and_both_failures() {
    let rows = cases();
    assert_eq!(rows.len(), 4);
    for row in rows {
        let actual = probe::row(row["path"].as_str().unwrap(), row["text"].as_str().unwrap());
        assert_eq!(actual, row["expected"], "{}", row["path"]);
    }
}

#[test]
fn ordered_batch_has_exact_full_json_lines_and_empty_batch_is_empty() {
    let rows = cases();
    let mut expected = Vec::new();
    for row in &rows {
        expected.extend(serde_json::to_vec(&row["expected"]).unwrap());
        expected.push(b'\n');
    }
    let mut actual = Vec::new();
    probe::emit_rows(&rows, &mut actual).unwrap();
    assert_eq!(actual, expected);
    let mut empty = Vec::new();
    probe::run(b"[]", &mut empty).unwrap();
    assert!(empty.is_empty());
}

#[test]
fn malformed_corpus_and_missing_or_wrong_typed_fields_are_rejected() {
    for raw in [
        b"{".as_slice(),
        b"{}",
        b"null",
        b"[{}]",
        br#"[{"path":4,"text":"{}"}]"#,
        br#"[{"path":"x","text":4}]"#,
    ] {
        let mut output = Vec::new();
        assert!(probe::run(raw, &mut output).is_err());
        assert!(output.is_empty());
    }
}

struct FaultWriter {
    bytes: Vec<u8>,
    write_failure: bool,
    flush_failure: bool,
}

impl std::io::Write for FaultWriter {
    fn write(&mut self, data: &[u8]) -> std::io::Result<usize> {
        if self.write_failure {
            return Err(std::io::Error::other("injected write failure"));
        }
        self.bytes.extend_from_slice(data);
        Ok(data.len())
    }

    fn flush(&mut self) -> std::io::Result<()> {
        if self.flush_failure {
            return Err(std::io::Error::other("injected flush failure"));
        }
        Ok(())
    }
}

#[test]
fn actual_write_and_final_flush_failures_are_propagated() {
    for (write_failure, flush_failure) in [(true, false), (false, true)] {
        let mut output = FaultWriter {
            bytes: Vec::new(),
            write_failure,
            flush_failure,
        };
        assert!(probe::emit_rows(&cases(), &mut output).is_err());
        assert_eq!(output.bytes.is_empty(), write_failure);
    }
}

#[test]
fn cli_arguments_load_errors_and_empty_file_batch_use_the_same_checked_path() {
    for args in [Vec::<String>::new(), vec!["one".into(), "two".into()]] {
        let mut output = Vec::new();
        let result = probe::cli(
            args.into_iter(),
            |_path| panic!("must not load"),
            &mut output,
        );
        assert!(result.is_err());
        assert!(output.is_empty());
    }
    let mut output = Vec::new();
    let error = probe::cli(
        vec!["fixture".into()].into_iter(),
        |path| {
            assert_eq!(path, "fixture");
            Err(std::io::Error::other("injected load failure"))
        },
        &mut output,
    );
    assert!(error.is_err());
    assert!(output.is_empty());
    probe::cli(
        vec!["fixture".into()].into_iter(),
        |path| {
            assert_eq!(path, "fixture");
            Ok(b"[]".to_vec())
        },
        &mut output,
    )
    .unwrap();
    assert!(output.is_empty());
}

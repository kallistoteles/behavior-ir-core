//! Finite native admission observations. This module grants no proof authority.
use std::io::Write;

fn observation(
    result: Result<behavior_core::semantic::module::Module, behavior_core::AdmissionResult>,
) -> serde_json::Value {
    match result {
        Ok(module) => serde_json::json!({
            "report": behavior_core::admission_result(&module).to_json_string(),
            "module_debug": format!("{module:#?}"),
        }),
        Err(report) => serde_json::json!({
            "report": report.to_json_string(), "module_debug": null,
        }),
    }
}

pub fn row(path: &str, text: &str) -> serde_json::Value {
    let decoded = match behavior_core::wire::decode_module(text) {
        Ok(wire) => observation(behavior_core::admit_wire(&wire)),
        Err(error) => serde_json::json!({"decode_error": format!("{error:?}")}),
    };
    serde_json::json!({
        "path": path,
        "text_admission": observation(behavior_core::admit(text)),
        "wire_admission": decoded,
    })
}

pub fn emit_rows(
    rows: &[serde_json::Value],
    output: &mut impl Write,
) -> Result<(), Box<dyn std::error::Error>> {
    for input in rows {
        let path = input["path"]
            .as_str()
            .ok_or("missing or invalid fixture path")?;
        let text = input["text"]
            .as_str()
            .ok_or("missing or invalid wire text")?;
        serde_json::to_writer(&mut *output, &row(path, text))?;
        output.write_all(b"\n")?;
    }
    output.flush()?;
    Ok(())
}

pub fn run(raw: &[u8], output: &mut impl Write) -> Result<(), Box<dyn std::error::Error>> {
    let rows: Vec<serde_json::Value> = serde_json::from_slice(raw)?;
    emit_rows(&rows, output)
}

pub fn cli(
    mut arguments: impl Iterator<Item = String>,
    load: impl FnOnce(&str) -> std::io::Result<Vec<u8>>,
    output: &mut impl Write,
) -> Result<(), Box<dyn std::error::Error>> {
    let path = arguments.next().ok_or("missing frozen corpus")?;
    if arguments.next().is_some() {
        return Err("expected one frozen corpus path".into());
    }
    let raw = load(&path)?;
    run(&raw, output)
}

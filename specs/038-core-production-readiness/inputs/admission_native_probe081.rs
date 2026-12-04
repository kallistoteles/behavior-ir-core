//! Complete finite admission observations, including the typed module body.
use std::io::Write;

fn observation(result: Result<behavior_core::semantic::module::Module, behavior_core::AdmissionResult>)
    -> serde_json::Value
{
    match result {
        Ok(module) => serde_json::json!({
            "report": behavior_core::admission_result(&module).to_json_string(),
            "module_debug": format!("{module:#?}"),
        }),
        Err(report) => serde_json::json!({"report": report.to_json_string(), "module_debug": null}),
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let path = std::env::args().nth(1).ok_or("missing frozen corpus")?;
    let rows: Vec<serde_json::Value> = serde_json::from_slice(&std::fs::read(path)?)?;
    let mut output = std::io::BufWriter::new(std::io::stdout().lock());
    for row in rows {
        let text = row["text"].as_str().ok_or("missing wire text")?;
        let decoded = match behavior_core::wire::decode_module(text) {
            Ok(wire) => observation(behavior_core::admit_wire(&wire)),
            Err(error) => serde_json::json!({"decode_error": format!("{error:?}")}),
        };
        let result = serde_json::json!({
            "path": row["path"],
            "text_admission": observation(behavior_core::admit(text)),
            "wire_admission": decoded,
        });
        writeln!(output, "{}", serde_json::to_string(&result)?)?;
    }
    output.flush()?;
    Ok(())
}

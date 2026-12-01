use behavior_engine::store::documents::TransitionRecord;

pub fn decode_entry(bytes: &[u8]) -> Result<TransitionRecord, String> {
    let mut entry: serde_json::Value = serde_json::from_slice(bytes).map_err(|e| e.to_string())?;
    if entry["format"] != "behavior.journal.transition.v1" {
        return Err("unexpected fixture entry format".into());
    }
    serde_json::from_value(entry["record"].take()).map_err(|e| e.to_string())
}

pub fn decode_fixture(
    bytes: &[u8],
    position: u64,
    expected_hash: &str,
) -> Result<TransitionRecord, String> {
    let record = decode_entry(bytes)?;
    if record.position != position {
        return Err("unexpected fixture position".into());
    }
    if record.hash().map_err(|e| e.to_string())? != expected_hash {
        return Err("unexpected fixture record identity".into());
    }
    Ok(record)
}

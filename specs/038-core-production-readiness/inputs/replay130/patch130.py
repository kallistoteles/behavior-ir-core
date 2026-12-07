"""Frame the existing replay checks around the original immutable data."""


def patch(path, source):
    text=source.decode()
    if path=='record.rs':
        frames=[
            (
                '''        let commands = match json.get("record_version").and_then(Json::as_str) {
            Some(RECORD_VERSION_COMMANDS) => validate_record07(&json)?,
            Some(RECORD_VERSION_CURRENT) => validate_record08(&json)?,
            _ => return Err(record_error("unsupported decision record version")),
        };
        Ok(Self {
            json,
            commands,
            diagnostics: Json::Null,
        })
    }''',
                '''        let commands = Self::validate_decoded(&json)?;
        Ok(Self {
            json,
            commands,
            diagnostics: Json::Null,
        })
    }

    fn validate_decoded(json: &Json) -> Result<crate::commands::CommandIntentBag, RecordError> {
        match json.get("record_version").and_then(Json::as_str) {
            Some(RECORD_VERSION_COMMANDS) => validate_record07(json),
            Some(RECORD_VERSION_CURRENT) => validate_record08(json),
            _ => Err(record_error("unsupported decision record version")),
        }
    }''',
            ),
            ('    match first_difference("", stored, replayed) {',
             '    match record_difference(stored, replayed) {'),
            (
                '''/// First differing JSON path between the stored record and the replayed one.
fn first_difference(''',
                '''fn record_difference(stored: &Json, replayed: &Json) -> Option<String> {
    // Equal values have no differing path. Keep the existing ordered diagnostic
    // walk for all cases where equality does not already settle the comparison.
    if stored == replayed {
        None
    } else {
        first_difference("", stored, replayed)
    }
}

/// First differing JSON path between the stored record and the replayed one.
fn first_difference(''',
            ),
            ('    match first_difference("", stored, replayed.record().as_json()) {',
             '    match record_difference(stored, replayed.record().as_json()) {'),
            (
                '            DecisionRecord::from_json(&stored.to_string())?;',
                '''            if let Some(decoded) = crate::canonical::borrow_strict_value(stored) {
                DecisionRecord::validate_decoded(decoded)?;
            } else {
                DecisionRecord::from_json(&stored.to_string())?;
            }''',
            ),
        ]
    elif path=='invocation.rs':
        frames=[
            ('        let json = checked.stored().clone();',
             '        let (json, diagnostics) = checked.into_original_parts();'),
            (
                '            diagnostics: checked.diagnostics.clone(),\n        })\n    }\n    /// Detached provenance',
                '            diagnostics,\n        })\n    }\n    /// Detached provenance',
            ),
        ]
    elif path=='invocation/replay.rs':
        frames=[
            ('    pub(super) diagnostics: Json,','    diagnostics: Json,'),
            (
                '    pub fn stored(&self) -> &Json {\n        &self.stored\n    }\n    pub fn data_version',
                '    pub fn stored(&self) -> &Json {\n        &self.stored\n    }\n\n    pub(super) fn into_original_parts(self) -> (Json, Json) {\n        (self.stored, self.diagnostics)\n    }\n\n    pub fn data_version',
            ),
        ]
    else:
        raise ValueError(path)
    candidate=text
    for before,after in frames:
        assert candidate.count(before)==1,(path,before)
        candidate=candidate.replace(before,after)
    reverse=candidate
    for before,after in reversed(frames):
        assert reverse.count(after)==1,(path,after)
        reverse=reverse.replace(after,before)
    assert reverse==text
    return candidate.encode()
